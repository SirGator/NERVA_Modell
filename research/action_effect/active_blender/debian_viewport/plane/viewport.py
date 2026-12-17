"""Disposable fixed-heading Blender camera with two physical axes."""

import json
import os

import bpy


PORT = "/dev/virtio-ports/org.nerva.ndm"
KEYS = {"LEFT_ARROW": (-1, 0), "RIGHT_ARROW": (1, 0),
        "DOWN_ARROW": (0, -1), "UP_ARROW": (0, 1)}


class CameraPlane(bpy.types.Operator):
    bl_idname = "wm.nerva_camera_plane"
    bl_label = "NERVA physical camera plane"

    def invoke(self, context, _):
        self.port = os.open(PORT, os.O_RDWR | os.O_NONBLOCK | os.O_NOCTTY | os.O_CLOEXEC)
        self.pending = b""
        self.pose = (0, 0)
        self.origin = context.scene.camera.location.copy()
        self.held = set()
        self.timer = context.window_manager.event_timer_add(0.025, window=context.window)
        context.window_manager.modal_handler_add(self)
        return {"RUNNING_MODAL"}

    def reply(self, body):
        os.write(self.port, json.dumps(body).encode("ascii") + b"\n")

    def poll_channel(self):
        try:
            self.pending += os.read(self.port, 32)
        except BlockingIOError:
            return
        while b"\n" in self.pending:
            line, self.pending = self.pending.split(b"\n", 1)
            if line == b"?":
                self.reply({"ready": 1})
        if len(self.pending) > 1:
            self.pending = b""

    def modal(self, context, event):
        if event.type == "TIMER":
            self.poll_channel()
            return {"PASS_THROUGH"}
        delta = KEYS.get(event.type)
        if delta is None:
            return {"PASS_THROUGH"}
        if event.value == "RELEASE":
            self.held.discard(event.type)
        if event.value == "PRESS" and event.type not in self.held:
            self.held.add(event.type)
            self.pose = tuple(max(-2, min(2, coord + step)) for coord, step in zip(self.pose, delta))
            camera = context.scene.camera
            camera.location.x = self.origin.x + self.pose[0] * 0.25
            camera.location.y = self.origin.y + self.pose[1] * 0.25
            for area in context.window.screen.areas:
                if area.type == "VIEW_3D":
                    area.tag_redraw()
            self.reply({"event": event.type, "pose": self.pose})
        return {"RUNNING_MODAL"}


def activate():
    windows = bpy.context.window_manager.windows
    if not windows or not os.path.exists(PORT):
        return 0.25
    with bpy.context.temp_override(window=windows[0]):
        bpy.context.scene.display.viewport_aa = "OFF"
        for area in windows[0].screen.areas:
            if area.type == "VIEW_3D":
                space = area.spaces.active
                space.show_gizmo = False
                space.overlay.show_overlays = False
                space.shading.type = "SOLID"
                space.shading.light = "FLAT"
                space.shading.color_type = "OBJECT"
                space.shading.background_type = "WORLD"
                space.region_3d.view_perspective = "CAMERA"
                space.region_3d.view_camera_zoom = 16.0
                area.tag_redraw()
        bpy.ops.wm.nerva_camera_plane("INVOKE_DEFAULT")
    return None


if __name__ == "__main__":
    bpy.utils.register_class(CameraPlane)
    bpy.app.timers.register(activate, first_interval=0.25)
