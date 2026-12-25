# Feet on the diamond midline look like the far vertex

The player-eye report was: every asset’s base sits on the far / top vertex of its resting diamond, with the empty near half in front of the feet. Desired: the bottom of the art on the **horizontal midline** (left–right vertices of the occupied tile, or the four-tile junction for 2×2).

## What is actually on screen

`gridToWorld` is already the occupied-tile / footprint center on y=0. Occupied meshes use that same XZ. Sheets are authored with a 15px foot gap; `FOOT_CENTER_V = 15/256` puts that row at local y=0 on a vertical yaw-only plane.

Debug overlay on the live map (orange left–right bar through the occupied diamond, magenta disc at `gridToWorld`, yellow footprint fill):

- Magenta sits on the orange midline at the geometric center of the occupied diamond.
- Visible feet / trunk / rock contact sit on that same line.
- 1×1 diamond half-height is ~16px at default zoom; 2×2 is ~32px. Foot pixels are not at the far vertex (that would be a full half-diamond above the orange line).

Switching `THREE.Sprite` → vertical mesh did not move the feet. A Sprite whose `center` is the foot line and a yaw-only mesh with the same pivot both project the standing point to the diamond midline. Pitch only changes how the *body* leans.

## Why it reads as the far vertex

In this orthographic isometric camera, world-Y up and ground-away-from-camera are **collinear on screen**. A vertical billboard at the tile center therefore paints its body over the far half of the diamond. The near half stays empty in front of the feet. That empty near half is the correct midline placement, not a far-vertex bug.

A later pass added a camera-ward XZ stand nudge and a second sprite render pass because this reading did not match the player’s annotated screenshots. See `learnings/2026-08-22-feet-camera-ward-nudge.md`.

## Check

Headless Chromium, dismiss Credits. Overlay the occupied diamond’s left–right vertices in the same PNG as the sprite — do not trust a full-page `tile_to_screen` overlay or an image caption that repeats the bug report.
