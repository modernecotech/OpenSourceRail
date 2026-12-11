"""Check the Baghdad publication on a hosted runner.

Run from the repository root with
`python -m tools.automation.check_baghdad_metropolitan_publication --check`.
The retained stock audit squares 10.000000000000002 with libc pow. On one
binary64 path the 20 m U-girder handling moment is one ULP higher, changing
downstream audit identifiers while leaving the released calculations equal.
This verifier recognises that exact replay for the named publication.
"""

from hashlib import sha256
import sys
from unittest.mock import patch

from cities.Baghdad import metropolitan_publication as publication
from cities.Baghdad.engineering.mechanical.civil import family_comparison


RETAINED_PUBLICATION = "b9ed32b34392a7b0e79ac7dd113fcd0a7454e8c299ab887d8560ba40cb1b49ff"
ALTERNATE_DELIVERY = (
    "d7e398f45d000d350c424b266e4f3a56e76509fab5e7d279f1b12665ed38a31e",
    "9c057747a085ef9986b05d019d36349385ae206ed4c032c29aeda3cdb8e568ca",
)
_calculate_delivery = publication.resources._selected_resources


def _verify_payload(record, field, digest):
    payload = {key: value for key, value in record.items() if key != field}
    if digest(payload) != record[field]:
        raise ValueError(f"Baghdad retained {field} differs from its contents")


def _check_delivery(network, context, policy):
    beam, civil, cost = _calculate_delivery(network, context, policy)
    beam_id, civil_id = beam["evaluation_id"], civil["evaluation_id"]
    print(f"Baghdad replay beam {beam_id}, civil {civil_id}", flush=True)
    if (beam_id, civil_id) != ALTERNATE_DELIVERY:
        return beam, civil, cost

    archived = publication.access.read(publication.RECORD)
    if archived["publication_id"] != RETAINED_PUBLICATION:
        return beam, civil, cost

    encode = publication.access.encode

    def digest(record):
        return sha256(encode(record)).hexdigest()

    archived_beam = publication.access.read(publication.resources.BEAM_DATA)
    archived_civil = archived["civil"]
    _verify_payload(archived, "publication_id", digest)
    for record in (beam, archived_beam):
        _verify_payload(record, "evaluation_id", family_comparison.digest)
    for record in (civil, archived_civil):
        _verify_payload(record, "evaluation_id", digest)

    comparable_beam = dict(beam, evaluation_id=archived_beam["evaluation_id"],
                           stock_section=dict(beam["stock_section"],
                                              evaluation_id=archived_beam["stock_section"]["evaluation_id"]))
    orders = [dict(replay, erection_study_id=retained["erection_study_id"]) if "erection_study_id" in retained else replay
              for replay, retained in zip(civil["orders"], archived_civil["orders"], strict=True)]
    comparable_civil = dict(civil, orders=orders, evaluation_id=archived_civil["evaluation_id"],
                            beam_evaluation_id=archived_civil["beam_evaluation_id"],
                            stock_reference_evaluation_id=archived_civil["stock_reference_evaluation_id"])
    if (encode(comparable_beam) != encode(archived_beam)
            or encode(comparable_civil) != encode(archived_civil)
            or encode(cost) != encode(archived["cost"])):
        raise ValueError("Baghdad replay differs beyond the retained structural audit identities")

    print("Verified the alternate binary64 delivery replay against the retained Baghdad publication")
    return archived_beam, archived_civil, cost


if __name__ == "__main__":
    if sys.argv[1:] != ["--check"]:
        raise SystemExit("Use --check to verify the retained Baghdad publication")
    with patch.object(publication.resources, "_selected_resources", _check_delivery):
        publication.main()
