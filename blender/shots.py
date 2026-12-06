"""Render the three stills from the voxel scene.

    blender -b --python shots.py -- [scale] [samples] [outdir] [only]

Each shot is a camera orbit: azimuth / elevation / distance around the bust,
so all three keep the same three-quarter read.
"""
import bpy, sys, os, math, time, mathutils

BLEND = "/home/zhong/doubao-pixel-theme/blender/doubao.blend"
bpy.ops.wm.open_mainfile(filepath=BLEND)
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
scale = float(argv[0]) if len(argv) > 0 else 0.25
samples = int(argv[1]) if len(argv) > 1 else 16
outdir = argv[2] if len(argv) > 2 else "/tmp/dbvox"

SHOTS = {
    "1-doubao-pixel": dict(az=-14, el=4.0, dist=33, lens=50, target=(0, 0.4, -1.8)),
    "2-doubao-close": dict(az=-24, el=5.0, dist=24, lens=55, target=(0, 0.4, -0.9)),
    "3-doubao-wide":  dict(az=-8,  el=6.0, dist=52, lens=45, target=(0, 0.4, -2.0)),
}

def aim(cam, target):
    d = mathutils.Vector(target) - cam.location
    cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()

os.makedirs(outdir, exist_ok=True)
sc = bpy.context.scene
sc.render.resolution_percentage = int(scale * 100)
sc.eevee.taa_render_samples = samples
cam = sc.camera

only = argv[3] if len(argv) > 3 else ""
for name, cfg in SHOTS.items():
    if only and only not in name:
        continue
    cam.animation_data_clear()
    az, el, dist = math.radians(cfg["az"]), math.radians(cfg["el"]), cfg["dist"]
    tgt = cfg["target"]
    cam.location = (tgt[0] + dist * math.cos(el) * math.sin(az),
                    tgt[1] - dist * math.cos(el) * math.cos(az),
                    tgt[2] + dist * math.sin(el))
    cam.data.lens = cfg["lens"]
    aim(cam, tgt)
    cam.data.dof.focus_distance = dist
    sc.frame_set(1)
    sc.render.filepath = os.path.join(outdir, name + ".png")
    t = time.time()
    bpy.ops.render.render(write_still=True)
    print("SHOT", name, round(time.time() - t, 2), "s")
