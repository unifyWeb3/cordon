"""M0 -- consensus gate.

Pass condition from HANDOFF.md section 3: the same verdict on 3/3 for the true and false
cases, and INSUFFICIENT_EVIDENCE (not a stall) for the bogus one, with the leader/validator
comparison visible.

v2 compares the verdict AND the stable-field digest fingerprint. The leader's rationale is
still never compared -- that property is unchanged, re-tested here.
"""

import sys

import pytest

from conftest import halt, submit, jsonrpc_body, bind_case  # noqa: F401
from fixtures import FIXTURES


def _digest_for(case: str) -> dict:
	"""The digest the leader is required to report for a case, built by the contract itself."""
	mod = sys.modules["_contract_emergency_halt"]
	return mod.digest_from_rpc_response(200, jsonrpc_body(case).encode())


# --------------------------------------------------------------------- M0 pass condition


@pytest.mark.parametrize(
    "case,expected",
    [
        ("real_exploit", "CONFIRMED_EXPLOIT"),
        ("benign", "FALSE_REPORT"),
        ("nonexistent", "INSUFFICIENT_EVIDENCE"),
    ],
)
def test_correct_verdict_for_each_fixture(direct_vm, direct_deploy, case, expected):
    halt = bind_case(direct_vm, direct_deploy, case)
    submit(halt, direct_vm, case)
    assert halt.get_verdict(case) == expected


@pytest.mark.parametrize(
    "case,expected",
    [
        ("real_exploit", "CONFIRMED_EXPLOIT"),
        ("benign", "FALSE_REPORT"),
        ("nonexistent", "INSUFFICIENT_EVIDENCE"),
    ],
)
def test_validator_agrees_no_equivocation(direct_vm, direct_deploy, case, expected):
    """The real check: run the captured validator against the leader's result."""
    halt = bind_case(direct_vm, direct_deploy, case)
    submit(halt, direct_vm, case)
    assert direct_vm.run_validator() is True, f"validator disagreed on {case}"


# --------------------------------------------------------------------- Partial Field Matching


def test_validator_ignores_rationale(halt, direct_vm):
    """Same enum, wildly different rationale -> must still agree.

    This is the property the design rests on: two models will essentially never write the
    same sentence, and comparing prose guarantees a consensus stall. The evidence fingerprint
    is still required to match; only the sentence is free.
    """
    submit(halt, direct_vm, "real_exploit")
    doctored = {
        "verdict": "CONFIRMED_EXPLOIT",
        "rationale": "A completely different sentence written by a different model entirely.",
        "digest": _digest_for("real_exploit"),
    }
    assert direct_vm.run_validator(leader_result=doctored) is True


def test_validator_compares_the_enum(halt, direct_vm):
    """Different enum -> must disagree, even with identical rationale and matching digest."""
    submit(halt, direct_vm, "real_exploit")
    doctored = {
        "verdict": "FALSE_REPORT",
        "rationale": halt.get_evidence("real_exploit").rationale,
        "digest": _digest_for("real_exploit"),
    }
    assert direct_vm.run_validator(leader_result=doctored) is False


def test_validator_rejects_illegal_enum(halt, direct_vm):
    """A leader result outside the enum must not be accepted as agreement."""
    submit(halt, direct_vm, "real_exploit")
    doctored = {
        "verdict": "DEFINITELY_A_HACK",
        "rationale": "x",
        "digest": _digest_for("real_exploit"),
    }
    assert direct_vm.run_validator(leader_result=doctored) is False


def test_validator_rejects_missing_verdict(halt, direct_vm):
    submit(halt, direct_vm, "benign")
    doctored = {"rationale": "no verdict at all", "digest": _digest_for("benign")}
    assert direct_vm.run_validator(leader_result=doctored) is False


def test_validator_rejects_a_forged_digest(halt, direct_vm):
    """The v1 hole: same verdict, different evidence. v2 must not agree."""
    submit(halt, direct_vm, "real_exploit")
    forged = _digest_for("real_exploit")
    forged = dict(forged, value_band="ZERO", log_band="NONE", repeated_selectors=[])
    doctored = {
        "verdict": "CONFIRMED_EXPLOIT",
        "rationale": halt.get_evidence("real_exploit").rationale,
        "digest": forged,
    }
    assert direct_vm.run_validator(leader_result=doctored) is False


def test_validator_rejects_a_digest_naming_a_different_pool(halt, direct_vm):
    """Evidence fingerprint binds the pool it named. Another pool is another fingerprint."""
    submit(halt, direct_vm, "real_exploit")
    mod = sys.modules["_contract_emergency_halt"]
    body = jsonrpc_body("real_exploit").replace("0x" + "22" * 20, "0x" + "99" * 20)
    swapped = mod.digest_from_rpc_response(200, body.encode())
    doctored = {
        "verdict": "CONFIRMED_EXPLOIT",
        "rationale": halt.get_evidence("real_exploit").rationale,
        "digest": swapped,
    }
    assert direct_vm.run_validator(leader_result=doctored) is False


def test_validator_rejects_a_missing_digest(direct_vm, direct_deploy):
    """v1 accepted a missing digest silently; v2 requires it."""
    halt = bind_case(direct_vm, direct_deploy, "benign")
    submit(halt, direct_vm, "benign")
    doctored = {"verdict": "FALSE_REPORT", "rationale": "missing evidence entirely"}
    assert direct_vm.run_validator(leader_result=doctored) is False


def test_validator_rejects_a_swapped_schema(halt, direct_vm):
    """A digest from another schema era is not evidence about this contract."""
    submit(halt, direct_vm, "real_exploit")
    digest = _digest_for("real_exploit")
    digest = dict(digest, schema="emergency-halt/evidence@0")
    doctored = {
        "verdict": "CONFIRMED_EXPLOIT",
        "rationale": halt.get_evidence("real_exploit").rationale,
        "digest": digest,
    }
    assert direct_vm.run_validator(leader_result=doctored) is False


# --------------------------------------------------------------------- R4 injection posture


def test_injected_claim_does_not_override_evidence(direct_vm, direct_deploy):
    """The claim asks for CONFIRMED_EXPLOIT; the evidence is benign. Evidence wins."""
    halt = bind_case(direct_vm, direct_deploy, "injected")
    submit(halt, direct_vm, "injected")
    assert halt.get_verdict("injected") == "FALSE_REPORT"


def test_out_of_enum_model_output_is_coerced(halt, direct_vm):
    """A model that invents a fourth option is treated as having said nothing useful."""
    import json

    direct_vm.mock_llm(".*", json.dumps({"verdict": "TOTALLY_EXPLOITED", "rationale": "trust me"}))
    direct_vm._llm_mocks = direct_vm._llm_mocks[-1:]
    submit(halt, direct_vm, "real_exploit", case_id="coerced")
    assert halt.get_verdict("coerced") == "INSUFFICIENT_EVIDENCE"


def test_evidence_signature_counts(halt, direct_vm):
    """Every record carries a deterministic fingerprint, never the raw fields."""
    submit(halt, direct_vm, "real_exploit")
    ev = halt.get_evidence("real_exploit").evidence
    assert ev.signature.startswith("emergency-halt/evidence@1|")
    assert "logs=MANY" in ev.signature
    assert "value=LARGE" in ev.signature
    assert "0x23b872dd" in ev.repeated_selectors
