"""Autostart Blender in an isolated guest with a read-only application disk."""

import json
import os
import subprocess


def main():
    environment = os.environ | {"LIBGL_ALWAYS_SOFTWARE": "1", "XDG_CACHE_HOME": "/tmp/nerva-blender-cache",
                                "BLENDER_USER_CONFIG": "/opt/ndm"}
    args = ["/opt/nerva-blender/blender", "--window-fullscreen", "-noaudio", "--disable-autoexec",
            "/opt/ndm/camera.blend", "--python", "/opt/ndm/viewport.py"]
    try:
        subprocess.run(args, env=environment, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, check=True)
    except (OSError, subprocess.CalledProcessError) as error:
        output = getattr(error, "output", None)
        detail = output[-260:].decode(errors="replace") if output else str(error)
        with open("/dev/virtio-ports/org.nerva.ndm", "wb", buffering=0) as port:
            port.write(json.dumps({"failed": detail}, ensure_ascii=True).encode("ascii") + b"\n")


if __name__ == "__main__":
    main()
