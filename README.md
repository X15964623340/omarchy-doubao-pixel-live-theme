# Doubao Pixel Live — a moving Omarchy theme rendered in Blender

A dark Omarchy theme built around a voxel portrait of Doubao's mascot, lit and
rendered in Blender 5.3 (EEVEE). Ships three 4K wallpapers and a **10-second
seamless live background loop** for Omarchy 4.6's "themes that move".

The live-loop edition of the earlier [Doubao Pixel](https://github.com/X15964623340/omarchy-doubao-pixel-theme) palette theme: same mascot idea, now a rendered scene instead of flat art.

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

The scene is a voxel grid rather than a bitmap: every pixel of the sprite
becomes an extruded cube, so the camera can drift, the light can swing, and the
figure still reads as pixel art.

- `blender/scene.py` — grid, materials, lights, camera, animation, compositor
- `blender/shots.py` — the three stills (`-- 1.0 32 ../renders`)
- `blender/loop.py` — 240 frames (`-- 2560 1440 20 ../frames`)
- `blender/render.py` — quick low-res previews while iterating

Every motion in the loop is one sine cycle over 240 frames, so frame 241 *is*
frame 1: the video loops without a seam.

```bash
cd blender
blender -b --factory-startup --python scene.py
blender -b --factory-startup --python shots.py -- 1.0 32 ../renders
blender -b --factory-startup --python loop.py -- 2560 1440 20 ../frames
ffmpeg -framerate 24 -i ../frames/frame_%04d.png -c:v libx264 -crf 18 \
  -pix_fmt yuv420p -movflags +faststart ../renders/loop.mp4
```

Render cost on a GTX 1050 Ti: ~15 s per 4K still, ~5 s per loop frame (~20 min
for the clip).

## 中文说明

一套用 Blender 渲染的 Omarchy 4.6 动态暗色主题（Doubao Pixel Live）：豆包形象的体素化像素版，配蓝色
光晕盘与两道倾斜的轨道光环；三张 4K 静帧 + 一段 10 秒无缝循环背景（帧率
24fps，240 帧同相位，首尾完全接得上）。

安装：

```bash
omarchy theme install https://github.com/X15964623340/omarchy-doubao-pixel-live-theme
omarchy theme set "Doubao Pixel Live"
```

想改画面就动 `blender/scene.py` 顶部的 `COLORS`、`W/H/S` 和灯光相机，重跑脚本
即可出新的静帧与循环。

## Fan work

Unofficial fan project. "Doubao" / 豆包 and the character's likeness belong to
ByteDance; this repository is not affiliated with or endorsed by them. It
redraws the mascot from scratch as voxels, and ships no original brand assets.
If the rights holder objects, the artwork will be taken down.

Code, palette and renders: MIT (see `LICENSE`). The character likeness is
**not** covered by that license.
