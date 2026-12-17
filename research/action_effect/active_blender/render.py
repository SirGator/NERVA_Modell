"""Author and render the active-perception scene from Blender's bundled Python."""

import json
import math
import sys
from pathlib import Path

import bpy
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector


RESOLUTION = (1280, 800)
LENS_MM = 40.0
SENSOR_WIDTH_MM = 36.0
BASELINE = 0.25
NEAR = 4.4
FAR = 8.0
YAW_STEP = math.atan(BASELINE / 6.0)
POSES = range(-2, 3)
SCENES = (("baseline", NEAR, FAR), ("depth_swap", FAR, NEAR))
CONDITIONS = ("translation", "rotation")


def material(name, color):
    result = bpy.data.materials.new(name)
    result.use_nodes = True
    nodes = result.node_tree.nodes
    nodes.clear()
    illumination = nodes.new("ShaderNodeEmission")
    illumination.inputs["Color"].default_value = (*color, 1.0)
    illumination.inputs["Strength"].default_value = 1.0
    output = nodes.new("ShaderNodeOutputMaterial")
    result.node_tree.links.new(illumination.outputs["Emission"], output.inputs["Surface"])
    return result


def cuboid(name, center, size, depth, paint):
    # Scaling the complete shape with the camera-center depth keeps its static rays fixed.
    vx, vy, vz = center
    hx, hy, hz = (side / 2.0 for side in size)
    vertices = [(depth * (vx + dx), depth * (vy + dy), depth * (vz + dz))
                for dx, dy, dz in ((-hx, -hy, -hz), (hx, -hy, -hz), (hx, hy, -hz), (-hx, hy, -hz),
                                   (-hx, -hy, hz), (hx, -hy, hz), (hx, hy, hz), (-hx, hy, hz))]
    faces = [(3, 2, 1, 0), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)]
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(vertices, [], faces)
    mesh.update()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    for shade in paint:
        mesh.materials.append(shade)
    for face, color in zip(mesh.polygons, (1, 0, 2, 1, 2, 1), strict=True):
        face.material_index = color


def arrange(left_depth, right_depth, paints):
    for obj in tuple(bpy.context.scene.objects):
        if obj.type == "MESH":
            bpy.data.objects.remove(obj, do_unlink=True)
    left_center = (-0.151, 0.042, -1.0)
    right_center = (0.155, -0.035, -1.0)
    cuboid("Cyan inner prism", left_center, (0.103, 0.104, 0.115), left_depth, paints[0])
    cuboid("Cyan brow", (-0.175, 0.088, -1.03), (0.127, 0.048, 0.061), left_depth, paints[0])
    cuboid("Cyan projection", (-0.113, 0.012, -0.99), (0.054, 0.046, 0.074), left_depth, paints[0])
    cuboid("Amber inner prism", right_center, (0.103, 0.123, 0.10), right_depth, paints[1])
    cuboid("Amber extension", (0.177, -0.080, -1.03), (0.121, 0.044, 0.068), right_depth, paints[1])
    cuboid("Amber crown", (0.127, 0.016, -1.025), (0.063, 0.040, 0.070), right_depth, paints[1])
    return {"cyan": Vector(tuple(v * left_depth for v in left_center)),
            "amber": Vector(tuple(v * right_depth for v in right_center))}


def configure():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = 4
    scene.cycles.use_denoising = False
    scene.cycles.use_adaptive_sampling = False
    scene.cycles.seed = 23
    scene.cycles.use_animated_seed = False
    scene.render.threads_mode = "FIXED"
    scene.render.threads = 2
    scene.render.resolution_x, scene.render.resolution_y = RESOLUTION
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.image_settings.color_depth = "8"
    scene.view_settings.view_transform = "Standard"
    scene.world = bpy.data.worlds.new("Constant neutral background")
    scene.world.use_nodes = True
    background = scene.world.node_tree.nodes.get("Background")
    background.inputs["Color"].default_value = (0.034, 0.034, 0.034, 1.0)
    camera = bpy.data.cameras.new("Monocular pinhole")
    camera.type = "PERSP"
    camera.lens = LENS_MM
    camera.sensor_width = SENSOR_WIDTH_MM
    camera.sensor_fit = "HORIZONTAL"
    camera.dof.use_dof = False
    scene.camera = bpy.data.objects.new("Camera", camera)
    bpy.context.collection.objects.link(scene.camera)
    return scene


def frame(scene, out, case, condition, pose, markers):
    camera = scene.camera
    camera.location = (pose * BASELINE if condition == "translation" else 0.0, 0.0, 0.0)
    camera.rotation_euler = (0.0, -pose * YAW_STEP if condition == "rotation" else 0.0, 0.0)
    bpy.context.view_layer.update()
    screen = {}
    for color, point in markers.items():
        uv = world_to_camera_view(scene, camera, point)
        screen[color] = [round(float(uv.x) * RESOLUTION[0], 5), round((1 - float(uv.y)) * RESOLUTION[1], 5)]
    filename = f"{case}_{condition}_{pose:+d}.png"
    scene.render.filepath = str(out / filename)
    bpy.ops.render.render(write_still=True)
    return {"scene": case, "condition": condition, "pose": pose, "png": filename,
            "camera_x": round(float(camera.location.x), 7), "yaw_radians": round(float(camera.rotation_euler.y), 7),
            "projected_marker_centers_px": screen}


def main():
    output = Path(sys.argv[sys.argv.index("--") + 1]).resolve()
    output.mkdir(exist_ok=False)
    scene = configure()
    palette = (((0.07, 0.64, 0.83), (0.04, 0.37, 0.60), (0.07, 0.48, 0.68)),
               ((0.90, 0.36, 0.06), (0.55, 0.20, 0.04), (0.72, 0.27, 0.04)))
    paints = [[material(f"Surface {side}-{face}", shade) for face, shade in enumerate(colors)]
              for side, colors in enumerate(palette)]
    images = []
    for case, left_depth, right_depth in SCENES:
        markers = arrange(left_depth, right_depth, paints)
        for condition in CONDITIONS:
            for pose in POSES:
                images.append(frame(scene, output, case, condition, pose, markers))
    manifest = {"renderer": bpy.app.version_string, "engine": scene.render.engine, "resolution": RESOLUTION,
                "lens_mm": LENS_MM, "sensor_width_mm": SENSOR_WIDTH_MM, "camera_step": BASELINE,
                "yaw_step_radians": YAW_STEP, "scenes": {name: {"cyan_depth": near, "amber_depth": far}
                    for name, near, far in SCENES}, "images": images}
    (output / "manifest.json").write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")


if __name__ == "__main__":
    main()
