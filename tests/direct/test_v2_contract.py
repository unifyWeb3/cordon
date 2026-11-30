"""v2 contract behaviour, tested against the accepted baseline in `baseline-accepted`.

Every test here asserts a property the v1 contract did NOT have, or a rule the v1 contract
had only as an off-chain convention. The tests fail loudly: no skips, no soft asserts.
"""

import json
from datetime import datetime, timedelta, timezone

import pytest

from conftest import (CONTRACT, OWNER, RPC_URL, SDK_VERSION, SUBMITTER,  # noqa: F401
                      TARGET, advance_time, jsonrpc_body, halt, submit, bind_case)
from fixtures import FIXTURES, TARGET as FIXTURE_TARGET

OTHER_POOL = "0x" + "99" * 20


def digest_module():
	import sys
	try:
		return sys.modules["_contract_emergency_halt"]
	except KeyError as exc:  # pragma: no cover
		raise RuntimeError("contract module was not loaded; deploy it first") from exc


# ---------------------------------------------------------------- record shape


def test_stats_reports_the_contract_version(halt):
	assert int(halt.stats()["version"]) == 2


def test_bound_arm_records_the_binding_decision(halt, direct_vm):
	submit(halt, direct_vm, "real_exploit")
	p = halt.get_evidence("real_exploit")
	assert p.verdict == "CONFIRMED_EXPLOIT"
	assert p.target_binding == "bound"
	assert p.evidence_verified is True
	assert p.frozen is True


def test_verdict_bundle_round_trips(halt, direct_vm):
	submit(halt, direct_vm, "real_exploit")
	b = halt.verdict_bundle("real_exploit")
	assert b["version"] == 2
	assert b["case_id"] == "real_exploit"
	assert b["target"] == TARGET
	assert b["tx_hash"] == "0x" + "ab" * 32
	assert b["verdict"] == "CONFIRMED_EXPLOIT"
	assert b["finalized"] is True
	assert b["frozen"] is True
	assert b["freeze_armed"] is True
	assert b["expires_at_epoch"] > 0
	assert b["target_binding"] == "bound"
	assert b["evidence_verified"] is True
	assert b["active_freeze_case"] == "real_exploit"
	assert b["evidence"]["value_band"] == "LARGE"


def test_verdict_bundle_for_a_non_freezing_case_is_zero_armed(direct_vm, direct_deploy):
	halt = bind_case(direct_vm, direct_deploy, "benign")
	submit(halt, direct_vm, "benign")
	b = halt.verdict_bundle("benign")
	assert b["freeze_armed"] is False
	assert b["expires_at_epoch"] == 0
	assert b["active_freeze_case"] == ""


def test_verdict_bundle_refuses_an_unknown_case(halt):
	with pytest.raises(BaseException) as exc:
		halt.verdict_bundle("nope")
	assert "unknown case_id" in str(exc.value)


# ---------------------------------------------------------------- the digest mode can't arm a freeze


def _digest_contract(direct_vm, direct_deploy):
	for name in ("real_exploit", "benign", "nonexistent", "injected"):
		fixture = FIXTURES[name]
		url = {"real_exploit": "https://evidence.test/exploit",
		       "benign": "https://evidence.test/benign",
		       "injected": "https://evidence.test/injected",
		       "nonexistent": "https://evidence.test/nonexistent"}[name]
		direct_vm.mock_web(url, {"method": "GET", "status": 200,
		                        "body": json.dumps(fixture["payload"])})
	read_exploit_url = "https://evidence.test/exploit"
	direct_vm.mock_llm(
		r"event_signatures_repeated_within_this_tx: 0x23b872dd",
		json.dumps({"verdict": "CONFIRMED_EXPLOIT", "rationale": "repeat selector"}))
	direct_vm.mock_llm(r"transaction_found: True",
	                   json.dumps({"verdict": "FALSE_REPORT", "rationale": "benign"}))
	direct_vm.mock_llm(r"transaction_found: False",
	                   json.dumps({"verdict": "INSUFFICIENT_EVIDENCE", "rationale": "missing"}))
	direct_vm.sender = OWNER
	contract = direct_deploy(CONTRACT, owner=OWNER,
	                         evidence_url_template="https://evidence.test/{tx_hash}",
	                         evidence_mode="digest",
	                         sdk_version=SDK_VERSION)
	direct_vm.sender = SUBMITTER
	return contract


def _submit_digest(contract, case_id, target=TARGET, url="https://evidence.test/exploit"):
	return contract.submit_proof(json.dumps({
		"case_id": case_id,
		"target": target,
		"tx_hash": "0x" + "ab" * 32,
		"claim": "Attacker drained the pool with a repeated selector.",
		"evidence_url": url,
	}))


def test_digest_mode_confirmation_is_refused_at_the_record_layer(direct_vm, direct_deploy):
	halt = _digest_contract(direct_vm, direct_deploy)
	_submit_digest(halt, "staged-check")
	p = halt.get_evidence("staged-check")
	assert p.verdict == "INSUFFICIENT_EVIDENCE", (
		"verdict from caller-supplied evidence must never confirm a freeze")
	assert p.frozen is False
	assert p.expires_at == ""
	assert p.target_binding == "refused:digest_mode"
	assert "submitter-supplied" in p.rationale
	assert p.evidence_verified is False
	stats = halt.stats()
	assert int(stats["freezes"]) == 0


def test_digest_mode_refusal_cannot_arm_even_if_the_model_would_confirm(
	direct_vm, direct_deploy
):
	"""Digest side of the control: the model confirms, the contract refuses to arm."""
	digest_side = _digest_contract(direct_vm, direct_deploy)
	_submit_digest(digest_side, "digest-side", target=TARGET)
	p = digest_side.get_evidence("digest-side")
	assert p.verdict == "INSUFFICIENT_EVIDENCE"
	assert p.target_binding == "refused:digest_mode"
	assert p.frozen is False


def test_jsonrpc_side_of_the_control_confirms_and_arms(direct_vm, direct_deploy):
	"""The positive control: the same fixture through the chain-enforced path arms."""
	from conftest import bind_case

	rpc_side = bind_case(direct_vm, direct_deploy, "real_exploit")
	rpc_side.submit_proof(json.dumps({
		"case_id": "rpc-side",
		"target": TARGET,
		"tx_hash": "0x" + "ab" * 32,
		"claim": "Attacker drained the pool with a repeated selector.",
	}))
	p = rpc_side.get_evidence("rpc-side")
	assert p.verdict == "CONFIRMED_EXPLOIT"
	assert p.frozen is True


def _missing_tx_confirming_contract(direct_vm, direct_deploy):
	"""A contract whose missing-transaction model response is a wrongful confirmation."""
	import re

	url = f"{RPC_URL}?case=missing-model-confirms"
	direct_vm.mock_web(re.escape(url), {"method": "POST",
	                                     "status": 200,
	                                     "body": jsonrpc_body("nonexistent")})
	direct_vm.mock_llm(
		r".*",
		json.dumps({"verdict": "CONFIRMED_EXPLOIT",
		            "rationale": "the model wrongly confirms a missing transaction"}),
	)
	contract = direct_deploy(CONTRACT, owner=OWNER,
	                         evidence_url_template="",
	                         evidence_mode="jsonrpc",
	                         evidence_rpc_url=url,
	                         sdk_version=SDK_VERSION)
	direct_vm.sender = OWNER
	return contract


def test_missing_transaction_cannot_confirm_or_arm_a_freeze_even_if_the_model_confirms(
	direct_vm, direct_deploy
):
	"""Missing evidence is insufficient even when the model says it is an exploit."""
	halt = _missing_tx_confirming_contract(direct_vm, direct_deploy)
	direct_vm.sender = SUBMITTER
	halt.submit_proof(json.dumps({
		"case_id": "missing-model-confirms",
		"target": TARGET,
		"tx_hash": "0x" + "ab" * 32,
		"claim": "the missing transaction drained the pool",
	}))

	p = halt.get_evidence("missing-model-confirms")
	assert p.evidence.tx_found is False
	assert p.verdict == "INSUFFICIENT_EVIDENCE"
	assert p.frozen is False
	assert p.expires_at == ""
	assert p.target_binding == "unverified"
	assert p.evidence_verified is False
	assert halt.is_frozen("missing-model-confirms") is False

	bundle = halt.verdict_bundle("missing-model-confirms")
	assert bundle["verdict"] == "INSUFFICIENT_EVIDENCE"
	assert bundle["frozen"] is False
	assert bundle["freeze_armed"] is False
	assert bundle["active_freeze_case"] == ""
	assert int(halt.stats()["freezes"]) == 0


def test_retained_missing_transaction_confirmation_is_overridden_on_read_and_ineligible(
	direct_vm, direct_deploy
):
	"""Even a retained raw confirmation cannot survive a missing-evidence re-read."""
	halt = _missing_tx_confirming_contract(direct_vm, direct_deploy)
	direct_vm.sender = SUBMITTER
	halt.submit_proof(json.dumps({
		"case_id": "retained-missing-confirmation",
		"target": TARGET,
		"tx_hash": "0x" + "ab" * 32,
		"claim": "the missing transaction drained the pool",
	}))

	# Simulate a retained/malformed raw record. The public read paths must not trust it.
	raw = halt.proofs["retained-missing-confirmation"]
	raw.verdict = "CONFIRMED_EXPLOIT"
	raw.leader_verdict = "CONFIRMED_EXPLOIT"
	raw.frozen = True
	raw.expires_at = "2099-01-01T00:00:00Z"
	raw.target_binding = "bound"
	raw.evidence_verified = True

	assert halt.get_verdict("retained-missing-confirmation") == "INSUFFICIENT_EVIDENCE"
	read_back = halt.get_evidence("retained-missing-confirmation")
	assert read_back.verdict == "INSUFFICIENT_EVIDENCE"
	assert read_back.frozen is False
	assert read_back.expires_at == ""
	assert read_back.target_binding == "unverified"
	assert read_back.evidence_verified is False

	bundle = halt.verdict_bundle("retained-missing-confirmation")
	assert bundle["verdict"] == "INSUFFICIENT_EVIDENCE"
	assert bundle["frozen"] is False
	assert bundle["freeze_armed"] is False
	assert bundle["active_freeze_case"] == ""
	assert halt.is_frozen("retained-missing-confirmation") is False
	assert int(halt.seconds_remaining("retained-missing-confirmation")) == 0

	# The permissionless cleanup path clears the retained confirmation in storage too.
	assert halt.reap_expired("retained-missing-confirmation") is True
	cleared = halt.proofs["retained-missing-confirmation"]
	assert cleared.verdict == "INSUFFICIENT_EVIDENCE"
	assert cleared.frozen is False
	assert cleared.expires_at == ""
	assert cleared.target_binding == "unverified"
	assert cleared.evidence_verified is False


def test_caller_supplied_evidence_url_is_ignored_in_jsonrpc_mode(halt, direct_vm):
	halt.submit_proof(json.dumps({
		"case_id": "url-override",
		"target": TARGET,
		"tx_hash": "0x" + "ab" * 32,
		"claim": "drain",
		"evidence_url": "https://attacker.example.test/evidence.json",
	}))
	p = halt.get_evidence("url-override")
	assert p.evidence_url != "https://attacker.example.test/evidence.json"
	assert p.target_binding == "bound"


# ---------------------------------------------------------------- the binding gate runs before the model


def test_mismatch_means_insufficient_even_if_the_model_would_confirm(halt, direct_vm):
	"""The A-policy rule: when the destination is wrong, the model is not asked at all."""
	direct_vm.mock_llm(".*", json.dumps({"verdict": "CONFIRMED_EXPLOIT",
	                                     "rationale": "it looks like a drain"}))
	halt.submit_proof(json.dumps({
		"case_id": "bind-refusal",
		"target": OTHER_POOL,
		"tx_hash": "0x" + "ab" * 32,
		"claim": "drain",
	}))
	p = halt.get_evidence("bind-refusal")
	assert p.verdict == "INSUFFICIENT_EVIDENCE"
	assert p.rationale == "contract-target-binding: the fetched transaction did not touch the claimed target"
	assert p.target_binding == "refused:target_mismatch"
	assert p.evidence_verified is False
	assert p.frozen is False
	stats = halt.stats()
	assert int(stats["freezes"]) == 0


def test_binding_gate_records_the_true_destination(halt, direct_vm):
	halt.submit_proof(json.dumps({
		"case_id": "bind-truth",
		"target": OTHER_POOL,
		"tx_hash": "0x" + "ab" * 32,
		"claim": "drain",
	}))
	p = halt.get_evidence("bind-truth")
	# The record shows where the transaction went, not where the claim said it went.
	assert p.evidence.tx_to == TARGET
	assert p.target == OTHER_POOL


# ---------------------------------------------------------------- one live arm per target


def test_second_live_arm_on_the_same_target_is_refused(halt, direct_vm):
	submit(halt, direct_vm, "real_exploit", case_id="arm-1")
	assert halt.get_evidence("arm-1").frozen is True

	submit(halt, direct_vm, "real_exploit", case_id="arm-2")
	p = halt.get_evidence("arm-2")
	assert p.verdict == "INSUFFICIENT_EVIDENCE"
	assert p.target_binding == "refused:freeze_active"
	assert "already holds" in p.rationale
	assert p.frozen is False
	assert "arm-1" == halt.verdict_bundle("arm-2")["active_freeze_case"]
	stats = halt.stats()
	assert int(stats["freezes"]) == 1


def test_freeze_count_and_arm_recur_after_the_window_closes(halt, direct_vm):
	submit(halt, direct_vm, "real_exploit", case_id="later-1")
	expiry = halt.get_evidence("later-1").expires_at

	base = datetime.fromisoformat(expiry.replace("Z", "+00:00")) + timedelta(seconds=120)
	advance_time(direct_vm, base.astimezone(timezone.utc).isoformat().replace("+00:00", "Z"))
	assert halt.is_frozen("later-1") is False
	assert halt.reap_expired("later-1") is True

	submit(halt, direct_vm, "real_exploit", case_id="later-2")
	p = halt.get_evidence("later-2")
	assert p.verdict == "CONFIRMED_EXPLOIT"
	assert p.target_binding == "bound"
	assert p.frozen is True
	stats = halt.stats()
	assert int(stats["freezes"]) == 2


def test_active_freeze_case_clears_when_reaped(halt, direct_vm):
	submit(halt, direct_vm, "real_exploit", case_id="clear-1")
	expiry = halt.get_evidence("clear-1").expires_at

	base = datetime.fromisoformat(expiry.replace("Z", "+00:00")) + timedelta(seconds=120)
	advance_time(direct_vm, base.astimezone(timezone.utc).isoformat().replace("+00:00", "Z"))
	assert halt.reap_expired("clear-1") is True
	b = halt.verdict_bundle("clear-1")
	assert b["active_freeze_case"] == ""
	assert b["freeze_armed"] is False


# ---------------------------------------------------------------- input validation

@pytest.mark.parametrize("bad,label", [
    ("", "empty"),
    ("-x", "leading non-alnum"),
    ("a b", "space"),
    ("a" * 65, "too long"),
    ("..", "dot-dot"),
    ("a/b", "slash"),
])
def test_bad_case_id_is_rejected(halt, direct_vm, bad, label):
	with pytest.raises(BaseException) as exc:
		halt.submit_proof(json.dumps({
			"case_id": bad,
			"target": TARGET,
			"tx_hash": "0x" + "ab" * 32,
			"claim": "drain",
		}))
	assert "case_id" in str(exc.value), label


def test_good_case_id_is_accepted(direct_vm, direct_deploy):
	halt = bind_case(direct_vm, direct_deploy, "benign")
	submit(halt, direct_vm, "benign", case_id="case-2026.11_03")
	# If the submission raised, this line is never reached.
	assert halt.get_verdict("case-2026.11_03") == "FALSE_REPORT"


@pytest.mark.parametrize("bad,label", [
    ("0x" + "11" * 19, "19 bytes"),
    ("0x" + "22" * 20 + "ff", "too long"),
    ("nothex", "not hex"),
    ("0x" + "zz" * 20, "not hex digits"),
    ("0x" + "00" * 20, "the zero address"),
    ("", "empty"),
])
def test_bad_target_is_rejected(halt, direct_vm, bad, label):
	with pytest.raises(BaseException) as exc:
		halt.submit_proof(json.dumps({
			"case_id": "validation-bad-target",
			"target": bad,
			"tx_hash": "0x" + "ab" * 32,
			"claim": "drain",
		}))
	assert "target" in str(exc.value), label


def test_good_target_is_accepted(direct_vm, direct_deploy):
	halt = bind_case(direct_vm, direct_deploy, "benign")
	submit(halt, direct_vm, "benign", case_id="good-target", target="0x" + "Aa" * 20)
	# The checksummed target is accepted verbatim, and compared case-insensitively.
	assert halt.get_evidence("good-target").target == "0x" + "Aa" * 20


@pytest.mark.parametrize("bad,label", [
    ("0x" + "ab" * 31, "31 bytes"),
    ("0x" + "ab" * 33, "33 bytes"),
    ("nothex", "not hex"),
    ("0x" + "zz" * 32, "not hex digits"),
    ("", "empty"),
])
def test_bad_tx_hash_is_rejected(halt, direct_vm, bad, label):
	with pytest.raises(BaseException) as exc:
		halt.submit_proof(json.dumps({
			"case_id": "validation-bad-hash",
			"target": TARGET,
			"tx_hash": bad,
			"claim": "drain",
		}))
	assert "tx_hash" in str(exc.value), label


def test_empty_claim_is_rejected_with_a_positive_control(direct_vm, direct_deploy):
	halt = bind_case(direct_vm, direct_deploy, "benign")
	with pytest.raises(BaseException) as exc:
		halt.submit_proof(json.dumps({
			"case_id": "empty-claim",
			"target": TARGET,
			"tx_hash": "0x" + "ab" * 32,
			"claim": "   ",
		}))
	assert "claim" in str(exc.value)
	# Positive control for the same test path: a non-empty claim is accepted.
	submit(halt, direct_vm, "benign", case_id="empty-claim-control")


def test_case_id_is_a_case_sensitive_key(direct_vm, direct_deploy):
	halt = bind_case(direct_vm, direct_deploy, "benign")
	submit(halt, direct_vm, "benign", case_id="dup-case")
	submit(halt, direct_vm, "benign", case_id="DUP-CASE")
	assert halt.get_verdict("dup-case") == "FALSE_REPORT"
	assert halt.get_verdict("DUP-CASE") == "FALSE_REPORT"


# ---------------------------------------------------------------- digest stability across casing


def test_digest_signature_is_stable_under_hex_casing(contract_module):
	mod = contract_module
	receipt_a = {"status": "0x1", "logs": [{"topics": ["0xABCDEF" + "00" * 25]},
	                                        {"topics": ["0xABCDEF" + "00" * 25]}]}
	receipt_b = {"status": "0X1", "logs": [{"topics": ["0xabcdef" + "00" * 25]},
	                                        {"topics": ["0xabcdef" + "00" * 25]}]}
	tx_a = {"value": "0x1", "input": "0x23B872DD", "to": TARGET}
	tx_b = {"value": "0x1", "input": "0x23b872dd", "to": TARGET}
	a = mod.derive_digest_from_rpc(receipt_a, tx_a)
	b = mod.derive_digest_from_rpc(receipt_b, tx_b)
	assert mod.digest_signature(a) == mod.digest_signature(b)


def test_digest_covers_casing_normalized_inputs(contract_module):
	digest = contract_module.derive_digest_from_rpc(
		{"status": "0x1", "logs": [{"topics": ["0xABCDEF" + "00" * 25]}]},
		{"value": "0x1", "input": "0x23B872DD0000000000000000", "to": TARGET},
	)
	assert digest["input_selector"] == "0x23b872dd"
	assert digest["selectors"][0] == digest["selectors"][0].lower()


def test_stats_version_is_the_only_new_stat(halt, direct_vm):
	stats = halt.stats()
	assert sorted(stats.keys()) == ["cases", "default_freeze_seconds", "evidence_url_template",
	                                "freezes", "owner", "submits", "version"]


# ---------------------------------------------------------------- refusal fields persist

def test_refusal_record_persists_target_mismatch(halt, direct_vm):
	submit(halt, direct_vm, "real_exploit", case_id="persist-bind", target=OTHER_POOL)
	b = halt.verdict_bundle("persist-bind")
	assert b["target_binding"] == "refused:target_mismatch"
	assert b["evidence_verified"] is False


def test_refusal_record_persists_digest_mode(direct_vm, direct_deploy):
	halt = _digest_contract(direct_vm, direct_deploy)
	_submit_digest(halt, "persist-digest")
	b = halt.verdict_bundle("persist-digest")
	assert b["target_binding"] == "refused:digest_mode"
	assert b["evidence_verified"] is False
	assert b["freeze_armed"] is False
