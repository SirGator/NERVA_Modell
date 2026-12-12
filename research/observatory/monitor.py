"""Non-teaching process and host measurements. GPU metrics describe the device."""
import os
from pathlib import Path
import subprocess
import time


class Resources:
    def __init__(self, pid):
        self.pid = pid
        self.last = self.cpu()
        self.gpu = {}
        self.next_gpu = 0

    def cpu(self):
        ticks = Path(f"/proc/{self.pid}/stat").read_text().rsplit(")", 1)[1].split()
        return time.monotonic(), (int(ticks[11]) + int(ticks[12])) / os.sysconf("SC_CLK_TCK")

    def read(self):
        moment, cpu = self.cpu()
        before, used = self.last
        self.last = moment, cpu
        used_mb = int(Path(f"/proc/{self.pid}/statm").read_text().split()[1]) * os.sysconf("SC_PAGE_SIZE") / 2**20
        if moment >= self.next_gpu:
            self.next_gpu = moment + 1
            env = os.environ.copy()
            if "NERVA_GPU_LIBRARY_DIR" in os.environ:
                env["LD_LIBRARY_PATH"] = os.environ["NERVA_GPU_LIBRARY_DIR"]
            try:
                raw = subprocess.check_output(
                    ["nvidia-smi", "--id=0", "--query-gpu=utilization.gpu,memory.used,memory.total",
                     "--format=csv,noheader,nounits"], env=env, stderr=subprocess.DEVNULL,
                    text=True, timeout=1)
                gpu, vram, total = map(int, raw.strip().split(","))
                self.gpu = dict(gpu=gpu, vram=vram, total=total, source="nvidia-smi 0")
            except (OSError, ValueError, subprocess.SubprocessError):
                self.gpu = dict(gpu=None, vram=None, total=None, source=None)
                for device in sorted(Path("/sys/class/drm").glob("card[0-9]*/device")):
                    try:
                        self.gpu = dict(gpu=int((device / "gpu_busy_percent").read_text()),
                                        vram=int((device / "mem_info_vram_used").read_text()) / 2**20,
                                        total=int((device / "mem_info_vram_total").read_text()) / 2**20,
                                        source=device.parent.name)
                        break
                    except (OSError, ValueError):
                        continue
        return dict(cpu=round(100 * (cpu-used)/(moment-before), 2), ram=round(used_mb, 2), **self.gpu)
