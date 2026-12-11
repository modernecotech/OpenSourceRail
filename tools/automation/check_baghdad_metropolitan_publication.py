"""Check the Baghdad publication on a hosted runner.

Run from the repository root with
`python -m tools.automation.check_baghdad_metropolitan_publication --check`.
The retained stock audit squares 10.000000000000002 with libc pow. On one
binary64 path the 20 m U-girder handling moment is one ULP higher, changing
downstream audit identifiers. For the retained publication, verify those
links against the recalculated reports and compare every released value.
"""

from hashlib import sha256
from itertools import islice
from math import ulp
import platform
import sys
from unittest.mock import patch
import zlib

import numpy
import scipy
import shapely

from cities.Baghdad import metropolitan_publication as publication
from cities.Baghdad import residential_delivery
from cities.Baghdad.engineering.mechanical.civil import family_comparison, rail_fed_erection


RETAINED_PUBLICATION = "b9ed32b34392a7b0e79ac7dd113fcd0a7454e8c299ab887d8560ba40cb1b49ff"
MAX_DELTAS = 12
_calculate_delivery = publication.resources._selected_resources
encode = publication.access.encode


def _digest(record):
    return sha256(encode(record)).hexdigest()


def _verify_payload(record, field, digest):
    payload = {key: value for key, value in record.items() if key != field}
    if digest(payload) != record[field]:
        raise ValueError(f"Baghdad {field} differs from its contents")


def _capture(calculate, records):
    def run(*args, **kwargs):
        record = calculate(*args, **kwargs)
        records[record["evaluation_id"]] = record
        return record

    return run


def _deltas(actual, retained, path):
    if type(actual) is type(retained) is dict:
        for key in sorted(actual.keys() | retained.keys()):
            if key not in actual or key not in retained:
                yield f"{path}/{key}: field present in replay={key in actual}, retained={key in retained}"
            else:
                yield from _deltas(actual[key], retained[key], f"{path}/{key}")
    elif type(actual) is type(retained) is list:
        if len(actual) != len(retained):
            yield f"{path}: replay length={len(actual)}, retained length={len(retained)}"
        for index, (fresh, archived) in enumerate(zip(actual, retained)):
            yield from _deltas(fresh, archived, f"{path}/{index}")
    elif type(actual) is type(retained) is float:
        if actual.hex() != retained.hex():
            yield (f"{path}: replay={actual!r} ({actual.hex()}), retained={retained!r} ({retained.hex()}), "
                   f"delta={actual - retained:.17g}, retained ULP={ulp(retained):.17g}")
    elif type(actual) is not type(retained) or actual != retained:
        yield f"{path}: replay={repr(actual)[:120]}, retained={repr(retained)[:120]}"


def _assert_replay(actual, retained):
    if encode(actual) == encode(retained):
        return
    differences = list(islice(_deltas(actual, retained, ""), MAX_DELTAS + 1))
    for difference in differences[:MAX_DELTAS]:
        print(difference, file=sys.stderr)
    if len(differences) > MAX_DELTAS:
        print("Further Baghdad replay differences omitted", file=sys.stderr)
    raise ValueError("Baghdad replay differs beyond the retained structural audit identities")


def _verify_stock(reports, evaluation_id, physical_id, audit_row_id=None):
    report = reports[evaluation_id]
    _verify_payload(report, "evaluation_id", family_comparison.digest)
    matches = [row for row in report["rows"] if row["physical_id"] == physical_id]
    if len(matches) != 1 or (audit_row_id is not None and matches[0]["audit_row_id"] != audit_row_id):
        raise ValueError("Baghdad structural audit must use the cited physical stock and audit row")
    _verify_payload(matches[0], "audit_row_id", family_comparison.digest)


def _check_delivery(network, context, policy):
    stock_reports, erection_reports, base_reports = {}, {}, {}
    with (
        patch.object(family_comparison, "evaluate_high_load", _capture(family_comparison.evaluate_high_load, stock_reports)),
        patch.object(rail_fed_erection, "evaluate", _capture(rail_fed_erection.evaluate, erection_reports)),
        patch.object(residential_delivery, "evaluate", _capture(residential_delivery.evaluate, base_reports)),
    ):
        beam, civil, cost = _calculate_delivery(network, context, policy)
    beam_id, civil_id = beam["evaluation_id"], civil["evaluation_id"]
    print(f"Baghdad replay beam {beam_id}, civil {civil_id}", flush=True)
    archived = publication.access.read(publication.RECORD)
    if archived["publication_id"] != RETAINED_PUBLICATION:
        return beam, civil, cost

    archived_beam = publication.access.read(publication.resources.BEAM_DATA)
    archived_civil = archived["civil"]
    _verify_payload(archived, "publication_id", _digest)
    for record in (beam, archived_beam):
        _verify_payload(record, "evaluation_id", family_comparison.digest)
    for record in (civil, archived_civil):
        _verify_payload(record, "evaluation_id", _digest)

    if (beam_id, civil_id) == (archived_beam["evaluation_id"], archived_civil["evaluation_id"]):
        _assert_replay(cost, archived["cost"])
        return beam, civil, cost

    stock = beam["stock_section"]
    comparable_beam = dict(beam, evaluation_id=archived_beam["evaluation_id"],
                           stock_section=dict(stock,
                                              evaluation_id=archived_beam["stock_section"]["evaluation_id"]))
    orders = [dict(replay, erection_study_id=retained["erection_study_id"])
              if "erection_study_id" in replay and "erection_study_id" in retained else replay
              for replay, retained in zip(civil["orders"], archived_civil["orders"])]
    orders += civil["orders"][len(orders):]
    comparable_civil = dict(civil, orders=orders, evaluation_id=archived_civil["evaluation_id"],
                            beam_evaluation_id=archived_civil["beam_evaluation_id"],
                            stock_reference_evaluation_id=archived_civil["stock_reference_evaluation_id"])
    _assert_replay({"beam": comparable_beam, "civil": comparable_civil, "cost": cost},
                   {"beam": archived_beam, "civil": archived_civil, "cost": archived["cost"]})

    _verify_stock(stock_reports, stock["evaluation_id"], stock["physical_id"])
    base = base_reports[civil["stock_reference_evaluation_id"]]
    _verify_payload(base, "evaluation_id", _digest)
    if civil["beam_evaluation_id"] != beam_id or base["orders"] != civil["orders"]:
        raise ValueError("Baghdad delivery must bind the recalculated beam register and civil orders")
    rebound_base = dict(base, orders=orders, evaluation_id=archived_civil["stock_reference_evaluation_id"])
    _verify_payload(rebound_base, "evaluation_id", _digest)
    for order in civil["orders"]:
        erection = erection_reports[order["erection_study_id"]]
        _verify_payload(erection, "evaluation_id", family_comparison.digest)
        geometry = erection["geometry"]
        if geometry["civil_physical_id"] != order["civil_physical_id"]:
            raise ValueError("Baghdad erection study must bind the recalculated civil stock")
        _verify_stock(stock_reports, geometry["civil_evaluation_id"], geometry["civil_physical_id"],
                      geometry["civil_audit_row_id"])

    print("Verified the recalculated delivery and structural audit links against the retained Baghdad publication")
    return archived_beam, archived_civil, cost


if __name__ == "__main__":
    if sys.argv[1:] != ["--check"]:
        raise SystemExit("Use --check to verify the retained Baghdad publication")
    print(f"Baghdad runtime {platform.machine()} Python {platform.python_version()} {platform.python_compiler()} "
          f"libc {' '.join(platform.libc_ver())} NumPy {numpy.__version__} SciPy {scipy.__version__} "
          f"Shapely {shapely.__version__} GEOS {shapely.geos_version_string} zlib {zlib.ZLIB_RUNTIME_VERSION} "
          f"stock-chainage square {(float('10.000000000000002') ** 2).hex()}", flush=True)
    with patch.object(publication.resources, "_selected_resources", _check_delivery):
        publication.main()
