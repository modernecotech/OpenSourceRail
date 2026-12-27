import shutil

import pytest

from engineering.station_rail import ROOT, concessions


def test_live_service_to_shareholder_cash():
    result = concessions.verify()
    assert result == {"bids": 19, "cases": 50, "lines": 418}


@pytest.mark.parametrize("filename", ["service.csv", "Proposals/Sulaymaniyah.pdf"])
def test_changed_concession_output_fails_verification(tmp_path, filename):
    import json
    receipt = concessions.COMPANY / "manifest.json"
    manifest = json.loads((ROOT / receipt).read_bytes())
    name = "Iraqi-Railway-Company/" + filename
    target = tmp_path / concessions.COMPANY / filename
    target.parent.mkdir(parents=True)
    target.write_bytes(b"changed")
    source = "cities/Iraq/plan.toml"
    shutil.copyfile(ROOT / source, tmp_path / source)
    (tmp_path / receipt).write_text(json.dumps({
        "inputs": {source: manifest["inputs"][source]},
        "outputs": {name: manifest["outputs"][name]},
    }))
    with pytest.raises(ValueError, match="Stale Iraq concession"):
        concessions.verify(tmp_path)


def test_duplicate_lines_cannot_cancel_a_missing_service():
    row = {"group": "A", "line": "1"}
    with pytest.raises(ValueError, match="Duplicate"):
        concessions.indexed([row, row], "group", "line")
