"""Exercise the cross-project GIS release with the committed Baghdad sources."""

import gzip
from hashlib import sha256
import json

import pytest

from cities.Baghdad import geo_release


def test_pinned_baghdad_release_is_repeatable(tmp_path):
    first = geo_release.export(geo_release.ROOT, tmp_path / "first")
    manifest = json.loads(first.read_bytes())
    second = geo_release.export(geo_release.ROOT, tmp_path / "second", manifest["source_revision"])
    assert geo_release.export(geo_release.ROOT, first.parent) == first
    assert first.read_bytes() == second.read_bytes()
    assert (manifest["schema"], manifest["city"], manifest["crs"]) == ("geo.release.v1", "Baghdad", "OGC:CRS84")

    def committed(path):
        return geo_release.git(geo_release.ROOT, "show", f"{manifest['source_revision']}:{path.as_posix()}")

    planning = json.loads(committed(geo_release.NETWORK))
    context = json.loads(gzip.decompress(committed(geo_release.CONTEXT)))
    assert manifest["publication_id"] == planning["publication_id"]
    assert manifest["candidate_id"] == planning["network"]["candidate_id"]
    assert manifest["evaluation_id"] == planning["network"]["evaluation_id"]
    assert {layer["kind"]: layer["status"] for layer in manifest["layers"]} == {
        "rail_planning": "proposed", "roads": "observed", "water": "observed",
    }

    for layer in manifest["layers"]:
        raw = (first.parent / layer["path"]).read_bytes()
        bundle = json.loads(raw)
        assert (second.parent / layer["path"]).read_bytes() == raw
        assert sha256(raw).hexdigest() == layer["sha256"]
        assert len(bundle["features"]) == layer["feature_count"]
        if layer["kind"] == "rail_planning":
            assert raw == committed(geo_release.GEOJSON)
        else:
            assert bundle["features"] == context["layers"][layer["kind"]]
            assert bundle["attribution"] == layer["attribution"] == context["attribution"]


def test_source_revision_requires_a_full_commit_sha(tmp_path):
    with pytest.raises(ValueError, match="exact Git commit SHA"):
        geo_release.export(geo_release.ROOT, tmp_path, "HEAD")
    assert not list(tmp_path.iterdir())


def test_existing_baghdad_file_is_never_overwritten(tmp_path):
    existing = tmp_path / geo_release.NETWORK.name
    raw = (geo_release.ROOT / geo_release.NETWORK).read_bytes()
    existing.write_bytes(raw)
    with pytest.raises(ValueError, match="Choose a fresh output directory"):
        geo_release.export(geo_release.ROOT, tmp_path)
    assert list(tmp_path.iterdir()) == [existing]
    assert existing.read_bytes() == raw
