"""Current city dossiers restore useful front doors without mixing evidence."""

from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import re
from urllib.parse import unquote, urlsplit

import pytest

from engineering.city_reports import publication as reports
from engineering.station_rail.common import encoded, identity
from engineering.station_rail import FLAGS

ROOT = Path(__file__).resolve().parents[1]


def test_published_city_pages_have_the_actual_map_and_city_calculations():
    index = json.loads((ROOT / reports.OUTPUT / "index.json").read_bytes())
    assert index["city_count"] == len(index["cities"]) == 266
    for row in index["cities"]:
        folder = ROOT / row["path"]
        front = (folder / "README.md").read_text()
        if row["city"]["slug"] == "baghdad":
            assert (
                "[current Baghdad network](../../../../Baghdad/METROPOLITAN-NETWORK.md)"
                in front
            )
            assert "[Baghdad proposal](../../../../Baghdad/PROPOSAL.md)" in front
            assert (
                "[earlier estimates](../../../../Baghdad/COST-AND-DELIVERY.md)" in front
            )
            assert "[Planning workspace]" in front
            assert "[Research city packet](engineering/current/README.md)" in front
            assert "$18.0bn" not in front and "$69.6bn" not in front
        else:
            for section in (
                "## City and network",
                "### Lines, service and fleet",
                "## Energy and propulsion",
                "## Civil works, depot and manufacture",
                "## Workforce and construction programme",
                "## Capital, operating costs and whole-life economics",
                "## Site, engineering and delivery evidence",
            ):
                assert section in front, (row["city"]["slug"], section)
            if folder.parent.name == "Iraq":
                assert (
                    f"![{folder.name} concession map](engineering/metropolitan/network.svg)"
                    in front
                )
                assert front.count("![") == 1
                assert "## Earlier research outline" in front
                assert "engineering/outline/network.svg" in front
                assert "7405e8f6abc9c2bcfac2aea1a86e58379ac9e79e" in front
            else:
                assert (
                    "![{} current calculated railway network".format(
                        row["city"]["name"]
                    )
                    in front
                )
            assert row["outline_evaluation_id"] in front
        svg = (folder / "engineering/outline/network.svg").read_text()
        assert row["packet_id"] in svg
        dossier = json.loads(
            (folder / "engineering/outline/manifest.json").read_bytes()
        )
        assert dossier["map_request"]["packet_id"] == row["packet_id"]
        assert dossier["map_request_id"] == identity(dossier["map_request"])
        packet = json.loads((folder / "engineering/outline/summary.json").read_bytes())
        assert packet["source_ids"]["atlas_packet_id"] == row["packet_id"]
        assert (
            packet["costs"]["reconciliation"]["all_fourteen_scopes_reconciled"] is True
        )
        assert packet["physical_accepted"] is False
        manifest = json.loads(
            (folder / "engineering/current/manifest.json").read_bytes()
        )
        assert manifest["schema"] == reports.CITY_SCHEMA
        assert manifest["city_frontdoor_sha256"] == sha256(front.encode()).hexdigest()
        assert (
            json.loads((folder / "engineering/current/summary.json").read_bytes())[
                "totals"
            ]
            is None
        )


def test_all_catalogue_and_city_markdown_links_resolve():
    paths = [
        ROOT / "cities/catalogue/README.md",
        ROOT / "cities/Baghdad/README.md",
        ROOT / "cities/Baghdad/PROPOSAL.md",
    ]
    paths.extend(
        ROOT / row["path"] / "README.md"
        for row in json.loads((ROOT / reports.OUTPUT / "index.json").read_bytes())[
            "cities"
        ]
    )
    checked = 0
    for p in paths:
        for target in re.findall(r"\]\(([^)]+)\)", p.read_text()):
            parts = urlsplit(target)
            if parts.scheme or parts.netloc or not parts.path:
                continue
            assert (p.parent / unquote(parts.path)).exists(), (
                p.relative_to(ROOT),
                target,
            )
            checked += 1
    assert checked > 500


def test_presentation_receipt_rejects_changed_outputs_and_changed_sources(tmp_path):
    source = tmp_path / "engineering/city_reports"
    source.mkdir(parents=True)
    (source / "render.py").write_text("renderer")
    target = tmp_path / "cities/city/README.md"
    target.parent.mkdir(parents=True)
    target.write_text("# City\n")
    manifest = dict(
        schema=reports.SCHEMA + "/publication",
        source_sha256=reports._sources(tmp_path),
        files_sha256={"cities/city/README.md": sha256(target.read_bytes()).hexdigest()},
        **FLAGS,
    )
    manifest["manifest_id"] = identity(manifest)
    p = tmp_path / reports.OUTPUT / "manifest.json"
    p.parent.mkdir(parents=True)
    p.write_bytes(encoded(manifest))
    assert reports._manifest(tmp_path) == manifest
    target.write_text("# Changed budget\n")
    with pytest.raises(ValueError, match="output differs"):
        reports._manifest(tmp_path)
    target.write_text("# City\n")
    (source / "render.py").write_text("different source")
    with pytest.raises(ValueError, match="source/identity"):
        reports._manifest(tmp_path)


def test_catalogue_generator_uses_city_dossiers_and_relative_targets():
    path = ROOT / "tools/automation/generate-city-geography-index.py"
    spec = importlib.util.spec_from_file_location("city_index_generator", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.ROOT = ROOT
    module.SOURCE = ROOT / "docs/design-engine/current/cities.json"
    text = module.generate()
    baghdad = next(
        row
        for row in text.splitlines()
        if row.startswith("| IQ | [Baghdad city planning]")
    )
    published = json.loads(
        (ROOT / "cities/Baghdad/metropolitan-network.json").read_bytes()
    )
    quantities = published["civil"]["quantities"]
    cost = published["cost"]["cost_cases"]["base"]["installed_planning_usd_m"]
    assert [cell.strip() for cell in baghdad.split("|")][2:8] == [
        "[Baghdad city planning](../Baghdad/README.md)",
        f"{quantities['service_route_km']:.2f}",
        str(len(published["network"]["lines"])),
        str(quantities["station_line_platform_packages"]),
        f"{published['cost']['service']['fleet_trainsets']:,}",
        f"${cost / 1000:.2f}bn",
    ]
    assert "[Current connected network](../Baghdad/METROPOLITAN-NETWORK.md)" in baghdad
    assert "[Layout comparisons](../Baghdad/THREE-RING-STUDY.md)" in baghdad
    assert (
        "[Research outline](west-asia/Iraq/Baghdad/engineering/current/README.md)"
        in baghdad
    )
    assert "includes the first programme" not in text
    assert "](cities/catalogue/" not in text
    assert "Base installed US$" in text


def test_existing_outline_inputs_remain_bound_to_their_source_receipts():
    sources = json.loads(
        (ROOT / "docs/design-engine/outline-completion/manifest.json").read_bytes()
    )["source_sha256"]
    for name in (
        "docs/design-engine/current/cities.json",
        "docs/design-engine/current/planning/index.json",
        "docs/design-engine/current/planning/manifest.json",
    ):
        assert sha256((ROOT / name).read_bytes()).hexdigest() == sources[name]
    held = json.loads((ROOT / "docs/design-engine/current/cities.json").read_bytes())
    for name in (
        "engineering/station_rail/cities.py",
        "engineering/development_baseline/cities.py",
    ):
        assert (
            sha256((ROOT / name).read_bytes()).hexdigest()
            == held["source_sha256"][name]
        )


def test_iraqi_concessions_follow_the_investor_schedules():
    import csv
    from engineering.city_reports import iraq

    country = ROOT / iraq.COUNTRY
    national = (country / "NATIONAL-BRIEF.md").read_text()
    assert "Arithmetic sum" not in national
    assert not any(
        term in national
        for term in (
            "optimistic price",
            "central estimate",
            "Base saving",
            "Reduction",
            "$813.5m",
        )
    )
    first = json.loads((ROOT / iraq.STAGES).read_bytes())["first"]
    (f,) = first["facilities"]
    for phrase in (
        "The founding investment in Baghdad",
        "Iraqi Railway Company",
        "Central Euphrates",
        "M09",
        "T03",
        "M15",
        "M16",
        "U01",
        "T04",
        "Basmaya on T02",
        "Abu Ghraib on T03",
        "Nahrawan on T01",
        "airport forecourt",
        "262.0 km",
        "455.9 km",
        "291 stations",
        "five interchanges",
        "30-page investor brief",
        "Investment-plan.pdf#page=31",
        "Baghdad-capital.xlsx",
        "750,958",
        "171 stations",
        "224 six-car",
        "2,500,000",
        "300 active trains",
        "60 spares",
        "villages",
        "365 days",
        "350 equivalent days",
        "400 kWh",
        "80% borrowing",
        "Debt cover",
        "Equity IRR",
        f"${f['total']:,.1f}m",
        f"${f['equity']:,.1f}m",
        f"${f['first_year_cash']:,.1f}m",
        f"${f['fresh_at_close']:,.1f}m",
        f"${f['later_calls']:,.1f}m",
        f"{first['terms']['irr']:.2%}",
    ):
        assert phrase in national, phrase
    for legacy in (
        "$200m",
        "Proposals/",
        "Procurement-and-finance.pdf",
        "Delivery-and-costs.pdf",
        "Field-book.pdf",
        "44,339 paid journeys",
        "109,787 paid trips",
    ):
        assert legacy not in national
    assert national.index("The founding investment in Baghdad") < national.index(
        "Independent city and regional options"
    )
    with (ROOT / iraq.DATA / "staffing.csv").open() as f:
        costs = {
            (r["network"], r["scenario"]): float(r["annual_opex"])
            for r in csv.DictReader(f)
        }
    with (ROOT / iraq.DATA / "independent.csv").open() as f:
        bids = list(csv.DictReader(f))
    assert len(bids) == 19
    for i, bid in enumerate(bids):
        name = bid["network"]
        link = f"Investment-plan.pdf#page={iraq.FIRST_CITY+i*iraq.CITY_PAGES}"
        assert f"{float(bid['irr']):.2%}" in national
        saving = 1 - costs[name, "independent"] / costs[name, "matched more staff"]
        assert link in national and f"{saving:.1%}" in national
        if name != iraq.REGION:
            page = (country / name / "README.md").read_text()
            assert "network.svg" in page and "settlements.csv" in page
            assert "Low | Base | High" not in page and "Low/base/high" not in page
            assert f"${float(bid['installed_usd_m']):,.1f}m before finance" in page
            assert "Paid trips per day" in page and "per route km" in page
            assert "The following outline" not in page
            assert all(
                s in page for s in ("400 kWh", "solar", "10% fewer", "financing.csv")
            )
            assert "ground" in page and "guideway.csv" in page
            assert link in page and f"{saving:.1%}" in page
            assert f"{float(bid['irr']):.2%}" in page
            assert ("**On hold.**" in page) == bool(
                float(bid["annual_service_fee_usd_m"])
            )
    for target in re.findall(r"\]\(([^)]+)\)", national):
        parts = urlsplit(target)
        if not parts.scheme and parts.path:
            assert (country / unquote(parts.path)).is_file(), target


@pytest.mark.parametrize("changed", ["staffing", "service", "capital"])
def test_iraq_publication_rejects_changed_inputs(tmp_path, changed):
    from engineering.city_reports import iraq

    country = tmp_path / iraq.COUNTRY
    country.mkdir(parents=True)
    brief = country / "NATIONAL-BRIEF.md"
    brief.write_text("test")
    for relative in iraq.SCHEDULES:
        (tmp_path / relative).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / relative).write_text("test")
    (tmp_path / "engineering/city_reports").mkdir(parents=True)
    manifest = dict(
        schema=reports.SCHEMA + "/publication",
        source_sha256={},
        iraq_schedules=iraq.sources(tmp_path),
        files_sha256={str(brief.relative_to(tmp_path)): reports.digest(brief)},
        **FLAGS,
    )
    manifest["manifest_id"] = identity(manifest)
    path = tmp_path / reports.OUTPUT / "manifest.json"
    path.parent.mkdir(parents=True)
    path.write_bytes(encoded(manifest))
    assert reports._manifest(tmp_path) == manifest
    source = (
        tmp_path / iraq.DATA / (changed + ".csv")
        if changed in {"staffing", "service"}
        else tmp_path / iraq.STAGES
    )
    source.write_text("changed")
    with pytest.raises(ValueError, match="concession schedules changed"):
        reports._manifest(tmp_path)


def test_baghdad_municipal_readers_stay_with_the_private_schedules(
    tmp_path, monkeypatch
):
    from cities.Baghdad import concession_readers as readers

    readers.refresh()
    receipt = json.loads((readers.HERE / "proposal-pdf.receipt.json").read_bytes())
    for path in readers.INPUTS:
        assert (
            receipt["source_sha256"][path.relative_to(ROOT).as_posix()]
            == sha256(path.read_bytes()).hexdigest()
        )
    for name in readers.SECTIONS:
        source = (readers.HERE / name).read_text()
        first = json.loads((ROOT / readers.iraq.STAGES).read_bytes())["first"]
        assert f"${first['terms']['equity']:,.1f}m" in source and "750,958" in source
        assert "$200m" not in source and "Baghdad-capital.xlsx" in source
        if name == "PROPOSAL.md":
            assert "$118.52m" in source and "$137.89m" in source
        (tmp_path / name).write_text(source)
    monkeypatch.setattr(readers, "HERE", tmp_path)
    path = tmp_path / "PROPOSAL.md"
    saved = path.read_text()
    path.write_text(saved.replace("750,958", "750,959"))
    with pytest.raises(ValueError, match="Stale PROPOSAL"):
        readers.refresh()
    readers.refresh(write=True)
    assert path.read_text() == saved


def test_city_reader_rejects_mixed_service_quantities(monkeypatch):
    import csv
    from engineering.city_reports import iraq

    reader = csv.DictReader

    def corrupt_service(stream):
        for row in reader(stream):
            if (
                Path(stream.name).name == "service.csv"
                and row["network"] == "Baghdad"
                and row["scenario"] == "independent"
            ):
                row["route_km"] = str(float(row["route_km"]) + 1)
            yield row

    monkeypatch.setattr(iraq.csv, "DictReader", corrupt_service)
    with pytest.raises(ValueError, match="Mismatched concession services for Baghdad"):
        iraq.offers(ROOT)
