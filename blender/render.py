import bpy, sys, os, time

BLEND = "/home/zhong/doubao-pixel-theme/blender/doubao.blend"
bpy.ops.wm.open_mainfile(filepath=BLEND)
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
scale = float(argv[0]) if len(argv) > 0 else 0.25
samples = int(argv[1]) if len(argv) > 1 else 8
frames = [int(x) for x in argv[2].split(",")] if len(argv) > 2 else [1]
outdir = argv[3] if len(argv) > 3 else "/tmp/dbp"

os.makedirs(outdir, exist_ok=True)
sc = bpy.context.scene
sc.render.resolution_percentage = int(scale * 100)
sc.eevee.taa_render_samples = samples
for f in frames:
    sc.frame_set(f)
    sc.render.filepath = os.path.join(outdir, f"f{f:04d}.png")
    t = time.time()
    bpy.ops.render.render(write_still=True)
    print("FRAME", f, round(time.time() - t, 2), "s")
