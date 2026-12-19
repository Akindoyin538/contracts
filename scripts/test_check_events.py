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


def test_generic_parameter_types_with_commas_are_preserved(tmp_path):
    """Issue #308: commas inside nested generic types must not split arguments."""
    rust = _write(
        tmp_path / "lib.rs",
        """
        #[contractimpl]
        impl Contract {
            pub fn check_leases(
                env: Env,
                leases: soroban_sdk::Vec<(String, Address)>,
            ) {
            }

            pub fn check_subscriptions(
                env: Env,
                subscriptions: soroban_sdk::Vec<(String, Address)>,
            ) {
            }
        }
        """,
    )

    functions = check_events.parse_functions(rust)
    by_name = {fn.name: fn for fn in functions}

    assert "check_leases" in by_name
    assert "check_subscriptions" in by_name

    leases_args = by_name["check_leases"].args
    assert len(leases_args) == 2
    assert leases_args[1].strip() == "leases: soroban_sdk::Vec<(String, Address)>"

    subs_args = by_name["check_subscriptions"].args
    assert len(subs_args) == 2
    assert subs_args[1].strip() == "subscriptions: soroban_sdk::Vec<(String, Address)>"


def test_tuple_types_in_argument_lists_are_parsed(tmp_path):
    """Issue #309: a ')' closing a tuple must not terminate the signature."""
    rust = _write(
        tmp_path / "lib.rs",
        """
        #[contractimpl]
        impl Contract {
            pub fn check_subscriptions(
                env: Env,
                subscriptions: Vec<(String, Address)>,
                limit: u32,
            ) {
            }
        }
        """,
    )

    functions = check_events.parse_functions(rust)
    by_name = {fn.name: fn for fn in functions}

    assert "check_subscriptions" in by_name
    args = by_name["check_subscriptions"].args
    assert len(args) == 3
    assert args[1].strip() == "subscriptions: Vec<(String, Address)>"
    assert args[2].strip() == "limit: u32"


def test_non_contract_public_helpers_are_excluded(tmp_path):
    """Issue #310: only methods exported by #[contractimpl] are compared."""
    rust = _write(
        tmp_path / "lib.rs",
        """
        #[contractimpl]
        impl Contract {
            pub fn check_leases(env: Env, leases: Vec<(String, Address)>) {
            }
        }

        impl Contract {
            pub fn helper_not_exported(env: Env, value: u32) {
            }
        }

        pub fn free_helper(value: u32) {
        }
        """,
    )

    functions = check_events.parse_functions(rust)
    names = {fn.name for fn in functions}

    assert "check_leases" in names
    assert "helper_not_exported" not in names
    assert "free_helper" not in names


def test_event_field_type_with_comma_is_preserved(tmp_path):
    """Issue #311: a single data field with a comma-bearing nested type is kept whole."""
    rust = _write(
        tmp_path / "events.rs",
        """
        pub fn emit_transfer() {
            env.events().publish(
                (symbol_short!("transfer"),),
                (pair: (String, Address)),
            );
        }
        """,
    )
    docs = _write(
        tmp_path / "EVENTS.md",
        """
        | Topic | Payload |
        | --- | --- |
        | transfer | (pair: (String, Address)) |
        """,
    )

    result = check_events.check(rust_path=rust, docs_path=docs)
    assert result.ok
    assert result.duplicates == []
