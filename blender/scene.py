"""Build the Doubao voxel scene: a true 3D voxel portrait.

The head is a rounded voxel box with a flat face plate, the hair is a shell of
cubes around it, and every feature is painted per cell, so the 3/4 camera sees
real cube volume instead of an extruded sprite.

Run:  blender -b --factory-startup --python scene.py
Writes /home/zhong/doubao-pixel-theme/blender/doubao.blend
"""
import bpy, os, math, random

PROJ = "/home/zhong/doubao-pixel-theme"
BLEND = os.path.join(PROJ, "blender", "doubao.blend")

# ---------------------------------------------------------------- palette
COLORS = {
    "H": (0x3c, 0x2a, 0x20),   # hair
    "h": (0x55, 0x3c, 0x2b),   # hair highlight
    "B": (0x22, 0x16, 0x11),   # hair shadow
    "S": (0xf2, 0xc6, 0xa2),   # skin
    "s": (0xdd, 0xab, 0x88),   # skin shade
    "n": (0xd3, 0x9d, 0x80),   # nose / skin deep shade
    "C": (0xea, 0xa8, 0x9a),   # blush
    "E": (0xff, 0xfd, 0xf8),   # eye white
    "P": (0x15, 0x11, 0x15),   # pupil
    "L": (0x2c, 0x1e, 0x18),   # lash / brow
    "M": (0xa8, 0x62, 0x60),   # mouth
    "T": (0x2b, 0x30, 0x45),   # top
    "c": (0x47, 0x51, 0x70),   # collar
    "G": (0x9a, 0xe2, 0xff),   # emissive catchlight
}

def s2l(v):
    v = v / 255.0
    return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4


V = 0.26                        # voxel edge, world units
GAP = 0.07                      # seam between two cubes, fraction of V
BEVEL = 0.030

HEAD_RX, HEAD_RY, HEAD_RZ = 9.6, 9.1, 11.5
FACE_Y = -9.0                   # flat face plate sits on this plane


def in_head(x, y, z, p=3.6):
    """Rounded voxel box, slightly tapered towards the chin."""
    taper = 1.0
    if z < -1.0:
        taper = max(0.68, 1.0 - 0.26 * ((-z - 1.0) / 10.4) ** 1.3)
    return ((abs(x) / (HEAD_RX * taper)) ** p
            + (abs(y) / HEAD_RY) ** p
            + (abs(z) / HEAD_RZ) ** p) <= 1.0


def in_hair(x, y, z, p=3.2):
    return ((abs(x) / 11.6) ** p + (abs(y - 1.3) / 10.6) ** p
            + (abs(z - 0.8) / 13.0) ** p) <= 1.0

# ---------------------------------------------------------------- lattice
def build_grid():
    """Fill a dict of integer cells -> colour key."""
    g = {}

    # ---- head volume
    for x in range(-11, 12):
        for y in range(-11, 12):
            for z in range(-13, 13):
                if in_head(x, y, z):
                    g[(x, y, z)] = "S"

    # ---- flatten the face into a plate so the features land on one plane
    fronts = {}
    for (x, y, z), k in g.items():
        fronts.setdefault((x, z), y)
        if y < fronts[(x, z)]:
            fronts[(x, z)] = y
    for x in range(-6, 7):
        for z in range(-10, 6):
            if (x, z) not in fronts:
                continue
            if (abs(x) / 6.2) ** 4 + ((z + 2.0) / 8.4) ** 4 > 1.0:
                continue
            y0 = fronts[(x, z)]
            for y in range(int(FACE_Y), int(y0) + 1):
                g[(x, y, z)] = "S"
            fronts[(x, z)] = int(FACE_Y)

    # ---- hair: a shell of cubes around the head
    for x in range(-12, 13):
        for y in range(-11, 12):
            for z in range(-15, 14):
                if not in_hair(x, y, z):
                    continue
                if in_head(x, y, z):
                    continue
                # bob: below the jaw the hair only hangs at the sides / back
                if z < -8.0:
                    if abs(x) < 6.6 and y < 3.0:
                        continue
                    if z < -14.5:
                        continue
                # open the face window: a straight fringe above the brows
                if y < -2 and abs(x) <= 6.6 and -11 < z <= 5.2:
                    continue
                g[(x, y, z)] = "H"

    # ---- a lighter band along the crown, where the key light hits
    for (x, y, z), k in list(g.items()):
        if k == "H" and z >= 7 and y > -6:
            g[(x, y, z)] = "h"

    # ---- face features, painted onto the front-most cell of each column
    front = {}
    for (x, y, z), k in g.items():
        if k != "S":
            continue
        if (x, z) not in front or y < front[(x, z)]:
            front[(x, z)] = y

    def feature(x, z):
        ax = abs(x)
        # eyebrows: one row, clear of the fringe
        if z == 4 and 2.4 <= ax <= 5.8:
            return "L"
        # lash line, a single row along the top of the eye
        for cx in (-4.4, 4.4):
            if z == 2 and abs(x - cx) <= 2.2:
                return "L"
        # pupil, a touch towards the nose (tested before the white)
        for cx in (-4.4, 4.4):
            px = cx
            if ((x - px) / 1.0) ** 2 + ((z + 0.1) / 1.15) ** 2 <= 1.0:
                return "P"
        # eye white, a rounded rectangle
        for cx in (-4.4, 4.4):
            if (abs(x - cx) / 2.55) ** 4 + (abs(z) / 2.05) ** 4 <= 1.0:
                return "E"
        # catchlight at the upper inner corner of the pupil
        for cx in (-4.4, 4.4):
            gx = cx + (0.85 if cx < 0 else -0.85)
            if ((x - gx) / 0.55) ** 2 + ((z - 0.9) / 0.55) ** 2 <= 1.0:
                return "G"
        # nose
        if 0 <= x <= 1 and z == -2:
            return "n"
        # blush
        if 4.2 <= ax <= 5.6 and z == -3:
            return "C"
        # mouth: a small smile, the corners a row higher than the middle
        if z == -5 and ax <= 1:
            return "M"
        if z == -4 and ax == 2:
            return "M"
        return None

    for (x, z), y in front.items():
        k = feature(x, z)
        if k:
            g[(x, y, z)] = k

    # ---- neck
    for z in range(-16, -10):
        for x in range(-4, 5):
            for y in range(-4, 5):
                if abs(x) <= 3.3 and abs(y + 0.6) <= 3.3:
                    g[(x, y, z)] = "S" if z >= -13 else "s"

    # ---- shoulders: a square bust, wide and flat on top, slightly wider below
    for z in range(-27, -13):
        t = (-13 - z) / 14.0
        if z >= -13.5:
            hw = 4.6
        elif z >= -15:
            hw = 4.6 + (8.4 - 4.6) * ((-13 - z) / 2.0)
        elif z >= -17:
            hw = 8.4 + (11.8 - 8.4) * ((-15 - z) / 2.0)
        else:
            hw = 11.8 + 1.6 * t
        hd = 5.2 + 1.2 * t
        for x in range(-int(hw) - 1, int(hw) + 2):
            for y in range(-int(hd) - 1, int(hd) + 2):
                if (abs(x) / hw) ** 4 + (abs(y + 1.8) / hd) ** 4 <= 1.0:
                    g[(x, y, z)] = "T"
    # collar band with a soft V at the throat
    for (x, y, z), k in list(g.items()):
        if k != "T":
            continue
        if z == -16 and abs(x) <= 10.0:
            g[(x, y, z)] = "c"
        if z in (-13, -12) and abs(x) <= 1.6:
            g[(x, y, z)] = "s"

    return g


def shell_cells(g):
    """Keep two layers of cubes; everything deeper is invisible."""
    dirs = ((1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1))
    out = []
    for cell in g:
        x, y, z = cell
        keep = False
        for dx, dy, dz in dirs:
            for step in (1, 2):
                if (x + dx * step, y + dy * step, z + dz * step) not in g:
                    keep = True
                    break
            if keep:
                break
        if keep:
            out.append(cell)
    return out


def build_mesh(cells, g):
    verts, faces, midx = [], [], []
    mats = sorted(COLORS.keys())
    mi = {k: i for i, k in enumerate(mats)}
    size = V * (1.0 - GAP)
    h = size / 2.0

    for (x, y, z) in cells:
        cx, cy, cz = x * V, y * V, z * V
        v = len(verts)
        verts.extend([
            (cx - h, cy - h, cz - h), (cx + h, cy - h, cz - h),
            (cx + h, cy - h, cz + h), (cx - h, cy - h, cz + h),
            (cx - h, cy + h, cz - h), (cx + h, cy + h, cz - h),
            (cx + h, cy + h, cz + h), (cx - h, cy + h, cz + h),
        ])
        for f in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4),
                  (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7)):
            faces.append(tuple(v + i for i in f))
        for _ in range(6):
            midx.append(mi[g[(x, y, z)]])

    mesh = bpy.data.meshes.new("VoxelDoubao")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    for i, p in enumerate(mesh.polygons):
        p.material_index = midx[i]
    obj = bpy.data.objects.new("VoxelDoubao", mesh)
    bpy.context.collection.objects.link(obj)

    for k in mats:
        m = bpy.data.materials.new("vx_" + k)
        m.use_nodes = True
        bsdf = m.node_tree.nodes["Principled BSDF"]
        rgb = COLORS[k]
        col = (s2l(rgb[0]), s2l(rgb[1]), s2l(rgb[2]), 1.0)
        bsdf.inputs["Base Color"].default_value = col
        bsdf.inputs["Roughness"].default_value = 0.6
        bsdf.inputs["Emission Color"].default_value = col
        if k == "G":
            bsdf.inputs["Emission Strength"].default_value = 2.2
            bsdf.inputs["Roughness"].default_value = 0.3
        elif k == "P":
            bsdf.inputs["Emission Strength"].default_value = 0.0
            bsdf.inputs["Roughness"].default_value = 0.7
        elif k in ("E",):
            bsdf.inputs["Emission Strength"].default_value = 0.06
            bsdf.inputs["Roughness"].default_value = 0.45
        else:
            bsdf.inputs["Emission Strength"].default_value = 0.03
        mesh.materials.append(m)

    bev = obj.modifiers.new("bevel", "BEVEL")
    bev.width = V * BEVEL
    bev.segments = 2
    bev.limit_method = "ANGLE"
    bev.angle_limit = math.radians(30)
    if hasattr(bev, "use_clamp_overlap"):
        bev.use_clamp_overlap = True
    return obj

# ---------------------------------------------------------------- helpers
def ring(name, radius, minor, loc, rot, color, strength):
    bpy.ops.mesh.primitive_torus_add(major_radius=radius, minor_radius=minor,
                                     major_segments=256, minor_segments=8, location=loc)
    o = bpy.context.object
    o.name = name
    o.rotation_euler = rot
    m = bpy.data.materials.new(name + "_m")
    m.use_nodes = True
    nd = m.node_tree.nodes["Principled BSDF"]
    c = (color[0], color[1], color[2], 1.0)
    nd.inputs["Base Color"].default_value = c
    nd.inputs["Emission Color"].default_value = c
    nd.inputs["Emission Strength"].default_value = strength
    o.data.materials.append(m)
    return o


def look_at(obj, target):
    """Aim an object at a point (cameras and lights look down -Z)."""
    import mathutils
    d = mathutils.Vector(target) - obj.location
    obj.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()

# ---------------------------------------------------------------- scene
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene

g = build_grid()
cells = shell_cells(g)
char = build_mesh(cells, g)
print("VOXELS filled:", len(g), "rendered:", len(cells))

# backdrop: navy gradient plus a soft blue halo behind the head
bpy.ops.mesh.primitive_plane_add(size=260, location=(0, 16.0, 0))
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
nt.links.new(tc.outputs["Generated"], sep.inputs["Vector"])
nt.links.new(sep.outputs["Y"], ramp.inputs["Fac"])
ramp.color_ramp.elements[0].position = 0.0
ramp.color_ramp.elements[0].color = (0.030, 0.046, 0.085, 1)
ramp.color_ramp.elements[1].position = 1.0
ramp.color_ramp.elements[1].color = (0.003, 0.005, 0.012, 1)
e = ramp.color_ramp.elements.new(0.46)
e.color = (0.010, 0.018, 0.038, 1)

# radial halo
sub2 = nt.nodes.new("ShaderNodeVectorMath")
sub2.operation = "SUBTRACT"
sub2.inputs[1].default_value = (0.5, 0.56, 0.0)
len2 = nt.nodes.new("ShaderNodeVectorMath")
len2.operation = "LENGTH"
nt.links.new(tc.outputs["Generated"], sub2.inputs[0])
nt.links.new(sub2.outputs["Vector"], len2.inputs[0])
halo = nt.nodes.new("ShaderNodeValToRGB")
halo.color_ramp.interpolation = "EASE"
halo.color_ramp.elements[0].position = 0.0
halo.color_ramp.elements[0].color = (0.075, 0.215, 0.55, 1)
halo.color_ramp.elements[1].position = 0.055
halo.color_ramp.elements[1].color = (0, 0, 0, 1)
h2 = halo.color_ramp.elements.new(0.018)
h2.color = (0.030, 0.090, 0.230, 1)
nt.links.new(len2.outputs["Value"], halo.inputs["Fac"])

add = nt.nodes.new("ShaderNodeMixRGB")
add.blend_type = "ADD"
add.inputs["Fac"].default_value = 1.0
nt.links.new(ramp.outputs["Color"], add.inputs["Color1"])
nt.links.new(halo.outputs["Color"], add.inputs["Color2"])
nt.links.new(add.outputs["Color"], em.inputs["Color"])
nt.links.new(em.outputs["Emission"], out.inputs["Surface"])
backdrop.data.materials.append(bm)

# floating cubes, kept out of the face so they don't speckle it
random.seed(11)
dust = []
while len(dust) < 80:
    ang = random.uniform(0, math.tau)
    rad = random.uniform(4.0, 9.5)
    z0 = random.uniform(-6.0, 5.0)
    px = math.cos(ang) * rad
    py = math.sin(ang) * rad * 0.45 + 1.0
    if py < 1.0 and abs(px) < 9.0 and -6.5 < z0 < 6.0:
        continue
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=(0, 0, 0))
    d = bpy.context.object
    d.name = f"dust_{len(dust)}"
    s = random.uniform(0.05, 0.14)
    d.scale = (s, s, s)
    d.location = (px, py, z0)
    m = bpy.data.materials.new(f"dust_m_{len(dust)}")
    m.use_nodes = True
    nd = m.node_tree.nodes["Principled BSDF"]
    tint = random.choice([(0.55, 0.85, 1.0), (0.40, 0.62, 1.0), (0.62, 0.9, 1.0), (0.42, 0.50, 0.88)])
    nd.inputs["Base Color"].default_value = (*tint, 1)
    nd.inputs["Emission Color"].default_value = (*tint, 1)
    nd.inputs["Emission Strength"].default_value = random.uniform(0.35, 1.30)
    nd.inputs["Roughness"].default_value = 0.5
    d.data.materials.append(m)
    dust.append((d, ang, rad, z0, random.uniform(0, math.tau)))

# orbit rings around the head
ring_main = ring("RingMain", 3.85, 0.028, (0, 3.4, 1.2), (math.radians(90), 0, math.radians(-14)), (0.37, 0.66, 1.0), 0.9)
ring_main.scale = (1.0, 0.74, 1.0)
ring_far = ring("RingFar", 5.60, 0.050, (0, 5.0, 0.1), (math.radians(90), 0, math.radians(19)), (0.27, 0.50, 0.88), 0.22)
ring_far.scale = (1.0, 0.62, 1.0)

# ---------------------------------------------------------------- lights
def area(name, loc, energy, color, size, target):
    bpy.ops.object.light_add(type="AREA", location=loc)
    L = bpy.context.object
    L.name = name
    L.data.energy = energy
    L.data.color = color
    L.data.size = size
    look_at(L, target)
    return L

key = area("Key", (-9.0, -10.0, 8.0), 950, (1.0, 0.90, 0.80), 7, (0, 0, -0.5))
top = area("Top", (1.0, 7.0, 8.0), 380, (0.60, 0.76, 1.0), 6, (0, 0.5, 0))
rim = area("Rim", (10.5, -2.0, 3.5), 1150, (0.48, 0.74, 1.0), 4.5, (0, 0, 0.5))
fill = area("Fill", (2.0, -13.0, -3.0), 220, (0.52, 0.68, 1.0), 9, (0, 0, -2.0))

# sun: long shadows across the cubes, makes the seams read
bpy.ops.object.light_add(type="SUN", location=(-8, -8, 12))
sun = bpy.context.object
sun.name = "Sun"
sun.data.energy = 1.35
sun.data.angle = math.radians(14)
sun.data.color = (1.0, 0.94, 0.87)
look_at(sun, (3.0, 2.0, -1.0))

world = bpy.data.worlds.new("W")
sc.world = world
world.use_nodes = True
bg = world.node_tree.nodes["Background"]
bg.inputs["Color"].default_value = (0.011, 0.018, 0.038, 1)
bg.inputs["Strength"].default_value = 1.05

# ---------------------------------------------------------------- render setup
sc.render.engine = "BLENDER_EEVEE"
sc.eevee.taa_render_samples = 32
if hasattr(sc.eevee, "use_raytracing"):
    sc.eevee.use_raytracing = True
sc.render.resolution_x = 3840
sc.render.resolution_y = 2160
sc.render.fps = 24
sc.frame_start = 1
sc.frame_end = 240

bpy.ops.object.camera_add(location=(0, -34, 2.4))
cam = bpy.context.object
cam.data.lens = 50
sc.camera = cam
cam.data.dof.use_dof = True
cam.data.dof.focus_distance = 34.0
cam.data.dof.aperture_fstop = 5.6

# ---------------------------------------------------------------- animation
FPS, FRAMES = 24, 240
TARGET = (0.0, 0.4, -1.8)
BASE_AZ, BASE_EL, BASE_D = math.radians(-14), math.radians(4.0), 33.0

for f in range(1, FRAMES + 1):
    t = (f - 1) / float(FRAMES)
    a = math.tau * t

    char.location.z = 0.05 * math.sin(a)
    char.rotation_euler = (math.radians(0.6) * math.sin(a + 0.7),
                           0.0,
                           math.radians(2.2) * math.sin(a))
    char.keyframe_insert("location", frame=f)
    char.keyframe_insert("rotation_euler", frame=f)

    az = BASE_AZ + math.radians(1.6) * math.sin(a)
    el = BASE_EL + math.radians(0.7) * math.sin(a + 1.1)
    dist = BASE_D + 0.35 * math.sin(a + 2.0)
    cam.location = (TARGET[0] + dist * math.cos(el) * math.sin(az),
                    TARGET[1] - dist * math.cos(el) * math.cos(az),
                    TARGET[2] + dist * math.sin(el))
    look_at(cam, TARGET)
    cam.keyframe_insert("location", frame=f)
    cam.keyframe_insert("rotation_euler", frame=f)

    for (d, ang0, rad, z0, ph) in dust:
        ang = ang0 + 0.18 * math.sin(a + ph)
        d.location.x = math.cos(ang) * rad
        d.location.y = math.sin(ang) * rad * 0.45 + 1.0
        d.location.z = z0 + 0.35 * math.sin(a + ph * 2)
        d.rotation_euler = (0.2 * math.sin(a + ph), 0.2 * math.sin(a + ph + 1.0), 0.35 * a + ph)
        d.keyframe_insert("location", frame=f)
        d.keyframe_insert("rotation_euler", frame=f)

    key.data.energy = 950 - 60 * math.sin(a)
    key.data.keyframe_insert("energy", frame=f)
    rim.data.energy = 1150 + 120 * math.sin(a + 1.9)
    rim.data.keyframe_insert("energy", frame=f)

    ring_main.rotation_euler.y = math.radians(3) * math.sin(a)
    ring_main.keyframe_insert("rotation_euler", frame=f)
    ring_far.rotation_euler.y = math.radians(4) * math.sin(a + 2.1)
    ring_far.keyframe_insert("rotation_euler", frame=f)

# ---------------------------------------------------------------- compositor
ng = bpy.data.node_groups.new("Comp", "CompositorNodeTree")
sc.compositing_node_group = ng
ng.interface.new_socket(name="Image", in_out="OUTPUT", socket_type="NodeSocketColor")
rl = ng.nodes.new("CompositorNodeRLayers")
rl.scene = sc
out_n = ng.nodes.new("NodeGroupOutput")
try:
    gl = ng.nodes.new("CompositorNodeGlare")
    gl.inputs["Type"].default_value = "Bloom"
    gl.inputs["Quality"].default_value = "High"
    gl.inputs["Threshold"].default_value = 1.0
    gl.inputs["Size"].default_value = 0.7
    gl.inputs["Strength"].default_value = 0.20
    ng.links.new(rl.outputs["Image"], gl.inputs["Image"])
    ng.links.new(gl.outputs[0], out_n.inputs["Image"])
except Exception as exc:
    print("glare skipped:", exc)
    ng.links.new(rl.outputs["Image"], out_n.inputs["Image"])

sc.render.image_settings.file_format = "PNG"
sc.render.image_settings.color_mode = "RGB"
sc.view_settings.view_transform = "AgX"
sc.view_settings.look = "AgX - Medium High Contrast"

bpy.ops.wm.save_as_mainfile(filepath=BLEND)
print("saved", BLEND, "voxels:", len(cells))
