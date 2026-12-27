# Visual benchmark

This repeatable Blender render checks whether the scene plan drives visible content.

## Coverage

- Three short scenes: classroom discovery, town-square reveal, warm living-room resolution.
- Multiple cast sizes and distinct per-character actions.
- Props: books, school bag, envelope, smartphone, parcel, bouquet and cake.
- Background details: posters, windows, lockers, street lamp, plants, notice board and bunting.
- Establishing, group and medium framing; daylight, dramatic and warm lighting.
- Captions remain present and phone-safe.

## Run

```bash
python -m benchmarks.build_visual_benchmark
blender --background --factory-startup --python production/blender_factory.py -- benchmarks/visual_benchmark_plan.json artifacts/visual-benchmark
```

## Review rubric

Score each category from 0 to 5 using the MP4 and saved .blend file.

| Category | 0–1 | 3 | 5 |
|---|---|---|---|
| Story-to-screen accuracy | Wrong or unrelated action | Main beat recognisable | Important actions and props match the beat |
| Character acting | Static or mismatched | Some readable gestures | Distinct actions and expressions per character |
| Environment | Empty or generic | Location identifiable | Layered, location-specific set dressing |
| Camera | Unmotivated or badly framed | Understandable framing | Intentional shot variety and motivated movement |
| Lighting and colour | Flat or muddy | Readable | Consistent polished look and scene-appropriate mood |
| Captions | Missing or clipped | Readable | Clear, phone-safe and balanced with composition |

This is a review gate, not proof of production quality. Aim for at least 4/5 in every category before calling the visuals production-ready.

## Current asset limitation

The catalogue maps AI-selected IDs to procedural Blender-built props and background details. It is a working bridge, not yet a downloaded library of production-grade .blend, .glb or .fbx assets. Add licensed, rig-compatible assets after the catalogue-to-Blender integration is verified.
