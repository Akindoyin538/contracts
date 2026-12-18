"""Tests for scripts/check_events.py.

Focused regression coverage for duplicate event documentation rows and
duplicate discriminator definitions, plus distinct topics with valid
payloads (issue #242).
"""

import importlib.util
import sys
from pathlib import Path

import pytest


SCRIPT_PATH = Path(__file__).resolve().parent / "check_events.py"


def _load_check_events():
    spec = importlib.util.spec_from_file_location("check_events", SCRIPT_PATH)
    module = importlib.util.module_from_spec(spec)
    sys.modules["check_events"] = module
    spec.loader.exec_module(module)
    return module


check_events = _load_check_events()


VALID_PAYLOAD = "(address, i128)"


def _write(path: Path, text: str) -> Path:
    path.write_text(text, encoding="utf-8")
    return path


def test_distinct_topics_with_valid_payloads_pass(tmp_path):
    rust = _write(
        tmp_path / "events.rs",
        """
        pub fn emit_transfer() {
            env.events().publish((symbol_short!("transfer"),), (from, amount));
        }

        pub fn emit_mint() {
            env.events().publish((symbol_short!("mint"),), (to, amount));
        }
        """,
    )
    docs = _write(
        tmp_path / "EVENTS.md",
        """
        | Topic | Payload |
        | --- | --- |
        | transfer | (address, i128) |
        | mint | (address, i128) |
        """,
    )

    result = check_events.check(rust_path=rust, docs_path=docs)
    assert result.duplicates == []
    assert result.ok


def test_duplicate_documentation_rows_are_reported(tmp_path):
    rust = _write(
        tmp_path / "events.rs",
        """
        pub fn emit_transfer() {
            env.events().publish((symbol_short!("transfer"),), (from, amount));
        }
        """,
    )
    docs = _write(
        tmp_path / "EVENTS.md",
        """
        | Topic | Payload |
        | --- | --- |
        | transfer | (address, i128) |
        | transfer | (address, i128) |
        """,
    )

    result = check_events.check(rust_path=rust, docs_path=docs)
    assert not result.ok
    assert any("transfer" in d.message for d in result.duplicates)
    # Duplicate must be reported with a source location (line number).
    assert all(d.line is not None for d in result.duplicates)


def test_duplicate_discriminator_definitions_are_reported(tmp_path):
    rust = _write(
        tmp_path / "events.rs",
        """
        pub fn emit_transfer() {
            env.events().publish((symbol_short!("transfer"),), (from, amount));
        }

        pub fn emit_transfer_again() {
            env.events().publish((symbol_short!("transfer"),), (from, amount));
        }
        """,
    )
    docs = _write(
        tmp_path / "EVENTS.md",
        """
        | Topic | Payload |
        | --- | --- |
        | transfer | (address, i128) |
        """,
    )

    result = check_events.check(rust_path=rust, docs_path=docs)
    assert not result.ok
    assert any("transfer" in d.message for d in result.duplicates)
    assert all(d.line is not None for d in result.duplicates)


def test_same_interface_name_across_contracts_passes(tmp_path):
    contract_a = _write(
        tmp_path / "contract_a.rs",
        """
        pub fn init(env: Env, admin: Address) {
            env.storage().instance().set(&symbol_short!("admin"), &admin);
        }
        """,
    )
    docs_a = _write(
        tmp_path / "CONTRACT_A.md",
        """
        ### Functions

        | Function | Arguments | Returns |
        | --- | --- | --- |
        | init | (address) | () |
        """,
    )
    contract_b = _write(
        tmp_path / "contract_b.rs",
        """
        pub fn init(env: Env, admin: Address, fee: i128) {
            env.storage().instance().set(&symbol_short!("admin"), &admin);
            env.storage().instance().set(&symbol_short!("fee"), &fee);
        }
        """,
    )
    docs_b = _write(
        tmp_path / "CONTRACT_B.md",
        """
        ### Functions

        | Function | Arguments | Returns |
        | --- | --- | --- |
        | init | (address, i128) | () |
        """,
    )

    result_a = check_events.check(rust_path=contract_a, docs_path=docs_a)
    result_b = check_events.check(rust_path=contract_b, docs_path=docs_b)
    assert result_a.duplicates == []
    assert result_a.ok
    assert result_b.duplicates == []
    assert result_b.ok


def test_duplicate_init_within_one_contract_is_reported(tmp_path):
    rust = _write(
        tmp_path / "contract.rs",
        """
        pub fn init(env: Env, admin: Address) {
            env.storage().instance().set(&symbol_short!("admin"), &admin);
        }

        pub fn init_again(env: Env, admin: Address) {
            env.storage().instance().set(&symbol_short!("admin"), &admin);
        }
        """,
    )
    docs = _write(
        tmp_path / "CONTRACT.md",
        """
        ### Functions

        | Function | Arguments | Returns |
        | --- | --- | --- |
        | init | (address) | () |
        """,
    )

    result = check_events.check(rust_path=rust, docs_path=docs)
    assert not result.ok
    assert any("init" in d.message for d in result.duplicates)
    assert all(d.line is not None for d in result.duplicates)


def test_functions_table_detects_changed_argument(tmp_path):
    rust = _write(
        tmp_path / "contract.rs",
        """
        pub fn init(env: Env, admin: Address) {
            env.storage().instance().set(&symbol_short!("admin"), &admin);
        }

        pub fn transfer(env: Env, to: Address, amount: i128) {
            env.storage().instance().set(&symbol_short!("to"), &to);
        }
        """,
    )
    docs = _write(
        tmp_path / "CONTRACT.md",
        """
        ### Functions

        | Function | Arguments | Returns |
        | --- | --- | --- |
        | init | (address) | () |
        | transfer | (address, u64) | () |
        """,
    )

    result = check_events.check(rust_path=rust, docs_path=docs)
    assert not result.ok
    assert any("transfer" in d.message for d in result.duplicates)
    assert not any("init" in d.message for d in result.duplicates)
