"""Run a fixed local model only on generated M2 data, isolated from other Ollama services."""
import argparse
from contextlib import contextmanager
from hashlib import file_digest, sha256
import http.client
import json
import os
from pathlib import Path
import socket
import subprocess
import time

from .paths import SEEDS, cases, parse, score

MODEL = "qwen2.5-coder:7b"
OPTIONS = dict(temperature=0, seed=71, num_ctx=2048, num_predict=240, num_gpu=0, num_thread=4)


def request(port, route, data=None):
    con = http.client.HTTPConnection("127.0.0.1", port, timeout=300)
    try:
        con.request("GET" if data is None else "POST", route,
                    body=None if data is None else json.dumps(data), headers={"Content-Type": "application/json"})
        response = con.getresponse()
        obj = json.loads(response.read())
        if response.status != 200:
            raise RuntimeError(obj.get("error", response.status))
        return obj
    finally:
        con.close()


@contextmanager
def local(models, work):
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    home = work/"local"
    home.mkdir(exist_ok=True, mode=0o700)
    env = dict(os.environ, HOME=str(home), OLLAMA_MODELS=str(models), OLLAMA_HOST=f"127.0.0.1:{port}",
               OLLAMA_NO_CLOUD="1", OLLAMA_NOPRUNE="1", OLLAMA_NUM_PARALLEL="1",
               OLLAMA_MAX_LOADED_MODELS="1", CUDA_VISIBLE_DEVICES="-1", ROCR_VISIBLE_DEVICES="-1")
    with (work/"ollama.log").open("a") as log:
        proc = subprocess.Popen(["ollama", "serve"], env=env, stdout=log, stderr=log)
        try:
            for _ in range(100):
                if proc.poll() is not None:
                    raise RuntimeError("local model service exited")
                try:
                    tags = request(port, "/api/tags")["models"]
                    break
                except (ConnectionError, OSError):
                    time.sleep(.1)
            else:
                raise TimeoutError("local model service not ready")
            metadata, = [v for v in tags if v["name"] == MODEL]
            yield port, metadata
        finally:
            if proc.poll() is None:
                proc.terminate()
            proc.wait(timeout=45)


def run(models, work):
    manifest = models/"manifests/registry.ollama.ai/library/qwen2.5-coder/7b"
    root = sha256(manifest.read_bytes()).hexdigest()
    data = json.loads(manifest.read_bytes())
    manifests = {root}
    for layer in [data["config"], *data["layers"]]:
        algo, digest = layer["digest"].split(":")
        if algo != "sha256" or len(digest) != 64 or not all(c in "0123456789abcdef" for c in digest):
            raise ValueError("invalid digest")
        with (models/"blobs"/("sha256-"+digest)).open("rb") as stream:
            if file_digest(stream, "sha256").hexdigest() != digest:
                raise ValueError("local model blob has changed")
        if layer["mediaType"].endswith("manifest.v2+json"):
            manifests.add(digest)
    with local(models, work) as (port, meta):
        identity = meta["digest"]
        if identity not in manifests:
            raise ValueError("unexpected local model digest")
        info = dict(model=meta, manifest=root, options=OPTIONS, server=request(port, "/api/version"))
        path = work/"settings.json"
        if path.exists() and json.loads(path.read_text()) != info:
            raise ValueError("changed reference model or configuration")
        if not path.exists():
            path.write_text(json.dumps(info, indent=2))
        for seed in SEEDS:
            for case in cases(seed):
                prompt = case.prompt()
                target = work/f"{seed}-{case.condition}.json"
                if target.exists():
                    item = json.loads(target.read_text())
                    if item["prompt"] != prompt or item["model"] != identity:
                        raise ValueError("incompatible saved reference")
                    continue
                reply = request(port, "/api/generate", dict(model=MODEL, prompt=prompt, stream=False,
                                                            options=OPTIONS, keep_alive="2m"))
                if not reply["done"] or reply["model"] != MODEL:
                    raise ValueError("incomplete generation")
                response = reply["response"]
                item = dict(prompt=prompt, model=identity, response=response,
                            metadata={k: v for k, v in reply.items() if k not in ("response", "context")},
                            strict=score(case, parse(response)), relaxed=score(case, parse(response, True)))
                tmp = target.with_suffix(".part")
                tmp.write_text(json.dumps(item, indent=2))
                tmp.replace(target)
                print(seed, case.condition, reply.get("done_reason"),
                      sum(r["exact"] for r in item["strict"]), sum(r["exact"] for r in item["relaxed"]),
                      flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument("--models", type=Path, default=Path.home()/".ollama/models")
    args = parser.parse_args()
    run(args.models.resolve(), args.work.resolve())
