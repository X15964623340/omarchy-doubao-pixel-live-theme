# Doubao Pixel Live — a moving Omarchy theme rendered in Blender

A dark Omarchy theme built around a **3D voxel bust** of Doubao's mascot, lit and
rendered in Blender 5.3 (EEVEE). Ships three 4K wallpapers and a **10-second
seamless live background loop** for Omarchy 4.6's "themes that move".

The live-loop edition of the earlier [Doubao Pixel](https://github.com/X15964623340/omarchy-doubao-pixel-theme) palette theme: same mascot idea, now a sculpture of cubes seen from a three-quarter camera instead of flat art.

![the loop](preview.gif)

*The background loop, 10 seconds on repeat — framed the way the desktop shows it below.*

![preview](preview.png)

## Install

```bash
omarchy theme install https://github.com/X15964623340/omarchy-doubao-pixel-live-theme
omarchy theme set "Doubao Pixel Live"
```

The live background plays when animations are on; on battery Omarchy falls back
to the still. `omarchy theme bg intro <enable|disable>` controls the switch-in
clip.

## What's inside

```
colors.toml                     one palette, every app follows it
preview.png                     desktop mock at 2560×1440
backgrounds/
  1-doubao-pixel.webp           3840×2160 — portrait, pairs with the loop
  2-doubao-close.webp           3840×2160 — medium
  3-doubao-wide.webp            3840×2160 — wide
  loops/1-doubao-pixel.mp4      2560×1440, 24 fps, 10 s, seamless
  intros/1-doubao-pixel.mp4     same clip, plays while switching theme
blender/                        the scene that made it, regenerable
```

No Lua, terminal config, or `vscode.json` is shipped — Omarchy generates all of
those from `colors.toml`.

## Palette

Deep navy base with Doubao blue as the accent. Contrast measured against
`background`:

| role | hex | contrast |
| --- | --- | --- |
| `background` | `#0b1220` | — |
| `foreground` | `#dfe7f6` | 15.0:1 |
| `accent` / `blue` | `#6aa6ff` | 7.6:1 |
| `red` | `#f07178` | 6.5:1 |
| `brown` | `#a97f5f` | 5.3:1 |
| `muted` | `#5f6f8f` | 3.7:1 |

Body text clears 7:1 and every accent clears 3:1.

## How it was made

The bust is a real voxel model, not a sprite with depth:

- A 3D lattice holds the head as a rounded box (superellipsoid, exponent 3.6)
  with a tapered jaw, plus a shell of hair cubes around it, a neck, and a
  square-shouldered torso.
- The face is flattened into a plate on one plane, and every feature — brows,
  eye whites, pupils, catchlights, nose, blush, mouth — is painted cell by cell
  onto the front cube of each column, so nothing blurs between voxels.
- Cubes are built individually with a 7 % seam and a small bevel, so each one
  catches its own highlight and shadow. That is what makes the face read as
  stacked blocks from the 3/4 camera.
- Two layers of cubes are kept (5.7k of 13k cells); deeper cells are invisible
  and never reach the renderer.
- Light is a warm key, a blue rim, a front fill and a soft sun for long shadows;
  the blue halo behind the head is baked into the backdrop shader, so it blends
  with the gradient instead of reading as a disc.

- `blender/scene.py` — lattice, materials, lights, camera, animation, compositor
- `blender/shots.py` — the three stills (`-- 1.0 32 ../renders`)
- `blender/loop.py` — 240 frames (`-- 2560 1440 24 ../frames`)
- `blender/render.py` — quick low-res previews while iterating

Every motion in the loop is one sine cycle over 240 frames, so frame 241 *is*
frame 1: the video loops without a seam.

```bash
cd blender
blender -b --factory-startup --python scene.py
blender -b --factory-startup --python shots.py -- 1.0 32 ../renders
blender -b --factory-startup --python loop.py -- 2560 1440 24 ../frames
ffmpeg -framerate 24 -i ../frames/frame_%04d.png -c:v libx264 -crf 18 \
  -pix_fmt yuv420p -movflags +faststart ../renders/loop.mp4
```

Render cost on a GTX 1050 Ti: ~16 s per 4K still, ~3.5 s per 1440p loop frame
(~14 min for the clip).

## 中文说明

一套用 Blender 渲染的 Omarchy 4.6 动态暗色主题（Doubao Pixel Live）：豆包形象的
**3D 体素胸像**，头是一个圆角方块、头发是包在外面的一层体素壳、脸压成一块平面后
逐格画上五官，再配蓝色光晕与两道倾斜轨道光环；三张 4K 静帧 + 一段 10 秒无缝循环
背景（24fps，240 帧同相位，首尾完全接得上）。

每个立方体单独建模、留 7% 缝隙并倒角，所以它自己会吃到高光与阴影；3/4 机位望过去
能看到立方体的侧面，不是贴了一张像素图。

安装：

```bash
omarchy theme install https://github.com/X15964623340/omarchy-doubao-pixel-live-theme
omarchy theme set "Doubao Pixel Live"
```

想改画面就动 `blender/scene.py` 顶部的 `COLORS`、`V`（体素边长）和灯光相机，重跑
脚本即可出新的静帧与循环。

## Fan work

Unofficial fan project. "Doubao" / 豆包 and the character's likeness belong to
ByteDance; this repository is not affiliated with or endorsed by them. It
redraws the mascot from scratch as voxels, and ships no original brand assets.
If the rights holder objects, the artwork will be taken down.

Code, palette and renders: MIT (see `LICENSE`). The character likeness is
**not** covered by that license.
