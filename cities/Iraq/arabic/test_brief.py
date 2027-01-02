"""Check the published Arabic edition independently of the browser renderer."""

from hashlib import sha256
from pathlib import Path
import re
import subprocess

HERE = Path(__file__).resolve().parent
ENGLISH = HERE.parent / "Iraqi-Railway-Company/Investor-brief.pdf"
ARABIC = HERE / "Investor-brief-ar.pdf"


def pages(path):
    text = subprocess.check_output(["pdftotext", "-layout", path, "-"], encoding="utf8")
    return text.removesuffix("\f").split("\f")


def test_arabic_reader():
    assert sha256(ENGLISH.read_bytes()).hexdigest() in (HERE / "render.mjs").read_text()
    source, translated = pages(ENGLISH), pages(ARABIC)
    assert len(source) == len(translated) == 30
    for n, (original, reader) in enumerate(zip(source, translated, strict=True), 1):
        assert len(re.findall("[ء-ي]", reader)) > 150, n
        # Phase one is written out in Arabic. The construction timeline retains
        # its original rasterised month ticks. Folios use two digits.
        exceptions = {"1", f"{n:03d}"}
        if n == 12:
            exceptions.update(map(str, range(0, 55, 6)))
        numbers = r"\d+(?:[,.]\d+)*"
        missing = set(re.findall(numbers, original)) - set(re.findall(numbers, reader))
        assert not missing - exceptions, (n, missing - exceptions)
    assert subprocess.check_output(["pdfinfo", "-url", ENGLISH]) == subprocess.check_output(
        ["pdfinfo", "-url", ARABIC]
    )
