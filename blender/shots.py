import bpy, sys, os, math, time

BLEND = "/home/zhong/doubao-pixel-theme/blender/doubao.blend"
bpy.ops.wm.open_mainfile(filepath=BLEND)
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
scale = float(argv[0]) if len(argv) > 0 else 0.25
samples = int(argv[1]) if len(argv) > 1 else 16
outdir = argv[2] if len(argv) > 2 else "/tmp/dbpshots"

SHOTS = {
    "1-doubao-pixel": dict(loc=(0, -20, 0.356), lens=55, rot=90),
    "2-doubao-close": dict(loc=(0, -34, 0.50), lens=55, rot=90),
    "3-doubao-wide": dict(loc=(0, -56, 0.15), lens=40, rot=90),
}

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
    cam.location = cfg["loc"]
    cam.data.lens = cfg["lens"]
    cam.rotation_euler = (math.radians(cfg["rot"]), 0, 0)
    cam.data.dof.focus_distance = abs(cfg["loc"][1])
    sc.frame_set(1)
    sc.render.filepath = os.path.join(outdir, name + ".png")
    t = time.time()
    bpy.ops.render.render(write_still=True)
    print("SHOT", name, round(time.time() - t, 2), "s")
