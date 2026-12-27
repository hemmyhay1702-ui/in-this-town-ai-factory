import json

from production.asset_library import match_asset, resolve_asset_path, scan_asset_library


def test_asset_library_scans_supported_models_and_reads_manifest(tmp_path):
    (tmp_path / "characters").mkdir()
    (tmp_path / "characters" / "blocky_student.glb").write_bytes(b"glb")
    (tmp_path / "interiors").mkdir()
    (tmp_path / "interiors" / "classroom.fbx").write_bytes(b"fbx")
    (tmp_path / "notes.txt").write_text("ignore")
    (tmp_path / "asset_manifest.json").write_text(json.dumps({
        "assets": [{
            "id": "school_classroom",
            "path": "interiors/classroom.fbx",
            "category": "environment",
            "tags": ["school", "classroom", "interior"],
            "license": "CC0",
        }]
    }))

    records = scan_asset_library(tmp_path)

    assert len(records) == 2
    classroom = next(item for item in records if item["format"] == "fbx")
    assert classroom["id"] == "school_classroom"
    assert classroom["category"] == "environment"
    assert "interior" in classroom["tags"]
    assert resolve_asset_path(classroom, tmp_path).name == "classroom.fbx"


def test_asset_match_prefers_explicit_id_then_semantic_tags(tmp_path):
    records = [
        {"id": "school_classroom", "path": "classroom.glb", "category": "environment",
         "tags": ["school", "classroom", "desks"]},
        {"id": "living_room", "path": "living_room.glb", "category": "environment",
         "tags": ["sofa", "home", "interior"]},
    ]
    chosen = match_asset({"category": "environment", "description": "school classroom",
                          "purpose": "students gather"}, records)
    assert chosen["id"] == "school_classroom"

    explicit = match_asset({"preferred_asset_id": "living_room", "description": "school"},
                           records)
    assert explicit["id"] == "living_room"


def test_asset_match_returns_none_instead_of_random_fallback():
    records = [{"id": "classroom", "path": "classroom.glb", "category": "environment",
                "tags": ["school"]}]
    assert match_asset({"category": "prop", "description": "a red sports car",
                        "purpose": "driving scene"}, records) is None


def test_asset_manifest_cannot_escape_library_root(tmp_path):
    outside = tmp_path.parent / "outside.glb"
    outside.write_bytes(b"not inside library")
    assert resolve_asset_path({"path": "../outside.glb"}, tmp_path) is None



def test_match_asset_prefers_runtime_friendly_model_formats():
    records = [
        {"id": "sofa", "path": "interiors/sofa.obj", "format": "obj", "tags": ["sofa"], "category": "prop"},
        {"id": "sofa", "path": "interiors/sofa.fbx", "format": "fbx", "tags": ["sofa"], "category": "prop"},
        {"id": "sofa", "path": "interiors/sofa.glb", "format": "glb", "tags": ["sofa"], "category": "prop"},
    ]
    match = match_asset({"description": "living room sofa", "category": "prop"}, records)
    assert match["path"] == "interiors/sofa.glb"
