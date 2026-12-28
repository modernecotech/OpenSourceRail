"""Make an offline hourly sample from NASA POWER. Explicit retrieval only."""

import argparse
import datetime as dt
import gzip
import hashlib
import json
from pathlib import Path
import sys
import time
from urllib.request import urlopen

from .survey import centre, NAMES, HERE, ROOT
from engineering.performance import run_reserved_command

SOURCE = "https://power.larc.nasa.gov/api/temporal/hourly/point"
SAMPLE = HERE / "sun-hours.json.gz"
YEAR = 2023
HOURS = tuple(
    (dt.datetime(YEAR, 1, 1) + dt.timedelta(hours=n)).strftime("%Y%m%d%H")
    for n in range(8760)
)


def url(name):
    lon, lat = centre(name)
    return (
        SOURCE
        + "?parameters=ALLSKY_SFC_SW_DWN,T2M&community=RE"
        + f"&longitude={lon:.3f}&latitude={lat:.3f}&start={YEAR}0101&end={YEAR}1231&format=JSON&time-standard=UTC"
    )


def extract(name, raw):
    a = json.loads(raw)
    h = a["header"]
    if (
        h["time_standard"] != "UTC"
        or a["parameters"]["ALLSKY_SFC_SW_DWN"]["units"] != "Wh/m^2"
        or a["parameters"]["T2M"]["units"] != "C"
    ):
        raise ValueError("Check time and irradiation units")
    p = a["properties"]["parameter"]
    # End-of-year midnight in Iraq falls at 21 UTC. Rotate the three
    # pre-dawn hours into the first day, when rail service is closed.
    points = tuple(HOURS[-3:]) + HOURS[:-3]
    data = [[p["ALLSKY_SFC_SW_DWN"][k], p["T2M"][k]] for k in points]
    if not all(0 <= s < 1500 and -55 < t < 65 for s, t in data):
        raise ValueError("Missing or out-of-range observation at " + name)
    return dict(
        source=url(name),
        response_sha256=hashlib.sha256(raw).hexdigest(),
        api=h["api"],
        model=h["sources"],
        hourly=data,
    )


def build(folder):
    folder.mkdir(parents=True, exist_ok=True)
    sample = {}
    for name in NAMES:
        path = folder / (name + ".json")
        for attempt in range(4):
            try:
                raw = (
                    path.read_bytes()
                    if path.exists()
                    else urlopen(url(name), timeout=100).read()
                )
                sample[name] = extract(name, raw)
                if not path.exists():
                    path.write_bytes(raw)
                break
            except (OSError, ValueError) as e:
                if path.exists() or attempt == 3:
                    raise
                print("Retry", name, str(e), flush=True)
                time.sleep(3 * (attempt + 1))
        print(
            name,
            "GHI kWh/m²",
            round(sum(s for s, t in sample[name]["hourly"]) / 1000, 1),
            flush=True,
        )
    return dict(time_zone="UTC+3", year=YEAR, fields=["Wh/m²", "°C"], areas=sample)


def main():
    if "--worker" not in sys.argv:
        return run_reserved_command(
            ROOT,
            HERE,
            "iraq-climate",
            100 * 1024**2,
            [sys.executable, "-m", "cities.Iraq.weather", "--worker", *sys.argv[1:]],
            minimum_free_gib=20,
        )[1]
    p = argparse.ArgumentParser()
    p.add_argument("--worker", action="store_true")
    p.add_argument("--cache", type=Path, default=ROOT / "build/iraq-weather")
    p.add_argument("--check", action="store_true")
    args = p.parse_args()
    data = build(args.cache)
    if args.check:
        if data != json.loads(gzip.decompress(SAMPLE.read_bytes())):
            raise ValueError("Irradiation differs. Review before updating.")
    else:
        SAMPLE.write_bytes(
            gzip.compress(
                json.dumps(data, separators=(",", ":"), sort_keys=True).encode(),
                mtime=0,
            )
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
