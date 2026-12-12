"""Synchronous screenshot requests on a dedicated local QMP connection."""
from contextlib import contextmanager
import json
import socket


def request(stream, command, **arguments):
    stream.write(json.dumps({"execute": command, "arguments": arguments}).encode() + b"\n")
    stream.flush()
    for line in stream:
        reply = json.loads(line)
        if "error" in reply:
            raise RuntimeError(reply["error"])
        if "return" in reply:
            return reply["return"]
    raise RuntimeError("QMP disconnected")


@contextmanager
def session(path, *, timeout=10):
    with socket.socket(socket.AF_UNIX) as connection:
        connection.settimeout(timeout)
        connection.connect(str(path))
        with connection.makefile("rwb") as stream:
            if "QMP" not in json.loads(stream.readline()):
                raise RuntimeError("Expected a QMP greeting")
            request(stream, "qmp_capabilities")
            yield stream
