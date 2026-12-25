# Scavenger dog sheets

Date: 2026-08-21

## Player report

Grain Store combat said dogs (`Just now` / encounter) but painted skeleton sheets.

## Root cause

`kind: scavenger_dog` is correct in the backend. `map-visualizer/lib/assets.ts` mapped it to the grandfathered skeleton idle/attack/defend/hit URLs as a stand-in.

## Fix

Commission `asset.creature.scavenger_dog` through the asset-creation skill: 8-dir idle + attack/defend/hit, stitch `--target-height 140 --luma-floor 40`, path `enemies/dogs/scavenger/`, `kind` stays `scavenger_dog`. Combat start log no longer dumps `encounter.dogs`.

IR still asks for three silhouette-distinct variants. This slice ships one mutt for all three dogs.
