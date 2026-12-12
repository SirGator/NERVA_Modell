// H103: only the frozen, four-contact recurrent input calculation.
// Linux x86_64, little endian, CUDA. No guest, state updates or action path.
#include <cuda_runtime.h>
#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <fstream>
#include <string>
#include <thread>
#include <vector>
#include <sys/resource.h>

using u8 = uint8_t;
using u32 = uint32_t;
using u64 = uint64_t;
using Clock = std::chrono::steady_clock;
constexpr size_t MiB = 1u << 20;
constexpr unsigned tile = 1u << 20;
constexpr int rounds = 4;
static_assert(sizeof(float4) == 16 && sizeof(uint4) == 16 && sizeof(double) == 8);

extern "C" void cpu_tile(size_t, size_t, size_t, const float4 *, const u8 *, double *, double *, u8 *);
extern "C" size_t first_wrong_index(size_t, size_t, size_t, const uint4 *);

[[noreturn]] static void fail(const char *msg, size_t cell = SIZE_MAX) {
    fprintf(stderr, "H103 gather: %s", msg);
    if (cell != SIZE_MAX) fprintf(stderr, " at cell %zu", cell);
    fputc('\n', stderr);
    exit(1);
}
#define GPU(call) do { cudaError_t e = (call); if (e != cudaSuccess) { \
    fprintf(stderr, "CUDA line %d: %s\n", __LINE__, cudaGetErrorString(e)); exit(1); } } while (0)

static double elapsed(Clock::time_point start) {
    return std::chrono::duration<double, std::milli>(Clock::now() - start).count();
}

// Find k with 1 + k*n divisible by 11. For j = (i-2) mod n, the
// representative (j + ((k*j) mod 11)*n) is divisible by 11 and < 11*n.
// All intermediates here fit u32 for n <= 100,000,000.
__device__ static uint4 sources(u32 i, u32 n, u32 k) {
    u32 j = i < 2 ? i + n - 2 : i - 2;
    u32 inverse = (j + (k*j % 11)*n) / 11;
    return make_uint4(i == 0 ? n-1 : i-1, i+1 == n ? 0 : i+1,
                      inverse, (11*i + 2) % n);
}

__global__ void inspect(u32 start, u32 count, u32 n, u32 k, uint4 *out) {
    u32 j = blockIdx.x * blockDim.x + threadIdx.x;
    if (j < count) out[j] = sources(start + j, n, k);
}

__global__ void gather(u32 start, u32 count, u32 n, u32 k,
                       const float4 *__restrict__ weights, const u8 *__restrict__ prev,
                       double *positive, double *negative, u8 *masks) {
    u32 j = blockIdx.x * blockDim.x + threadIdx.x;
    if (j >= count) return;
    u32 i = start + j;
    uint4 s = sources(i, n, k);
    float4 w = weights[i];
    u32 src[4] = {s.x, s.y, s.z, s.w};
    float wt[4] = {w.x, w.y, w.z, w.w};
    u8 mask = 0;
    double pos = 0, neg = 0;
    #pragma unroll
    for (unsigned a = 0; a < 4; ++a) {
        if (prev[src[a]]) {
            mask |= 16u << a;
            if (src[a] % 5 == 0) neg += double(wt[a]);
            else {
                pos += double(wt[a]);
                mask |= 1u << a;
            }
        }
    }
    positive[i] = pos;
    negative[i] = neg;
    masks[i] = mask;
}

struct Record {
    u32 unused[4], last, count;
    float w[4];
    u32 clock;
};
static_assert(sizeof(Record) == 44);

// Check the entire original snapshot checksum, including unused fields.
// Only weights and the tick-48 pulse bit pass into this partial replay.
static u64 snapshot(const char *path, u32 n, float4 *weights, u8 *prev) {
    std::ifstream in(path, std::ios::binary);
    auto read = [&](void *dst, size_t len) {
        if (!in.read(static_cast<char *>(dst), len)) fail("incomplete snapshot");
    };
    u8 prefix[12];
    read(prefix, 12);
    u32 len;
    memcpy(&len, prefix+8, 4);
    if (memcmp(prefix, "NV103A01", 8) || len > 16*MiB) fail("wrong H103 format");
    std::string json(len, '\0');
    read(json.data(), len);
    // Exact serde field order of the three archived heads.
    std::string expected = "{\"n\":" + std::to_string(n) +
        ",\"seed\":71,\"tick\":48,\"poisson\":";
    if (json.compare(0, expected.size(), expected)) fail("unexpected snapshot identity");
    u64 sum = 0xcbf29ce484222325ULL;
    auto add = [&](u32 value) { sum = (sum ^ value) * 0x100000001b3ULL; };
    for (u8 b : prefix) add(b);
    for (u8 b : json) add(b);
    std::vector<Record> rows(8192);
    for (u32 start = 0; start < n; start += rows.size()) {
        u32 count = std::min<u32>(n-start, rows.size());
        read(rows.data(), count*sizeof(Record));
        for (u32 j = 0; j < count; ++j) {
            const Record &r = rows[j];
            u32 words[11];
            memcpy(words, &r, sizeof r);
            for (u32 v : words) add(v);
            for (float w : r.w)
                if (!(w >= 0 && w <= 2)) fail("invalid weight", start+j);
            if (r.last > 48 || r.count > r.last || ((r.last == 0) != (r.count == 0)))
                fail("invalid spike history", start+j);
            memcpy(weights + start+j, r.w, sizeof r.w);
            prev[start+j] = r.last == 48;
        }
    }
    u64 stored;
    read(&stored, sizeof stored);
    if (sum != stored || in.peek() != EOF || in.bad()) fail("checksum or length");
    return sum;
}

static void reserve(size_t requested) {
    size_t available, capacity;
    GPU(cudaMemGetInfo(&available, &capacity));
    if (available < requested + 4ULL*1024*MiB || requested > 3500*MiB)
        fail("GPU reserve");
}

struct Result {
    std::vector<double> pos, neg;
    std::vector<u8> masks;
    explicit Result(size_t n) : pos(n), neg(n), masks(n) {}
};

int main(int argc, char **argv) {
    if (argc != 3) fail("use run.sh");
    const unsigned long size = strtoul(argv[1], nullptr, 10);
    if (size < 5120 || size > 100000000 || size % 40 || size % 11 == 0)
        fail("unsupported size");
    const u32 n = size, chunk = std::min(tile, n);
    const std::string input = argv[2];
    bool synthetic = input == "silent" || input == "dense" || input == "mixed";
    if (synthetic && n > 10240) fail("oversized control");
    const size_t bytes = 34ULL*n + 16ULL*chunk;
    reserve(bytes);
    u32 k = 1;
    while ((k*n+1) % 11) ++k;
    std::vector<float4> weights(n);
    std::vector<u8> prev(n);
    u64 checksum = 0;
    if (synthetic) {
        for (u32 i = 0; i < n; ++i) {
            weights[i] = make_float4(0.f, 0.125f, 0.33f, 2.f);
            prev[i] = input == "dense" || (input == "mixed" && (i%7 == 1 || i%13 == 0));
        }
    } else {
        checksum = snapshot(argv[2], n, weights.data(), prev.data());
    }
    size_t fired = std::count(prev.begin(), prev.end(), u8(1));
    reserve(bytes);
    float4 *w;
    u8 *p, *mask;
    double *pos, *neg;
    uint4 *indices;
    GPU(cudaMalloc(&w, 16ULL*n));
    GPU(cudaMalloc(&p, n));
    GPU(cudaMalloc(&pos, 8ULL*n));
    GPU(cudaMalloc(&neg, 8ULL*n));
    GPU(cudaMalloc(&mask, n));
    GPU(cudaMalloc(&indices, 16ULL*chunk));
    std::vector<uint4> check(chunk);
    Result cpu(chunk), gpu(chunk);
    cudaEvent_t begin, end;
    GPU(cudaEventCreate(&begin));
    GPU(cudaEventCreate(&end));
    double upload = 0;
    // One upload of the fixed weights and pulses. Index audit and warmup
    // are outside the timed gather. Device output arrays span all n rows.
    for (u32 start = 0; start < n; start += chunk) {
        u32 count = std::min(chunk, n-start);
        auto then = Clock::now();
        GPU(cudaMemcpy(w+start, weights.data()+start, 16ULL*count, cudaMemcpyHostToDevice));
        GPU(cudaMemcpy(p+start, prev.data()+start, count, cudaMemcpyHostToDevice));
        GPU(cudaDeviceSynchronize());
        upload += elapsed(then);
        inspect<<<(count+255)/256, 256>>>(start, count, n, k, indices);
        GPU(cudaGetLastError());
        GPU(cudaMemcpy(check.data(), indices, 16ULL*count, cudaMemcpyDeviceToHost));
        size_t bad = first_wrong_index(n, start, count, check.data());
        if (bad != n) fail("wrong index", bad);
        std::this_thread::sleep_for(std::chrono::milliseconds(1));
    }
    gather<<<(chunk+255)/256, 256>>>(0, chunk, n, k, w, p, pos, neg, mask);
    GPU(cudaGetLastError());
    GPU(cudaDeviceSynchronize());
    for (int round = 1; round <= rounds; ++round) {
        reserve(0);
        double kernels = 0, worst = 0, readback = 0, scalar = 0;
        size_t exc = 0, inh = 0;
        auto batch = Clock::now();
        for (u32 start = 0; start < n; start += chunk) {
            u32 count = std::min(chunk, n-start);
            GPU(cudaEventRecord(begin));
            gather<<<(count+255)/256, 256>>>(start, count, n, k, w, p, pos, neg, mask);
            GPU(cudaGetLastError());
            GPU(cudaEventRecord(end));
            GPU(cudaEventSynchronize(end));
            float ms;
            GPU(cudaEventElapsedTime(&ms, begin, end));
            kernels += ms;
            worst = std::max<double>(worst, ms);
            auto then = Clock::now();
            GPU(cudaMemcpy(gpu.pos.data(), pos+start, 8ULL*count, cudaMemcpyDeviceToHost));
            GPU(cudaMemcpy(gpu.neg.data(), neg+start, 8ULL*count, cudaMemcpyDeviceToHost));
            GPU(cudaMemcpy(gpu.masks.data(), mask+start, count, cudaMemcpyDeviceToHost));
            readback += elapsed(then);
            then = Clock::now();
            cpu_tile(n, start, count, weights.data(), prev.data(), cpu.pos.data(),
                     cpu.neg.data(), cpu.masks.data());
            scalar += elapsed(then);
            for (u32 j = 0; j < count; ++j) {
                if (cpu.masks[j] != gpu.masks[j] ||
                    memcmp(&cpu.pos[j], &gpu.pos[j], 8) || memcmp(&cpu.neg[j], &gpu.neg[j], 8))
                    fail("mask or sum mismatch", start+j);
                unsigned pre = cpu.masks[j] & 15, active = cpu.masks[j] >> 4;
                exc += __builtin_popcount(pre);
                inh += __builtin_popcount(active ^ pre);
            }
            std::this_thread::sleep_for(std::chrono::milliseconds(1));
        }
        if (exc + inh != 4*fired) fail("affine traffic conservation");
        struct rusage usage{};
        if (getrusage(RUSAGE_SELF, &usage)) fail("rusage");
        printf("%s,%u,%016llx,%zu,%d,%zu,%zu,%zu,%.6f,%.6f,%.6f,%.6f,%.6f,%.6f,%ld\n",
               synthetic ? input.c_str() : "tick48", n, (unsigned long long)checksum,
               fired, round, exc, inh, bytes, upload, kernels, worst, readback, scalar,
               elapsed(batch), usage.ru_maxrss);
        fflush(stdout);
    }
    GPU(cudaEventDestroy(begin));
    GPU(cudaEventDestroy(end));
    GPU(cudaFree(indices));
    GPU(cudaFree(mask));
    GPU(cudaFree(neg));
    GPU(cudaFree(pos));
    GPU(cudaFree(p));
    GPU(cudaFree(w));
}
