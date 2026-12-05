"""Adversarial feature tests for export_command_schema and Command.export_schema."""

from __future__ import annotations

import json

import click


def test_export_command_schema_single_command_and_json_roundtrip() -> None:
    @click.command(help="Greet a user.", deprecated=True)
    @click.option("--count", "-c", type=int, default=2, envvar="GREET_COUNT", help="Repeat count.")
    @click.option("--verbose", is_flag=True, help="Verbose output.")
    @click.option("--secret", hidden=True, default=lambda: "dyn")
    @click.argument("name")
    def greet(count: int, verbose: bool, secret: str, name: str) -> None:
        pass

    schema = click.export_command_schema(greet)
    assert schema["schema_version"] == "1.0"
    assert schema["name"] == "greet"
    assert schema["kind"] == "command"
    assert schema["help"] == "Greet a user."
    assert schema["deprecated"] is True
    assert schema["hidden"] is False

    by_name = {p["name"]: p for p in schema["parameters"]}
    assert "secret" not in by_name
    assert by_name["count"]["kind"] == "option"
    assert by_name["count"]["opts"] == ["--count", "-c"]
    assert by_name["count"]["type_name"] == "integer"
    assert by_name["count"]["default"] == 2
    assert by_name["count"]["envvar"] == "GREET_COUNT"
    assert by_name["verbose"]["is_flag"] is True
    assert by_name["name"]["kind"] == "argument"
    assert by_name["name"]["required"] is True

    raw_json = greet.export_schema(as_json=True)
    assert isinstance(raw_json, str)
    assert json.loads(raw_json) == schema


def test_export_command_schema_include_hidden_and_callable_default_sanitization() -> None:
    @click.command()
    @click.option("--token", hidden=True, default=lambda: "generated", envvar=["TOK_A", "TOK_B"])
    @click.option("--obj", default=object())
    def auth(token: str, obj: object) -> None:
        pass

    hidden_schema = auth.export_schema(include_hidden=True, prog_name="custom-auth")
    assert hidden_schema["name"] == "custom-auth"
    by_name = {p["name"]: p for p in hidden_schema["parameters"]}
    assert "token" in by_name
    assert by_name["token"]["hidden"] is True
    assert by_name["token"]["default"] is None
    assert by_name["token"]["envvar"] == ["TOK_A", "TOK_B"]
    assert isinstance(by_name["obj"]["default"], str)
    # Entire output must be JSON-serializable without errors
    assert json.loads(json.dumps(hidden_schema)) == hidden_schema


def test_export_command_schema_group_recursive_and_hidden_subcommands() -> None:
    @click.group(chain=True)
    def root() -> None:
        """Root CLI."""

    @root.command()
    def alpha() -> None:
        """Alpha command."""

    @root.command(hidden=True)
    def internal() -> None:
        """Hidden internal command."""

    visible = root.export_schema()
    assert visible["kind"] == "group"
    assert visible["chain"] is True
    assert list(visible["subcommands"].keys()) == ["alpha"]
    assert visible["subcommands"]["alpha"]["kind"] == "command"

    full = root.export_schema(include_hidden=True)
    assert list(full["subcommands"].keys()) == ["alpha", "internal"]
    assert full["subcommands"]["internal"]["hidden"] is True
