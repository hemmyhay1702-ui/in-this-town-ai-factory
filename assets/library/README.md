# Downloaded 3D asset library

Extract licensed model packs into subfolders here (for example `interiors/`, `characters/`, and `town/`). Keep each pack original licence/readme alongside its models.
Keep each pack's original licence/readme alongside its models.

Supported indexed formats: GLB, glTF, FBX, OBJ, BLEND, USD, USDZ.
Blender import preference is GLB, glTF, FBX, BLEND, then OBJ. If a pack includes the same model in several formats, keep one preferred copy where practical to reduce repository size.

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

For a pack containing the same models as FBX, OBJ, and BLEND, you do not need to keep every format. Start with FBX or GLB where available; retain the original licence file. Avoid committing huge packs until their size, licence, import compatibility, and visual quality have been checked. GitHub Actions can instead download a hosted archive when
the pack's terms and a stable source URL permit it.
