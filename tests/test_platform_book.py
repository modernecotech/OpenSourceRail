"""Comprehensive ebook receipt checks without the held integrated dossier."""

from hashlib import sha256
from pathlib import Path
import shutil
import re

import pytest

from engineering import platform_book


def test_digest_streams_multiple_chunks_with_identical_sha(tmp_path, monkeypatch):
    source = tmp_path / "large-source.bin"
    source.write_bytes(bytes(range(256)) * 8193)
    expected = sha256(source.read_bytes()).hexdigest()
    original_read_bytes = Path.read_bytes

    def reject_whole_file_read(path):
        if path == source:
            raise AssertionError("source digest must stream")
        return original_read_bytes(path)

    monkeypatch.setattr(Path, "read_bytes", reject_whole_file_read)
    assert platform_book._digest(source) == expected


def test_reader_chapters_exclude_audit_identifiers():
    assert all(
        name == platform_book.SOURCE or name.startswith("docs/book/")
        for _, name in platform_book.CHAPTERS
    )
    for _, name in platform_book.CHAPTERS:
        chapter = (platform_book.ROOT / name).read_text()
        assert "Audit anchors:" not in chapter
        assert not re.search(r"\b[0-9a-f]{40,}\b", chapter)


def test_book_and_front_page_reconcile_to_iraq_orders():
    """Catch parallel price, service or shareholder claims drifting between releases."""
    import csv
    import json
    from math import fsum

    root = platform_book.ROOT
    city = root / "cities/Iraq"
    data = city / "data"
    cost = json.loads((data / "cost-basis.json").read_text())
    plan = json.loads((city / "Baghdad-stages/plan.json").read_text())
    stage = cost["stage"]
    (first,) = plan["first"]["facilities"]
    front = (root / "README.md").read_text()
    account = (root / "docs/book/26-benchmark.md").read_text()
    iraq = (root / "docs/book/51-iraq-samawah-baghdad.md").read_text()
    for text in (account, front):
        assert f"${stage['installed_usd_m']:,.1f}m" in text
        assert f"${first['total']:,.1f}m" in text
        assert f"{stage['trains']} " in text
        assert (
            f"{cost['ground_works']['Baghdad']['whole_network_change_fraction']:.1%}"
            in text
        )
    assert f"${fsum(stage['concession_usd_m'].values()):,.1f}m" in account
    assert f"${stage['usd_m_per_km']:.2f}m per route km" in front
    assert f"${cost['corner']['section_difference_usd_m']*1e6:,.0f}" in front
    for text in (front, iraq):
        for name in ("contract", "buyer", "bank"):
            assert f"${first[name]:,.1f}m" in text
        assert f"{first['buyer']/first['contract']:.0%} of " in text
        assert (
            f"{(first['buyer']+first['bank'])/first['installed']:.1%} of installed cost"
            in text
        )
        assert f"${first['equity']:,.1f}m" in text
        assert f"${first['first_year_cash']:,.1f}m" in text
        assert f"${first['fresh_at_close']:,.1f}m" in text
        assert f"${first['equity']/100:.2f}m" in text
        assert f"{plan['first']['terms']['irr']:.2%}" in text
        assert "$200m" not in text and "Delivery-and-costs.pdf" not in text
        assert "Baghdad-capital.xlsx" in text
        opening, vision = plan["orders"][str(plan["first"]["terms"]["interval"])]
        for route in vision["codes"]:
            assert route in text
        for network in (opening, vision):
            assert f"{network['km']:.1f} km" in text
            assert f"{network['sites']} stations" in text
        for place in ("Airport", "Nahrawan", "Basmaya", "Abu Ghraib"):
            assert place.lower() in text.lower()
        assert "Baghdad-stages/network.svg" in text
    for row in plan["first"]["annual"][:4]:
        assert f"${row['equity']:.1f}m" in front
    assert f"${first['later_calls']:,.1f}m" in iraq
    assert f"${first['buyer']+first['bank']:,.1f}m" in iraq
    with (data / "staffing.csv").open() as rows:
        city_bids = {
            r["network"]: r
            for r in csv.DictReader(rows)
            if r["scenario"] == "independent"
        }
    for name in ("Baghdad", "Samawah"):
        assert f"${float(city_bids[name]['annual_opex']):.2f}m" in iraq
    assert f"{city_bids['Samawah']['security_fte']} full-time" in iraq
    speed = cost["speed_test"]
    assert f"{speed['least_capital']['cap_kmh']} km/h" in account
    assert f"{speed['least_present_cost']['cap_kmh']} km/h" in account
    delta = (
        speed["reacceleration"]["installed_usd_m"] - speed["control"]["installed_usd_m"]
    )
    assert f"${delta:.1f}m" in account


def test_historical_renderer_has_separate_default_output():
    render = platform_book._renderer(platform_book.ROOT)
    assert render.DEFAULT_OUT != platform_book.ROOT / platform_book.BOOK


def test_platform_book_receipt_binds_sources_and_pdf(tmp_path):
    source_root = platform_book.ROOT
    assert len(platform_book.CHAPTERS) == 69
    assert len(platform_book.PARTS) == 12
    for name in (
        *platform_book._inputs(source_root),
        platform_book.BOOK,
        platform_book.RECEIPT,
    ):
        target = tmp_path / name
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source_root / name, target)

    assert platform_book.build(root=tmp_path, check=True)["cached"] is True

    book_source = tmp_path / platform_book.SOURCE
    original = book_source.read_bytes()
    book_source.write_bytes(original + b"\nchanged\n")
    with pytest.raises(ValueError, match="sources, PDF or receipt differ"):
        platform_book.build(root=tmp_path, check=True)

    book_source.write_bytes(original)
    illustration = tmp_path / "docs/images/v06/v06-cabin.webp"
    with illustration.open("ab") as stream:
        stream.write(b"changed")
    with pytest.raises(ValueError, match="sources, PDF or receipt differ"):
        platform_book.build(root=tmp_path, check=True)

    shutil.copyfile(source_root / "docs/images/v06/v06-cabin.webp", illustration)
    with (tmp_path / platform_book.BOOK).open("ab") as stream:
        stream.write(b"\nchanged\n")
    with pytest.raises(ValueError, match="sources, PDF or receipt differ"):
        platform_book.build(root=tmp_path, check=True)
