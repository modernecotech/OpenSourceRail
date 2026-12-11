"""Copy a source-bound Baghdad planning and map release for external review."""

import argparse
import gzip
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory
import tomllib

from engineering.station_rail import ROOT
from engineering.station_rail.common import encoded

CITY = Path("cities/Baghdad")
NETWORK = CITY / "metropolitan-network.json"
SELECTOR = CITY / "metropolitan-default.toml"
GEOJSON = CITY / "maps/baghdad-metropolitan-network.geojson"
CONTEXT = Path("cities/catalogue/west-asia/Iraq/Baghdad/map-context.json.gz")
SOURCES = (NETWORK, SELECTOR, GEOJSON, CONTEXT)


def git(root, *args):
    return subprocess.run(["git", "-C", str(root), *args], check=True,
                          capture_output=True, timeout=15).stdout


def source_files(root, revision):
    return {path: git(root, "show", f"{revision}:{path.as_posix()}") for path in SOURCES}


def release_files(root, source_revision=None):
    # A code-only commit or unrelated workspace edit must not change the data revision.
    if source_revision is None:
        revision = git(root, "log", "-1", "--format=%H", "HEAD", "--", *map(str, SOURCES)).decode().strip()
        if not revision:
            raise ValueError("No committed Baghdad publication found")
        raw = source_files(root, revision)
    else:
        revision = source_revision
        if not re.fullmatch(r"[0-9a-f]{40}", revision) or git(root, "cat-file", "-t", revision).strip() != b"commit":
            raise ValueError("Source revision must be an exact Git commit SHA")
        raw = source_files(root, revision)
        if raw != source_files(root, "HEAD"):
            raise ValueError("Pinned Baghdad sources differ from the checked-out commit")
    source_hashes = {path.as_posix(): sha256(data).hexdigest() for path, data in raw.items()}
    record = json.loads(raw[NETWORK])
    publication_id = record.pop("publication_id")
    # The metropolitan publication uses UTF-8, sorted keys and default JSON separators.
    canonical_record = (json.dumps(record, ensure_ascii=False, sort_keys=True, allow_nan=False) + "\n").encode()
    if record["schema"] != "osr-baghdad-metropolitan/1" or sha256(canonical_record).hexdigest() != publication_id:
        raise ValueError("Baghdad planning record differs from its publication identity")

    selection = tomllib.loads(raw[SELECTOR].decode())
    network = record["network"]
    geojson = json.loads(raw[GEOJSON])
    if (selection != record["planning_selection"] or selection["purpose"] != "metropolitan-planning"
            or selection["physical_acceptance"] is not False or selection["procurement_release"] is not False
            or network["physical_accepted"] is not False or network["operating_timetable_validated"] is not False
            or geojson["type"] != "FeatureCollection" or geojson["study_status"] != "active-metropolitan-planning"
            or geojson["trial"] != selection["layout"] or geojson["publication_id"] != publication_id
            or geojson["candidate_id"] != network["candidate_id"] or network["candidate_id"] != selection["candidate_id"]
            or geojson["evaluation_id"] != network["evaluation_id"]):
        raise ValueError("Baghdad planning selection, record and GeoJSON do not match")

    context_hash = source_hashes[CONTEXT.as_posix()]
    if record["source_sha256"][CONTEXT.as_posix()] != context_hash:
        raise ValueError("Baghdad map context differs from the published source")
    context = json.loads(gzip.decompress(raw[CONTEXT]))
    if context["schema"] != "osr-city-basemap-context/1" or not context["attribution"]:
        raise ValueError("Expected attributed Baghdad basemap context")

    files = {GEOJSON.name: raw[GEOJSON]}
    layers = [{"kind": "rail_planning", "path": GEOJSON.name, "sha256": source_hashes[GEOJSON.as_posix()],
               "status": "proposed", "feature_count": len(geojson["features"]), "source_path": GEOJSON.as_posix()}]
    for name in ("roads", "water"):
        filename = f"baghdad-{name}.geojson"
        features = context["layers"][name]
        collection = {"type": "FeatureCollection", "features": features, "attribution": context["attribution"],
                      "source_context_sha256": context_hash}
        files[filename] = encoded(collection)
        layers.append({"kind": name, "path": filename, "sha256": sha256(files[filename]).hexdigest(),
                       "status": "observed", "feature_count": len(features), "source_path": CONTEXT.as_posix(),
                       "source_build": context["source"]["build"], "attribution": context["attribution"],
                       "use": "Generalised mapped context. Verify access, restrictions and conditions with local operators."})

    manifest = {"schema": "geo.release.v1", "city": "Baghdad", "crs": "OGC:CRS84", "source_revision": revision,
                "candidate_id": network["candidate_id"], "evaluation_id": network["evaluation_id"],
                "publication_id": publication_id, "source_files_sha256": source_hashes, "layers": layers}
    files["geo-release.json"] = encoded(manifest)
    return files


def export(root, output, source_revision=None):
    files = release_files(root, source_revision)
    if output.is_symlink() or (output.exists() and not output.is_dir()):
        raise ValueError("Output must be an ordinary directory")
    existing = tuple(output.iterdir()) if output.exists() else ()
    if existing:
        if {path.name for path in existing} != files.keys() or any(
            path.is_symlink() or not path.is_file() or path.stat().st_size != len(files[path.name])
            or path.read_bytes() != files[path.name] for path in existing
        ):
            raise ValueError("Choose a fresh output directory or an identical Baghdad release")
        return output / "geo-release.json"
    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(prefix=".baghdad-geo-", dir=output.parent) as temporary:
        staged = Path(temporary) / "release"
        staged.mkdir()
        for name, data in files.items():
            (staged / name).write_bytes(data)
        staged.rename(output)
    return output / "geo-release.json"


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True, help="Release directory")
    parser.add_argument("--source-revision", help="Exact data commit with sources identical to HEAD")
    args = parser.parse_args(argv)
    try:
        print(export(ROOT, args.output, args.source_revision))
    except (OSError, KeyError, ValueError, subprocess.SubprocessError) as error:
        parser.exit(2, f"Baghdad GIS release: {error}\n")


if __name__ == "__main__":
    main()
