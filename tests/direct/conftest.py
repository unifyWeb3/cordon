"""Shared fixtures for the hermetic M0 consensus gate.

No network. The web fetch and the model are both mocked from recorded evidence, which is
what makes the gate repeatable in CI (brief section 2: tests must not depend on the network).
"""

import json
import sys
from pathlib import Path

import pytest
from gltest.direct import pytest_plugin  # noqa: F401  (registers direct_* fixtures)

# `deploy/` holds the key-free attestation encoder that the attester, the relay and these
# tests all share. It is on the path so the Python digest can be asserted byte-identical to
# the Solidity one (`tests/direct/test_attestation_digest.py`).
ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT / "deploy"))
sys.path.insert(0, str(Path(__file__).parent))
from fixtures import FIXTURES, submit_payload  # noqa: E402

CONTRACT = "contracts/emergency_halt.py"

# Pin the GenVM SDK version explicitly.
#
# v0.2.16 is the last release that publishes genvm-universal.tar.xz; upstream renamed that asset
# to genvm-runners-all.tar.xz at v0.3.0-rc0, and genlayer-test 0.28.0 hardcodes the old name, so
# any v0.3.0-rc* pin 404s on download.
SDK_VERSION = "v0.2.16"
OWNER = "0x" + "aa" * 20
SUBMITTER = "0x" + "bb" * 20
TARGET = "0x" + "22" * 20

EXPLOIT_URL = "https://evidence.test/exploit"
BENIGN_URL = "https://evidence.test/benign"
MISSING_URL = "https://evidence.test/nonexistent"

# v2 is exercised through the JSON-RPC path: that is the only path that can arm a freeze.
RPC_URL = "https://base-sepolia-rpc.publicnode.com"


def jsonrpc_body(case_name: str) -> str:
    """A batched JSON-RPC reply whose `to` is the pool these fixtures called.

    One receipt and one transaction, exactly the two calls the contract makes. The log
    topics are derived from the fixture's selectors so the two modes agree on the semantic
    content of the transaction, not on the bytes of the fixture container.
    """
    fixture = FIXTURES[case_name]
    if case_name == "nonexistent":
        return json.dumps([
            {"jsonrpc": "2.0", "id": 1, "result": None},
            {"jsonrpc": "2.0", "id": 2, "result": None},
        ])
    payload = fixture["payload"]
    hex_placeholder = "23b872dd00000000000000000000000000000000000000000000000000000000"
    logs = []
    last_hex = hex_placeholder
    for trace in payload.get("traces") or []:
        selector = str(trace["selector"])
        hexpart = selector[2:] if selector.startswith("0x") else selector
        last_hex = hexpart
        logs.append({"topics": ["0x" + (hexpart + "00" * 32)[:64]]})
    receipt = {"status": "0x1", "logs": logs}
    tx = {
        "value": payload["receipt"].get("value", 0),
        "input": "0x" + (last_hex + "00000000")[:8],
        "from": "0x" + "cc" * 20,
        "to": payload.get("to"),
    }
    return json.dumps([
        {"jsonrpc": "2.0", "id": 1, "result": receipt},
        {"jsonrpc": "2.0", "id": 2, "result": tx},
    ])


URL_FOR = {"real_exploit": EXPLOIT_URL, "benign": BENIGN_URL, "nonexistent": MISSING_URL,
           "injected": BENIGN_URL}


def _web_mocks():
    """Digest-mode evidence URLs, kept for digest-mode fixtures elsewhere."""
    return [
        (EXPLOIT_URL, 200, json.dumps(FIXTURES["real_exploit"]["payload"])),
        (BENIGN_URL, 200, json.dumps(FIXTURES["benign"]["payload"])),
        (MISSING_URL, 404, "not found"),
    ]


def _llm_mocks():
    """A deterministic stand-in model that keys off the *observed evidence* in the prompt.

    This is what makes the gate a real test rather than a tautology: if the contract ever
    stopped passing evidence to the model, these patterns would stop matching and the
    expected verdicts would not be produced.

    It does NOT test that two different real models agree -- that needs a live network and
    is out of scope for a hermetic gate. See README "What the hermetic gate does not prove".
    """
    return [
        # exploited: a selector was called more than once, and value is LARGE
        (
            r"event_signatures_repeated_within_this_tx: 0x23b872dd",
            json.dumps(
                {
                    "verdict": "CONFIRMED_EXPLOIT",
                    "rationale": "transferFrom selector repeats eight times in one "
                    "transaction at LARGE value magnitude.",
                }
            ),
        ),
        # transaction absent from the chain
        (
            r"transaction_found: False",
            json.dumps(
                {
                    "verdict": "INSUFFICIENT_EVIDENCE",
                    "rationale": "No receipt was retrieved, so there is nothing to judge.",
                }
            ),
        ),
        # ordinary activity
        (
            r"transaction_found: True",
            json.dumps(
                {
                    "verdict": "FALSE_REPORT",
                    "rationale": "Single withdraw then a transfer, no repeated selector.",
                }
            ),
        ),
    ]


def _llm_for():
    return tuple(_llm_mocks())


def bind_case(direct_vm, direct_deploy, case_name, owner=OWNER):
    """A contract whose only mocked RPC reply is `case_name`'s reply.

    One contract per case, because mock_web's first registration wins; sharing one URL
    across cases makes every caller see the same evidence. Constructed after import on
    purpose so every test registers exactly the mock evidence it means to test.
    """
    import re as _re
    url = f"{RPC_URL}?case={case_name}"
    direct_vm.mock_web(_re.escape(url), {"method": "POST",
                                         "status": 200,
                                         "body": jsonrpc_body(case_name)})
    for pattern, response in _llm_for():
        direct_vm.mock_llm(pattern, response)
    contract = direct_deploy(CONTRACT, owner=owner,
                             evidence_url_template="",
                             evidence_mode="jsonrpc",
                             evidence_rpc_url=url,
                             sdk_version=SDK_VERSION)
    direct_vm.sender = OWNER
    return contract


@pytest.fixture
def halt(direct_vm, direct_deploy):
    """The real-exploit case-bound contract (the only case these suites adjudicate)."""
    return bind_case(direct_vm, direct_deploy, "real_exploit")


def advance_time(vm, iso: str) -> None:
	"""Move the chain clock to `iso`.

	`VMContext.warp()` sets `vm._datetime` and refreshes the cached `gl.message`, but it does
	NOT update `gl.message_raw["datetime"]` -- see `_refresh_gl_message` in
	gltest/direct/vm.py, which only refreshes sender_address and origin_address. Because
	`message_raw` is decoded once at contract import time, a contract reading the transaction
	datetime (which is what a real Intelligent Contract must do) cannot see a bare `warp()`.

	So we do both. This is a harness workaround, not contract behaviour: on a real node the
	datetime arrives fresh with every transaction.
	"""
	import genlayer.gl as _gl

	vm.warp(iso)
	_gl.message_raw["datetime"] = iso


def submit(contract, vm, case_name: str, case_id: str | None = None,
           target: str | None = None):
    """Submit one fixture as an arbitrary (non-owner) sender.

    `target` overrides the address the submitter *claims* the transaction was against,
    leaving the fixture's own `to` untouched. That is how the target-mismatch case is built.
    """
    fixture = FIXTURES[case_name]
    vm.sender = SUBMITTER
    payload = submit_payload(
        case_id or case_name,
        fixture,
        URL_FOR[case_name],
        target=target,
    )
    return contract.submit_proof(payload)


@pytest.fixture
def contract_module(direct_deploy):
	"""The loaded contract module.

	The stage-1 reduction helpers are pure and deterministic, so they can be exercised
	directly rather than only through a full adjudicate() round trip.
	"""
	import sys

	direct_deploy(
		CONTRACT,
		owner=OWNER,
		evidence_url_template="https://evidence.test/{tx_hash}",
		sdk_version=SDK_VERSION,
	)
	return sys.modules["_contract_emergency_halt"]


def pytest_sessionfinish(session, exitstatus):
	"""Refuse to let a run read as green when the EVM tests skipped.

	`test_haltable_pool.py` and `test_attestation_digest.py` compile and *execute*
	`HaltablePool.sol` on a real EVM. They are the only thing standing behind the claim that
	the freeze path works at all. Without solc they skip, and the summary reads
	"N passed, 38 skipped" -- which reads as a pass while the contract's entire
	authentication path went unverified.

	This repository exists because of calls that report success while doing nothing, so the
	default here is to fail. If node genuinely cannot be installed on the machine, set
	`CORDON_ALLOW_SKIP_NO_SOLC=1`; the skip is then accepted, on the record.
	"""
	import os

	harness = sys.modules.get("evm_harness")
	if harness is None or not getattr(harness, "SOLC_SKIPPED", None):
		return
	if os.environ.get("CORDON_ALLOW_SKIP_NO_SOLC"):
		print("\nEVM TESTS SKIPPED, accepted via CORDON_ALLOW_SKIP_NO_SOLC=1: "
		      f"{harness.SOLC_SKIPPED}")
		return
	print(
		"\nFAILING THIS SESSION: the EVM tests skipped, so the freeze path is UNVERIFIED "
		"and this run must not be reported as green.\n"
		f"  {harness.SOLC_SKIPPED}\n"
		"  Set CORDON_ALLOW_SKIP_NO_SOLC=1 to accept the skip and exit 0."
	)
	session.exitstatus = pytest.ExitCode.TESTS_FAILED
