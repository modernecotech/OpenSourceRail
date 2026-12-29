import csv
import json
import re
import shutil
import subprocess
import tomllib

import pytest

from engineering.station_rail import ROOT, concessions


def test_live_service_to_shareholder_cash():
    result = concessions.verify()
    assert result == {"bids": 19, "cases": 69, "lines": 330, "financing": 458}


def test_consolidated_brief_and_city_chapters():
    """Check the actual pages a reader would extract, without using the generator."""
    company = ROOT / concessions.COMPANY

    def pages(filename):
        text = subprocess.check_output(
            ["pdftotext", "-layout", str(company / filename), "-"], encoding="utf-8"
        )
        return [
            "\n".join(" ".join(line.split()) for line in page.splitlines()).strip()
            for page in text.removesuffix("\f").split("\f")
        ]

    brief = pages("Investor-brief.pdf")
    book = pages("Investment-plan.pdf")
    assert book[: len(brief)] == brief
    directory = book[len(brief)]
    assert directory.startswith("STUDY DIRECTORY")
    guide = (company / "README.md").read_text()
    assert "python3 -m cities.Iraq.publish --extract" in guide
    ranges = re.findall(
        r"\[(\d+)(?:–(\d+))?\]\(Investment-plan\.pdf#page=(\d+)\)", guide
    )
    page = 33
    for first, last, anchor in ranges:
        assert int(first) == int(anchor) == page
        assert int(last or first) >= page
        page = int(last or first) + 1
    assert page == len(book) + 1

    with (ROOT / concessions.DATA / "independent.csv").open() as source:
        networks = [row["network"] for row in csv.DictReader(source)]
    for start, network in zip(range(33, 317 + 1, 15), networks, strict=True):
        title = "Central Euphrates" if network == "Mid-Euphrates" else network
        end = start + 14
        assert any(
            row.startswith(title + " ") and row.endswith(f" {start} to {end}")
            for row in directory.splitlines()
        ), title
        link = f"[{start}–{end}](Investment-plan.pdf#page={start})"
        assert any(
            f"[{title}" in row and link in row for row in guide.splitlines()
        ), title
        chapter = book[start - 1 : end]
        assert len(chapter) == 15
        for page, text in enumerate(chapter, start):
            assert text.startswith(f"FULL NETWORK STUDY / {title.upper()} "), page


@pytest.mark.parametrize(
    "name",
    [
        "data/service.csv",
        "data/financing.csv",
        "data/equipment.csv",
        "data/loan-cash.csv",
        "data/Iraq_Feeder_Planner.html",
        "Iraqi-Railway-Company/Investment-plan.pdf",
        "Iraqi-Railway-Company/Investor-brief.pdf",
        "Iraqi-Railway-Company/README.md",
        "Baghdad-stages/reference/quarterly.csv",
        "Baghdad-stages/finance-tests.csv",
        "First-lines/summary.json",
    ],
)
def test_changed_concession_output_fails_verification(tmp_path, name):
    receipt = concessions.DATA / "manifest.json"
    manifest = json.loads((ROOT / receipt).read_bytes())
    target = tmp_path / concessions.IRAQ / name
    target.parent.mkdir(parents=True)
    target.write_bytes(b"changed")
    source = "cities/Iraq/plan.toml"
    shutil.copyfile(ROOT / source, tmp_path / source)
    (tmp_path / receipt).parent.mkdir(parents=True, exist_ok=True)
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


@pytest.mark.parametrize(
    "name",
    [
        "data/basis.json",
        "Baghdad-stages/basis.json",
        "Baghdad-stages/reference/plan.json",
        "Baghdad-stages/reserve-quarterly.csv",
        "Baghdad-stages/reserve-renewals.csv",
    ],
)
def test_omitted_evidence_cannot_hide_behind_a_valid_digest(name):
    manifest = json.loads((ROOT / concessions.DATA / "manifest.json").read_bytes())
    with pytest.raises(ValueError, match="Missing concession evidence " + name):
        concessions._check_outputs(ROOT, manifest["outputs"].keys() - {name})


@pytest.mark.parametrize(
    "name",
    [
        "Iraqi-Railway-Company/Proposals/Sulaymaniyah.pdf",
        "Feeders/Iraq_Feeder_Model.zip",
        "Reserves/Reserve-review.pdf",
        "First-lines/Field-book.pdf",
        "Baghdad-stages/Reference.md",
    ],
)
def test_unlisted_retired_files_fail_verification(tmp_path, name):
    manifest = json.loads((ROOT / concessions.DATA / "manifest.json").read_bytes())
    company = tmp_path / concessions.COMPANY
    company.mkdir(parents=True)
    (company / "Baghdad-capital.xlsx").touch()
    target = tmp_path / concessions.IRAQ / name
    target.parent.mkdir(parents=True, exist_ok=True)
    target.touch()
    with pytest.raises(ValueError, match="Retired Iraq publication"):
        concessions._check_outputs(tmp_path, manifest["outputs"])


def test_study_tables_reconcile_after_the_move():
    """The two research ledgers must remain distinct from the selected order."""
    manifest = json.loads((ROOT / concessions.DATA / "manifest.json").read_bytes())
    for folder in (concessions.DATA, concessions.STAGES):
        basis = json.loads((ROOT / folder / "basis.json").read_bytes())
        for table, count in basis["tables"].items():
            if folder == concessions.DATA and table.endswith("-cash"):
                continue  # The feeder cash ledgers belong to the on-demand GIS kit.
            if folder == concessions.STAGES and table in ("quarterly", "renewals"):
                table = "reserve-" + table
            path = folder / (table + ".csv")
            assert path.relative_to(concessions.IRAQ).as_posix() in manifest["outputs"]
            with (ROOT / path).open(newline="") as stream:
                assert sum(1 for _ in csv.DictReader(stream)) == count, path


def test_duplicate_lines_cannot_cancel_a_missing_service():
    row = {"group": "A", "line": "1"}
    with pytest.raises(ValueError, match="Duplicate"):
        concessions.indexed([row, row], "group", "line")


def test_wrong_interest_in_a_balanced_package(tmp_path):
    """Recompute the loan. A file-integrity check alone would miss a model error."""
    terms = ROOT / concessions.IRAQ
    for filename in ("loan-cash.csv", "financing.csv"):
        with (ROOT / concessions.DATA / filename).open() as source:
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


@pytest.fixture
def commercial_stage(tmp_path):
    stage = ROOT / concessions.STAGES
    for name in (
        "plan.json",
        "tests.csv",
        "subscriptions.csv",
        "facilities.csv",
        "annual.csv",
        "quarterly.csv",
        "revisions.csv",
    ):
        shutil.copyfile(stage / name, tmp_path / name)
    return tmp_path


def check_stage(folder):
    concessions.stage_checks(
        folder,
        *(
            tomllib.loads((ROOT / concessions.IRAQ / name).read_text())
            for name in ("plan.toml", "mandate.toml")
        ),
    )


def test_extension_cannot_replace_the_first_order(commercial_stage):
    path = commercial_stage / "plan.json"
    plan = json.loads(path.read_bytes())
    plan["first"] = plan["with_extension"]
    path.write_text(json.dumps(plan))
    with pytest.raises(ValueError, match="financing scope"):
        check_stage(commercial_stage)


def test_shifting_interest_between_baghdad_lenders_invalidates_staged_accounts(
    commercial_stage,
):
    stage = ROOT / concessions.STAGES
    with (stage / "quarterly.csv").open() as source, (
        commercial_stage / "quarterly.csv"
    ).open("w") as target:
        reader = csv.DictReader(source)
        writer = csv.DictWriter(target, fieldnames=reader.fieldnames)
        writer.writeheader()
        for row in reader:
            if row["case"] == "two closes" and row["q"] == "26":
                row["buyer_interest"] = float(row["buyer_interest"]) + 1
                row["bank_interest"] = float(row["bank_interest"]) - 1
            writer.writerow(row)
    with pytest.raises(ValueError, match="interest"):
        check_stage(commercial_stage)
