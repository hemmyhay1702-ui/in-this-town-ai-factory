# Downloaded 3D asset library

Place extracted, licensed model files in this directory, grouped by pack and type.
Keep each pack's original licence/readme alongside its models.

Supported indexed formats: GLB, glTF, FBX, OBJ, BLEND, USD, USDZ.
The first Blender import integration will prioritise GLB/glTF and FBX.

Optional metadata file: `asset_manifest.json`

```json
{
  "assets": [
    {
      "id": "school_classroom_interior",
      "path": "interiors/classroom.glb",
      "category": "environment",
      "tags": ["school", "classroom", "interior"],
      "license": "CC0",
      "attribution": ""
    }
  ]
}
```

Paths are relative to this directory. Do not include absolute paths or parent-directory
segments. The asset indexer rejects paths that resolve outside the library root.

Avoid committing huge packs until their size, licence, import compatibility, and visual
quality have been checked. GitHub Actions can instead download a hosted archive when
the pack's terms and a stable source URL permit it.
