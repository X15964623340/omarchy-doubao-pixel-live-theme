"""Build the Doubao pixel-avatar scene. Run: blender -b --factory-startup --python scene.py -- [--preview]
Writes /home/zhong/doubao-pixel-theme/blender/doubao.blend
"""
import bpy, bmesh, os, sys, math, random

PROJ = "/home/zhong/doubao-pixel-theme"
BLEND = os.path.join(PROJ, "blender", "doubao.blend")

# ---------------------------------------------------------------- palette
COLORS = {
    "H": (0x2b, 0x1d, 0x18),   # hair
    "h": (0x4a, 0x32, 0x25),   # hair highlight
    "B": (0x1a, 0x11, 0x0e),   # hair shadow
    "S": (0xf0, 0xc2, 0x9e),   # skin
    "s": (0xd9, 0xa6, 0x84),   # skin shade
    "n": (0xc4, 0x8d, 0x72),   # nose / shadow
    "C": (0xee, 0x9e, 0x8c),   # blush
    "E": (0xff, 0xfe, 0xfa),   # eye white
    "P": (0x22, 0x1a, 0x1e),   # pupil
    "L": (0x17, 0x10, 0x12),   # lash / brow
    "M": (0xa2, 0x63, 0x60),   # mouth
    "T": (0x25, 0x28, 0x38),   # top
    "c": (0x42, 0x47, 0x62),   # collar highlight
}
GLOW = (0x9a, 0xe2, 0xff)      # emissive eye highlight / dust
COLORS["G"] = GLOW

def s2l(v):
    v = v / 255.0
    return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4


W, H = 46, 70
S = 0.12                        # voxel size

def grid():
    g = {}
    cx = (W - 1) / 2.0

    def put(c, r, k):
        if 0 <= c < W and 0 <= r < H:
            g[(c, r)] = k

    def ell_in(c, r, rx, ry, ccx, ccy, slack=0.0):
        return ((c - ccx) / rx) ** 2 + ((r - ccy) / ry) ** 2 <= 1.0 + slack

    # ---- hair: bob silhouette, from the crown to the jaw line
    for row in range(H):
        for col in range(W):
            if ell_in(col, row, 13.9, 16.4, cx, 24.0):
                put(col, row, "H")
    # dissolve the very corners so the bob reads as hair, not a helmet
    for row in range(38, 42):
        for col in range(W):
            if ell_in(col, row, 13.9, 16.4, cx, 24.0) and not ell_in(col, row, 12.6, 15.2, cx, 24.0):
                if (col + row) % 2 == 0:
                    g.pop((col, row), None)

    # ---- face
    for row in range(H):
        for col in range(W):
            if ell_in(col, row, 10.3, 11.9, cx, 25.5):
                put(col, row, "S")

    # ---- bangs: straight fringe stopping just above the brows
    for row in range(9, 20):
        for col in range(W):
            if ell_in(col, row, 13.9, 15.6, cx, 24.0) and row < 18:
                put(col, row, "H")
    # one quiet highlight sweep across the crown
    for c, r in [(15, 12), (16, 11), (17, 11), (18, 11), (19, 12)]:
        put(c, r, "h")

    # ---- soft shadow under the bangs
    for col in range(W):
        if (col, 18) in g and g[(col, 18)] == "S":
            put(col, 18, "s")
        if (col, 19) in g and g[(col, 19)] == "S" and (col + 0) % 3 == 0:
            put(col, 19, "s") if (col, 19) not in g or g[(col, 19)] == "S" else None

    # ---- eyebrows
    for i in range(0, 5):
        put(15 + i, 19, "L")
        put(26 + i, 19, "L")

    # ---- eyes
    def eye(ecol, catch_side):
        for dy in range(0, 4):
            for dx in range(0, 6):
                if (dx, dy) in ((0, 0), (5, 0), (0, 3), (5, 3)):
                    continue
                put(ecol + dx, 22 + dy, "E")
        for dx in range(0, 6):
            put(ecol + dx, 21, "L")
        for dy in range(0, 3):
            for dx in range(2, 4):
                put(ecol + dx, 22 + dy, "P")
        for dy in range(0, 3):
            for dx in range(2, 4):
                put(ecol + dx, 22 + dy, "P") if dy == 2 else None
        put(ecol + (3 if catch_side else 2), 22, "G")
        for dx in range(1, 5):
            put(ecol + dx, 26, "s")

    eye(14, True)
    eye(26, False)

    # ---- nose
    put(23, 28, "n")
    put(24, 28, "n")

    # ---- blush
    for dc in (0, 1, 2):
        for row in (29, 30):
            put(13 + dc, row, "C")
            put(31 + dc, row, "C")

    # ---- mouth: a small closed smile
    put(21, 31, "M")
    put(26, 31, "M")
    for col in range(22, 26):
        put(col, 32, "M")

    # ---- neck
    for row in range(36, 42):
        for col in range(21, 27):
            put(col, row, "s" if row <= 38 else "S")

    # ---- top and shoulders
    for row in range(41, H):
        half = min(6.0 + 1.15 * (row - 40), 16.6)
        for col in range(W):
            if abs(col - cx) <= half:
                put(col, row, "T")
    # collar band with a soft V at the throat
    for col in range(int(cx) - 9, int(cx) + 10):
        put(col, 41, "c")
    for col in range(int(cx) - 2, int(cx) + 3):
        put(col, 42, "T")
    put(int(cx) - 1, 43, "T")
    put(int(cx), 43, "T")
    put(int(cx) + 1, 43, "T")

    return g

# ---------------------------------------------------------------- mesh
def build_character(g):
    verts, faces, midx = [], [], []
    mats = sorted(COLORS.keys())
    mat_index = {k: i for i, k in enumerate(mats)}

    def box(x0, z0, y, size, depth):
        x1, z1 = x0 + size, z0 + size
        y0, y1 = y - depth, y
        v = len(verts)
        verts.extend([
            (x0, y0, z0), (x1, y0, z0), (x1, y0, z1), (x0, y0, z1),
            (x0, y1, z0), (x1, y1, z0), (x1, y1, z1), (x0, y1, z1),
        ])
        fs = [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (2, 3, 7, 6),
              (1, 2, 6, 5), (0, 3, 7, 4)]
        for f in fs:
            faces.append(tuple(v + i for i in f))
        return len(faces)

    for (c, r), k in g.items():
        z0 = (H - 1 - r) * S - (H * S) / 2.0
        x0 = c * S - (W * S) / 2.0
        n = box(x0 - S * 0.008, z0 - S * 0.008, 0.0, S * 1.016, S * 1.35)
        for _ in range(6):
            midx.append(mat_index[k])

    mesh = bpy.data.meshes.new("PixelAvatar")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    for i, f in enumerate(mesh.polygons):
        f.material_index = midx[i]
    obj = bpy.data.objects.new("PixelAvatar", mesh)
    bpy.context.collection.objects.link(obj)

    for k in mats:
        m = bpy.data.materials.new("px_" + k)
        m.use_nodes = True
        bsdf = m.node_tree.nodes["Principled BSDF"]
        rgb = COLORS[k]
        col = (s2l(rgb[0]), s2l(rgb[1]), s2l(rgb[2]), 1.0)
        # sRGB -> linear-ish: use plain values, EEVEE treats as sRGB pickers
        bsdf.inputs["Base Color"].default_value = col
        bsdf.inputs["Roughness"].default_value = 0.55
        if k in ("E", "P"):
            bsdf.inputs["Roughness"].default_value = 0.25
        if k == "G":
            bsdf.inputs["Emission Color"].default_value = col
            bsdf.inputs["Emission Strength"].default_value = 3.2
        else:
            bsdf.inputs["Emission Color"].default_value = col
            bsdf.inputs["Emission Strength"].default_value = 0.34
        mesh.materials.append(m)
    return obj

# ---------------------------------------------------------------- smooth helpers
def smooth_obj(name, loc, scale, color, strength, radius=1.0):
    color = (s2l(int(color[0] * 255)), s2l(int(color[1] * 255)), s2l(int(color[2] * 255)))
    bpy.ops.mesh.primitive_circle_add(vertices=128, radius=radius, fill_type="NGON", location=loc)
    o = bpy.context.object
    o.name = name
    o.scale = scale
    o.rotation_euler = (math.radians(90), 0, 0)
    m = bpy.data.materials.new(name + "_m")
    m.use_nodes = True
    nt = m.node_tree
    for n in list(nt.nodes):
        if n.type != "OUTPUT_MATERIAL":
            nt.nodes.remove(n)
    out = nt.nodes["Material Output"]
    em = nt.nodes.new("ShaderNodeEmission")
    em.inputs["Color"].default_value = (*color, 1.0)
    em.inputs["Strength"].default_value = strength
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sub = nt.nodes.new("ShaderNodeVectorMath")
    sub.operation = "SUBTRACT"
    sub.inputs[1].default_value = (0.5, 0.5, 0.0)
    ln = nt.nodes.new("ShaderNodeVectorMath")
    ln.operation = "LENGTH"
    nt.links.new(tc.outputs["Generated"], sub.inputs[0])
    nt.links.new(sub.outputs["Vector"], ln.inputs[0])
    grad = ln
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    ramp.color_ramp.elements[0].position = 0.0
    ramp.color_ramp.elements[1].position = 1.0
    fall = nt.nodes.new("ShaderNodeValToRGB")
    fall.color_ramp.elements[0].position = 0.0
    fall.color_ramp.elements[0].color = (1, 1, 1, 1)
    fall.color_ramp.elements[1].position = 0.35
    fall.color_ramp.elements[1].color = (0.62, 0.62, 0.62, 1)
    e2 = fall.color_ramp.elements.new(0.60)
    e2.color = (0.30, 0.30, 0.30, 1)
    e3 = fall.color_ramp.elements.new(0.95)
    e3.color = (0, 0, 0, 1)
    nt.links.new(grad.outputs["Value"], fall.inputs["Fac"])
    mix = nt.nodes.new("ShaderNodeMixRGB")
    mix.blend_type = "MULTIPLY"
    mix.inputs["Fac"].default_value = 1.0
    mix.inputs["Color1"].default_value = (*color, 1.0)
    nt.links.new(fall.outputs["Color"], mix.inputs["Color2"])
    nt.links.new(mix.outputs["Color"], em.inputs["Color"])
    nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
    o.data.materials.append(m)
    return o

# ---------------------------------------------------------------- scene
def reset():
    bpy.ops.wm.read_factory_settings(use_empty=True)

reset()
sc = bpy.context.scene

g = grid()
char = build_character(g)
char.location = (0, 0, -1.5)

# backdrop: huge vertical gradient plane behind
bpy.ops.mesh.primitive_plane_add(size=200, location=(0, 7.0, 0))
backdrop = bpy.context.object
backdrop.name = "Backdrop"
backdrop.rotation_euler = (math.radians(90), 0, 0)
bm = bpy.data.materials.new("backdrop_m")
bm.use_nodes = True
nt = bm.node_tree
for n in list(nt.nodes):
    if n.type != "OUTPUT_MATERIAL":
        nt.nodes.remove(n)
out = nt.nodes["Material Output"]
em = nt.nodes.new("ShaderNodeEmission")
em.inputs["Strength"].default_value = 1.0
ramp = nt.nodes.new("ShaderNodeValToRGB")
tc = nt.nodes.new("ShaderNodeTexCoord")
sep = nt.nodes.new("ShaderNodeSeparateXYZ")
mapping = nt.nodes.new("ShaderNodeMapping")
mapping.inputs["Scale"].default_value = (1, 1, 1)
nt.links.new(tc.outputs["Generated"], mapping.inputs["Vector"])
nt.links.new(mapping.outputs["Vector"], sep.inputs["Vector"])
nt.links.new(sep.outputs["Y"], ramp.inputs["Fac"])
ramp.color_ramp.elements[0].position = 0.0
ramp.color_ramp.elements[0].color = (0.040, 0.062, 0.115, 1)
ramp.color_ramp.elements[1].position = 1.0
ramp.color_ramp.elements[1].color = (0.004, 0.007, 0.016, 1)
e = ramp.color_ramp.elements.new(0.5)
e.color = (0.014, 0.024, 0.048, 1)
# radial vignette from the plane centre
sub2 = nt.nodes.new("ShaderNodeVectorMath")
sub2.operation = "SUBTRACT"
sub2.inputs[1].default_value = (0.5, 0.5, 0.0)
len2 = nt.nodes.new("ShaderNodeVectorMath")
len2.operation = "LENGTH"
nt.links.new(tc.outputs["Generated"], sub2.inputs[0])
nt.links.new(sub2.outputs["Vector"], len2.inputs[0])
vig = nt.nodes.new("ShaderNodeValToRGB")
vig.color_ramp.elements[0].position = 0.0
vig.color_ramp.elements[0].color = (1, 1, 1, 1)
vig.color_ramp.elements[1].position = 0.58
vig.color_ramp.elements[1].color = (0.30, 0.30, 0.30, 1)
nt.links.new(len2.outputs["Value"], vig.inputs["Fac"])
mul = nt.nodes.new("ShaderNodeMixRGB")
mul.blend_type = "MULTIPLY"
mul.inputs["Fac"].default_value = 1.0
nt.links.new(ramp.outputs["Color"], mul.inputs["Color1"])
nt.links.new(vig.outputs["Color"], mul.inputs["Color2"])
nt.links.new(mul.outputs["Color"], em.inputs["Color"])
nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
backdrop.data.materials.append(bm)

# glow disc behind the character
disc = smooth_obj("GlowDisc", (0, 3.0, 0.1), (3.8, 3.8, 1.0), (0.20, 0.47, 1.0), 0.78, radius=1.0)

# dust cubes
random.seed(7)
dust = []
for i in range(70):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, 0))
    d = bpy.context.object
    d.name = f"dust_{i}"
    s = random.uniform(0.015, 0.06)
    d.scale = (s, s, s)
    ang = random.uniform(0, math.tau)
    rad = random.uniform(2.4, 6.2)
    d.location = (math.cos(ang) * rad, random.uniform(-2.2, 1.6), random.uniform(-2.6, 2.9))
    m = bpy.data.materials.new(f"dust_m_{i}")
    m.use_nodes = True
    nd = m.node_tree.nodes["Principled BSDF"]
    nd.inputs["Base Color"].default_value = (0.55, 0.85, 1.0, 1)
    nd.inputs["Emission Color"].default_value = (0.55, 0.85, 1.0, 1)
    nd.inputs["Emission Strength"].default_value = random.uniform(0.5, 2.2)
    d.data.materials.append(m)
    dust.append((d, ang, rad, d.location[2], random.uniform(0, math.tau)))

# rings: a thin luminous orbit behind the head
def ring(name, radius, minor, loc, rot, color, strength):
    bpy.ops.mesh.primitive_torus_add(major_radius=radius, minor_radius=minor,
                                     major_segments=256, minor_segments=8, location=loc)
    o = bpy.context.object
    o.name = name
    o.rotation_euler = rot
    m = bpy.data.materials.new(name + "_m")
    m.use_nodes = True
    nd = m.node_tree.nodes["Principled BSDF"]
    c = (s2l(color[0]) if color[0] > 1 else color[0],
         s2l(color[1]) if color[1] > 1 else color[1],
         s2l(color[2]) if color[2] > 1 else color[2], 1.0)
    nd.inputs["Base Color"].default_value = c
    nd.inputs["Emission Color"].default_value = c
    nd.inputs["Emission Strength"].default_value = strength
    o.data.materials.append(m)
    return o

ring_main = ring("RingMain", 2.45, 0.026, (0, 1.05, 0.30), (math.radians(90), 0, math.radians(-12)), (96, 170, 255), 0.95)
ring_main.scale = (1.0, 0.72, 1.0)
ring_far = ring("RingFar", 3.95, 0.05, (0, 1.9, 0.02), (math.radians(90), 0, math.radians(18)), (70, 130, 225), 0.26)
ring_far.scale = (1.0, 0.62, 1.0)

# lights
def area(name, loc, energy, color, size, rot):
    bpy.ops.object.light_add(type="AREA", location=loc)
    L = bpy.context.object
    L.name = name
    L.data.energy = energy
    L.data.color = color
    L.data.size = size
    L.rotation_euler = rot
    return L

key = area("Key", (-4.5, -5.0, 4.2), 420, (1.0, 0.86, 0.72), 6, (math.radians(62), 0, math.radians(-38)))
rim = area("Rim", (5.2, -1.6, 2.2), 480, (0.40, 0.75, 1.0), 3, (math.radians(78), 0, math.radians(112)))
top = area("Top", (0.6, -2.0, 6.5), 140, (0.72, 0.9, 1.0), 5, (math.radians(18), 0, 0))

world = bpy.data.worlds.new("W")
sc.world = world
world.use_nodes = True
bg = world.node_tree.nodes["Background"]
bg.inputs["Color"].default_value = (0.008, 0.014, 0.03, 1)
bg.inputs["Strength"].default_value = 1.0

# camera
bpy.ops.object.camera_add(location=(0, -20.0, 0.55))
cam = bpy.context.object
cam.data.lens = 55
cam.rotation_euler = (math.radians(90), 0, 0)
sc.camera = cam
cam.data.dof.use_dof = True
cam.data.dof.focus_distance = 30.0
cam.data.dof.aperture_fstop = 8.0

# ---------------------------------------------------------------- animation
FPS, FRAMES = 24, 240
sc.render.fps = FPS
sc.frame_start = 1
sc.frame_end = FRAMES
sc.render.engine = "BLENDER_EEVEE"
sc.eevee.taa_render_samples = 24
sc.render.resolution_x = 3840
sc.render.resolution_y = 2160

turns = 1  # one full cycle over FRAMES frames
for f in range(1, FRAMES + 1):
    t = (f - 1) / float(FRAMES)
    a = math.tau * t * turns
    # character breathing bob + tiny sway
    char.location.z = -1.5 + 0.06 * math.sin(a)
    char.rotation_euler = (math.radians(1.2) * math.sin(a + 0.6), math.radians(1.0) * math.sin(a), math.radians(2.2) * math.sin(a))
    char.keyframe_insert("location", frame=f)
    char.keyframe_insert("rotation_euler", frame=f)
    # dust drifting in circles and rising/falling
    for (d, ang0, rad, z0, ph) in dust:
        ang = ang0 + 0.35 * math.sin(a + ph)
        d.location.x = math.cos(ang) * rad
        d.location.y = math.sin(ang) * rad * 0.35 + 0.6 * math.sin(a + ph)
        d.location.z = z0 + 0.25 * math.sin(a + ph * 2)
        d.keyframe_insert("location", frame=f)
    # light breathing
    key.data.energy = 420 - 30 * math.sin(a)
    key.data.keyframe_insert("energy", frame=f)
    rim.data.energy = 480 + 55 * math.sin(a + 1.9)
    rim.data.keyframe_insert("energy", frame=f)
    strength_in = disc.data.materials[0].node_tree.nodes["Emission"].inputs["Strength"]
    strength_in.default_value = 0.55 + 0.12 * math.sin(a)
    strength_in.keyframe_insert("default_value", frame=f)
    # rings breathe and tilt
    ring_main.rotation_euler.y = math.radians(3) * math.sin(a)
    ring_main.keyframe_insert("rotation_euler", frame=f)
    ring_far.rotation_euler.y = math.radians(4) * math.sin(a + 2.1)
    ring_far.keyframe_insert("rotation_euler", frame=f)
    # camera float
    cam.location.x = 0.14 * math.sin(a)
    cam.location.z = 0.30 + 0.06 * math.sin(a + 1.2)
    cam.rotation_euler.z = math.radians(0.7) * math.sin(a)
    cam.keyframe_insert("location", frame=f)
    cam.keyframe_insert("rotation_euler", frame=f)

# every frame is keyed, so interpolation between keys is irrelevant

# ---------------------------------------------------------------- compositor
ng = bpy.data.node_groups.new("Comp", "CompositorNodeTree")
sc.compositing_node_group = ng
ng.interface.new_socket(name="Image", in_out="OUTPUT", socket_type="NodeSocketColor")
rl = ng.nodes.new("CompositorNodeRLayers")
rl.scene = sc
gl = ng.nodes.new("CompositorNodeGlare")
gl.inputs["Type"].default_value = "Fog Glow"
gl.inputs["Quality"].default_value = "High"
gl.inputs["Threshold"].default_value = 0.9
gl.inputs["Size"].default_value = 0.75
gl.inputs["Strength"].default_value = 0.32
out = ng.nodes.new("NodeGroupOutput")
ng.links.new(rl.outputs["Image"], gl.inputs["Image"])
ng.links.new(gl.outputs[0], out.inputs["Image"])

sc.render.image_settings.file_format = "PNG"
sc.render.image_settings.color_mode = "RGB"
sc.view_settings.view_transform = "Standard"
sc.view_settings.look = "None"

bpy.ops.wm.save_as_mainfile(filepath=BLEND)
print("saved", BLEND, "voxels:", len(g))
