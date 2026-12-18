"""Build the windowless, half-depth prison-yard building in Blender 5.2.

Run with: blender --background --factory-startup --python build_building.py
"""

import json
import os
from math import radians

import bpy
from mathutils import Vector


HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
BRICK_IMAGE = os.path.join(ROOT, "wall", "2d", "front.png")
CONCRETE_IMAGE = os.path.join(ROOT, "main-gate", "3d", "textures", "wall_trim_basecolor.png")
DOOR_IMAGE = os.path.join(ROOT, "main-gate", "3d", "textures", "door_basecolor.png")
ROOF_IMAGE = os.path.join(ROOT, "wall", "2d", "steel-512-v4.png")

FRONT_WIDTH = 12.0
SIDE_DEPTH = 6.0  # Exactly 50% of the front width.
HEIGHT = 7.5
FRONT_Y = -SIDE_DEPTH / 2
BACK_Y = SIDE_DEPTH / 2
LEFT_X = -FRONT_WIDTH / 2
RIGHT_X = FRONT_WIDTH / 2

bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)

model_collection = bpy.data.collections.new("Building 01 | meshes")
bpy.context.scene.collection.children.link(model_collection)
preview_collection = bpy.data.collections.new("Preview only | camera and lights")
bpy.context.scene.collection.children.link(preview_collection)
mesh_objects = []


def move_to_collection(obj, collection):
    for old in list(obj.users_collection):
        old.objects.unlink(obj)
    collection.objects.link(obj)


def image_material(name, path, roughness=0.85, metallic=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    tex = mat.node_tree.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(path, check_existing=True)
    tex.image.pack()
    tex.extension = "REPEAT"
    mat.node_tree.links.new(tex.outputs["Color"], bsdf.inputs["Base Color"])
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    return mat


brick = image_material("Red brick | existing wall texture", BRICK_IMAGE, 0.95)
concrete = image_material("Dark concrete | existing trim texture", CONCRETE_IMAGE, 0.9)
door_metal = image_material("Gray steel door | existing texture", DOOR_IMAGE, 0.68, 0.35)
roof_mat = image_material("Flat dark roof", ROOF_IMAGE, 1.0)

dark_metal = bpy.data.materials.new("Dark fixture metal")
dark_metal.diffuse_color = (0.085, 0.09, 0.09, 1)
dark_metal.use_nodes = True
dark_metal.node_tree.nodes.get("Principled BSDF").inputs["Base Color"].default_value = (0.085, 0.09, 0.09, 1)
dark_metal.node_tree.nodes.get("Principled BSDF").inputs["Metallic"].default_value = 0.65

lamp_glass = bpy.data.materials.new("Warm entry lamp | emissive")
lamp_glass.diffuse_color = (1.0, 0.67, 0.27, 1)
lamp_glass.use_nodes = True
lamp_shader = lamp_glass.node_tree.nodes.get("Principled BSDF")
lamp_shader.inputs["Base Color"].default_value = (1.0, 0.67, 0.27, 1)
lamp_shader.inputs["Emission Color"].default_value = (1.0, 0.55, 0.16, 1)
lamp_shader.inputs["Emission Strength"].default_value = 2.5


def world_uv(obj, tile=2.0):
    """Planar UVs in metres; works on boxes and their simple bevel faces."""
    mesh = obj.data
    uv = mesh.uv_layers.active or mesh.uv_layers.new(name="World planar UV")
    for poly in mesh.polygons:
        normal = poly.normal
        for loop_id in poly.loop_indices:
            local = mesh.vertices[mesh.loops[loop_id].vertex_index].co
            pos = obj.matrix_world @ local
            if abs(normal.z) > 0.7:
                coords = (pos.x / tile, pos.y / tile)
            elif abs(normal.x) > abs(normal.y):
                coords = (pos.y / tile, pos.z / tile)
            else:
                coords = (pos.x / tile, pos.z / tile)
            uv.data[loop_id].uv = coords


def box(name, location, dimensions, material, bevel=0.0, uv_tile=2.0):
    bpy.ops.mesh.primitive_cube_add(size=1, location=location)
    obj = bpy.context.object
    obj.name = name
    obj.dimensions = dimensions
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    obj.data.materials.append(material)
    if bevel:
        mod = obj.modifiers.new("Small hard-edge chamfer", "BEVEL")
        mod.width = bevel
        mod.segments = 1
        bpy.context.view_layer.objects.active = obj
        bpy.ops.object.modifier_apply(modifier=mod.name)
        normal_mod = obj.modifiers.new("Weighted corner normals", "WEIGHTED_NORMAL")
        bpy.ops.object.modifier_apply(modifier=normal_mod.name)
    world_uv(obj, uv_tile)
    move_to_collection(obj, model_collection)
    mesh_objects.append(obj)
    return obj


def brick_quad(name, verts, u_width, v_low=0.18, v_high=0.87):
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata(verts, [], [(0, 1, 2, 3)])
    mesh.materials.append(brick)
    mesh.update()
    uv = mesh.uv_layers.new(name="Brick field UV")
    for loop_id, coord in enumerate(((0, v_low), (u_width, v_low), (u_width, v_high), (0, v_high))):
        uv.data[loop_id].uv = coord
    obj = bpy.data.objects.new(name, mesh)
    model_collection.objects.link(obj)
    mesh_objects.append(obj)
    return obj


# The inexpensive core closes the volume. Exterior brick uses flat textured
# quads, so the brick pattern adds no mesh triangles.
box("Closed building core", (0, 0, 3.50), (11.94, 5.94, 7.00), brick)

brick_levels = ((0.80, 3.58), (4.03, 6.95))
for floor, (z0, z1) in enumerate(brick_levels, 1):
    brick_quad(
        f"Front brick | floor {floor}",
        [(LEFT_X, FRONT_Y - 0.031, z0), (RIGHT_X, FRONT_Y - 0.031, z0),
         (RIGHT_X, FRONT_Y - 0.031, z1), (LEFT_X, FRONT_Y - 0.031, z1)],
        3.0,
    )
    brick_quad(
        f"Back brick | floor {floor}",
        [(RIGHT_X, BACK_Y + 0.031, z0), (LEFT_X, BACK_Y + 0.031, z0),
         (LEFT_X, BACK_Y + 0.031, z1), (RIGHT_X, BACK_Y + 0.031, z1)],
        3.0,
    )
    brick_quad(
        f"Right brick | floor {floor}",
        [(RIGHT_X + 0.031, FRONT_Y, z0), (RIGHT_X + 0.031, BACK_Y, z0),
         (RIGHT_X + 0.031, BACK_Y, z1), (RIGHT_X + 0.031, FRONT_Y, z1)],
        1.5,
    )
    brick_quad(
        f"Left brick | floor {floor}",
        [(LEFT_X - 0.031, BACK_Y, z0), (LEFT_X - 0.031, FRONT_Y, z0),
         (LEFT_X - 0.031, FRONT_Y, z1), (LEFT_X - 0.031, BACK_Y, z1)],
        1.5,
    )

# A thin, unoccupied, flat roof stays below the four perimeter parapet rails.
box("Dark flat roof", (0, 0, 7.03), (11.85, 5.85, 0.10), roof_mat)

for y, face in ((FRONT_Y, "front"), (BACK_Y, "back")):
    box(f"{face} concrete foundation", (0, y, 0.40), (12.42, 0.42, 0.80), concrete, 0.025)
for x, face in ((LEFT_X, "left"), (RIGHT_X, "right")):
    box(f"{face} concrete foundation", (x, 0, 0.40), (0.42, 6.42, 0.80), concrete, 0.025)

# One continuous ring avoids overlaps and dark gaps at the roof corners.
outer_xy = [(-6.22, -3.22), (6.22, -3.22), (6.22, 3.22), (-6.22, 3.22)]
inner_xy = [(-5.78, -2.78), (5.78, -2.78), (5.78, 2.78), (-5.78, 2.78)]
ring_verts = (
    [(x, y, 6.95) for x, y in outer_xy]
    + [(x, y, 7.50) for x, y in outer_xy]
    + [(x, y, 6.95) for x, y in inner_xy]
    + [(x, y, 7.50) for x, y in inner_xy]
)
ring_faces = []
for i in range(4):
    j = (i + 1) % 4
    ring_faces.extend([
        (i, j, j + 4, i + 4),           # outside
        (i + 4, j + 4, j + 12, i + 12), # top
        (i + 12, j + 12, j + 8, i + 8), # inside
        (i + 8, j + 8, j, i),           # underside
    ])
ring_mesh = bpy.data.meshes.new("Continuous roof parapet mesh")
ring_mesh.from_pydata(ring_verts, [], ring_faces)
ring_mesh.materials.append(concrete)
ring_mesh.update()
ring = bpy.data.objects.new("Continuous concrete roof parapet", ring_mesh)
model_collection.objects.link(ring)
world_uv(ring)
mesh_objects.append(ring)

# The back stays plain brick: no middle beam or intermediate piers there.
box("Front middle concrete band", (0, FRONT_Y - 0.12, 3.805), (12.42, 0.42, 0.45), concrete, 0.02)
for x, face in ((LEFT_X, "left"), (RIGHT_X, "right")):
    box(f"{face} side middle band", (x, 0, 3.805), (0.42, 6.42, 0.45), concrete, 0.02)


def column(name, x, y, dimensions):
    for section in range(5):
        z_center = 0.75 + 1.5 * section if section < 4 else 6.475
        height = 1.49 if section < 4 else 0.94
        box(
            f"{name} | block {section + 1}",
            (x, y, z_center),
            (dimensions[0], dimensions[1], height),
            concrete,
            0.024,
        )


for x in (LEFT_X, RIGHT_X):
    for y in (FRONT_Y, BACK_Y):
        column(f"Corner pier x{x:g} y{y:g}", x, y, (0.55, 0.55))
for x in (-2.0, 2.0):
    column(f"Front inner pier x{x:g}", x, FRONT_Y - 0.12, (0.42, 0.48))

# Solid door, simple steel surround, low-poly handle and three steps.
box("Solid gray steel entrance door", (0, FRONT_Y - 0.295, 2.04), (1.52, 0.09, 2.42), door_metal, 0.012, 1.2)
for sign, side in ((-1, "left"), (1, "right")):
    box(f"Door {side} jamb", (sign * 0.82, FRONT_Y - 0.29, 2.09), (0.12, 0.20, 2.65), concrete, 0.012)
box("Door header", (0, FRONT_Y - 0.29, 3.43), (1.76, 0.20, 0.14), concrete, 0.012)
box("Door handle", (-0.53, FRONT_Y - 0.38, 1.75), (0.07, 0.12, 0.31), door_metal, 0.01)
for idx, height in enumerate((0.25, 0.50, 0.75), 1):
    far_edge = FRONT_Y - 1.45 + (idx - 1) * 0.40
    near_edge = FRONT_Y - 1.45 + idx * 0.40
    box(f"Concrete entry step {idx}", (0, (far_edge + near_edge) / 2, height / 2),
        (2.18, near_edge - far_edge, height), concrete, 0.012)

# Simple 12-sided oval entrance lamp. It is emissive in both .blend and .glb.
def oval(name, center, scale, mat):
    bpy.ops.mesh.primitive_cylinder_add(vertices=12, radius=1, depth=1, location=center)
    obj = bpy.context.object
    obj.name = name
    obj.rotation_euler[0] = radians(90)
    obj.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)
    obj.data.materials.append(mat)
    world_uv(obj)
    move_to_collection(obj, model_collection)
    mesh_objects.append(obj)
    return obj


oval("Lamp dark metal rim", (0, FRONT_Y - 0.38, 3.58), (0.49, 0.16, 0.13), dark_metal)
oval("Lamp warm glass", (0, FRONT_Y - 0.47, 3.58), (0.41, 0.115, 0.08), lamp_glass)
for x in (-0.18, 0, 0.18):
    box("Lamp cage divider", (x, FRONT_Y - 0.55, 3.58), (0.022, 0.025, 0.20), dark_metal)

scene = bpy.context.scene
scene.render.engine = "CYCLES"
scene.cycles.samples = 24
scene.render.resolution_x = 1400
scene.render.resolution_y = 1000
scene.render.resolution_percentage = 100
scene.render.film_transparent = True
scene.render.image_settings.file_format = "PNG"
scene.render.image_settings.color_mode = "RGBA"
scene.view_settings.view_transform = "AgX"


def aim(obj, target):
    obj.rotation_euler = (Vector(target) - obj.location).to_track_quat("-Z", "Y").to_euler()


bpy.ops.object.camera_add(location=(13, -19, 12))
camera = bpy.context.object
camera.name = "Preview camera | front right"
camera.data.type = "ORTHO"
camera.data.ortho_scale = 16.8
aim(camera, (0, 0, 3.6))
scene.camera = camera
move_to_collection(camera, preview_collection)

for name, loc, power, size in (
    ("Key", (2, -8, 13), 1800, 8),
    ("Fill", (-9, -4, 8), 1100, 7),
    ("Rim", (7, 8, 12), 2200, 8),
):
    bpy.ops.object.light_add(type="AREA", location=loc)
    lamp = bpy.context.object
    lamp.name = name + " softbox"
    lamp.data.energy = power
    lamp.data.shape = "DISK"
    lamp.data.size = size
    aim(lamp, (0, 0, 3.5))
    move_to_collection(lamp, preview_collection)

scene.world.color = (0.10, 0.10, 0.10)
scene.render.filepath = os.path.join(HERE, "building-01-preview.png")
bpy.ops.render.render(write_still=True)

# Count export-ready evaluated triangles, including all applied bevels.
triangles = 0
for obj in mesh_objects:
    obj.data.calc_loop_triangles()
    triangles += len(obj.data.loop_triangles)
if triangles >= 5000:
    raise RuntimeError(f"Triangle budget exceeded: {triangles}")

bpy.ops.object.select_all(action="DESELECT")
for obj in mesh_objects:
    obj.select_set(True)
bpy.context.view_layer.objects.active = mesh_objects[0]
glb_path = os.path.join(HERE, "building-01-no-windows.glb")
result = bpy.ops.export_scene.gltf(
    filepath=glb_path,
    export_format="GLB",
    use_selection=True,
    export_apply=True,
)
if "FINISHED" not in result:
    raise RuntimeError("GLB export failed")

# Keep the render rig in the editable file but put it in a separate collection.
for area in bpy.context.screen.areas:
    if area.type == "VIEW_3D":
        area.spaces.active.shading.type = "MATERIAL"
bpy.context.preferences.filepaths.save_version = 0
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(HERE, "building-01-no-windows.blend"))

report = {
    "source_concept": "building-perspective.png",
    "front_width_m": FRONT_WIDTH,
    "side_depth_m": SIDE_DEPTH,
    "side_to_front_ratio": SIDE_DEPTH / FRONT_WIDTH,
    "height_m": HEIGHT,
    "mesh_objects": len(mesh_objects),
    "triangles": triangles,
    "triangle_limit_exclusive": 5000,
    "textures": [os.path.relpath(path, ROOT) for path in (BRICK_IMAGE, CONCRETE_IMAGE, DOOR_IMAGE, ROOF_IMAGE)],
    "outputs": ["building-01-no-windows.blend", "building-01-no-windows.glb", "building-01-preview.png"],
}
with open(os.path.join(HERE, "model-report.json"), "w", encoding="utf-8") as stream:
    json.dump(report, stream, indent=2)
print("MODEL_REPORT " + json.dumps(report))
