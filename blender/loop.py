import bpy, sys, os, time

BLEND = "/home/zhong/doubao-pixel-theme/blender/doubao.blend"
bpy.ops.wm.open_mainfile(filepath=BLEND)
argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
wid = int(argv[0]) if len(argv) > 0 else 2560
hgt = int(argv[1]) if len(argv) > 1 else 1440
samples = int(argv[2]) if len(argv) > 2 else 20
outdir = argv[3] if len(argv) > 3 else "/home/zhong/doubao-pixel-theme/frames"

os.makedirs(outdir, exist_ok=True)
sc = bpy.context.scene
sc.render.resolution_x = wid
sc.render.resolution_y = hgt
sc.render.resolution_percentage = 100
sc.eevee.taa_render_samples = samples
sc.render.filepath = os.path.join(outdir, "frame_")
sc.render.image_settings.file_format = "PNG"
sc.render.image_settings.color_mode = "RGB"
t0 = time.time()
bpy.ops.render.render(animation=True)
print("LOOP DONE", round(time.time() - t0, 1), "s")
