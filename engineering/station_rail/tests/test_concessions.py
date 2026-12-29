import csv
import shutil
import tomllib

import pytest

from engineering.station_rail import ROOT, concessions


def test_live_service_to_shareholder_cash():
    result = concessions.verify()
    assert result == {"bids": 19, "cases": 69, "lines": 330, "financing": 458}


@pytest.mark.parametrize(
    "filename",
    [
        "service.csv",
        "Proposals/Sulaymaniyah.pdf",
        "Investor-brief.pdf",
        "financing.csv",
        "equipment.csv",
        "loan-cash.csv",
    ],
)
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
    (tmp_path / receipt).write_text(
        json.dumps(
            {
                "inputs": {source: manifest["inputs"][source]},
                "outputs": {name: manifest["outputs"][name]},
            }
        )
    )
    with pytest.raises(ValueError, match="Stale Iraq concession"):
        concessions.verify(tmp_path)


def test_duplicate_lines_cannot_cancel_a_missing_service():
    row = {"group": "A", "line": "1"}
    with pytest.raises(ValueError, match="Duplicate"):
        concessions.indexed([row, row], "group", "line")


def test_wrong_interest_in_a_balanced_package(tmp_path):
    """Recompute the loan. A file-integrity check alone would miss a model error."""
    terms = ROOT / concessions.IRAQ
    for filename in ("loan-cash.csv", "financing.csv"):
        with (ROOT / concessions.COMPANY / filename).open() as source:
            rows = csv.DictReader(source)
            with (tmp_path / filename).open("w") as output:
                writer = csv.DictWriter(output, fieldnames=rows.fieldnames)
                writer.writeheader()
                for row in rows:
                    if (row["network"], row["case"]) not in {
                        ("Together", "sponsor 500 average ticket"),
                        ("Together", "sponsor 200 average ticket"),
                        ("First", "sponsor 200 average ticket"),
                    }:
                        continue
                    if row.get("year") == "5" and row["network"] == "Together":
                        row["export_interest"] = str(float(row["export_interest"]) + 1)
                        row["bank_interest"] = str(float(row["bank_interest"]) - 1)
                    writer.writerow(row)
    with pytest.raises(ValueError, match="interest"):
        concessions.funding_checks(
            tmp_path,
            *(
                tomllib.loads((terms / name).read_text())
                for name in ("plan.toml", "opening.toml", "mandate.toml")
            ),
            tomllib.loads((terms / "raises.toml").read_text())["mandate"],
        )


def test_shifting_interest_between_baghdad_lenders_invalidates_staged_accounts(
    tmp_path,
):
    root = ROOT / concessions.IRAQ
    stage = root / "Baghdad-stages"
    for name in ("tests", "subscriptions", "facilities", "annual"):
        shutil.copyfile(stage / (name + ".csv"), tmp_path / (name + ".csv"))
    with (stage / "quarterly.csv").open() as source, (tmp_path / "quarterly.csv").open(
        "w"
    ) as target:
        reader = csv.DictReader(source)
        writer = csv.DictWriter(target, fieldnames=reader.fieldnames)
        writer.writeheader()
        for row in reader:
            if row["case"] == "two closes" and row["q"] == "26":
                row["buyer_interest"] = float(row["buyer_interest"]) + 1
                row["bank_interest"] = float(row["bank_interest"]) - 1
            writer.writerow(row)
    with pytest.raises(ValueError, match="interest"):
        concessions.stage_checks(
            tmp_path,
            *(
                tomllib.loads((root / name).read_text())
                for name in ("plan.toml", "mandate.toml")
            ),
        )
