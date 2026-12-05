"""Adversarial feature tests for Option conflicts_with and requires_options."""

from __future__ import annotations

import pytest

import click
from click.testing import CliRunner


def test_conflicts_with_rejects_both_explicit_but_allows_default() -> None:
    @click.command()
    @click.option("--json", "as_json", is_flag=True, conflicts_with=["--yaml"])
    @click.option("--yaml", "as_yaml", is_flag=True, default=False)
    def export(as_json: bool, as_yaml: bool) -> None:
        click.echo(f"json={as_json},yaml={as_yaml}")

    runner = CliRunner()
    ok_res = runner.invoke(export, ["--json"])
    assert ok_res.exit_code == 0
    assert ok_res.output.strip() == "json=True,yaml=False"

    conflict_res = runner.invoke(export, ["--json", "--yaml"])
    assert conflict_res.exit_code == 2
    assert "--json" in conflict_res.output and "--yaml" in conflict_res.output


def test_requires_options_enforces_explicit_companion_not_default() -> None:
    @click.command()
    @click.option("--tls-cert", requires_options=["--tls-key"])
    @click.option("--tls-key", default="fallback.key", envvar="APP_TLS_KEY")
    def serve(tls_cert: str | None, tls_key: str) -> None:
        click.echo(f"{tls_cert}:{tls_key}")

    runner = CliRunner()
    # Neither passed: defaults work cleanly
    base_res = runner.invoke(serve, [])
    assert base_res.exit_code == 0

    # Only --tls-cert passed: default on --tls-key does NOT satisfy requires_options
    missing_res = runner.invoke(serve, ["--tls-cert", "cert.pem"])
    assert missing_res.exit_code == 2
    assert "--tls-cert" in missing_res.output and "--tls-key" in missing_res.output

    # Both explicit via CLI passes
    cli_ok = runner.invoke(serve, ["--tls-cert", "cert.pem", "--tls-key", "key.pem"])
    assert cli_ok.exit_code == 0
    assert cli_ok.output.strip() == "cert.pem:key.pem"

    # Companion provided via environment variable counts as explicit
    env_ok = runner.invoke(serve, ["--tls-cert", "cert.pem"], env={"APP_TLS_KEY": "env.key"})
    assert env_ok.exit_code == 0
    assert env_ok.output.strip() == "cert.pem:env.key"


def test_constraint_constructor_validation_and_info_dict() -> None:
    with pytest.raises(ValueError):
        click.Option(["--foo"], conflicts_with=["foo"])

    with pytest.raises(ValueError):
        click.Option(["--foo"], requires_options=["--foo"])

    with pytest.raises(ValueError):
        click.Option(["--foo"], conflicts_with=["bar"], requires_options=["--bar"])

    plain = click.Option(["--plain"])
    assert "conflicts_with" not in plain.to_info_dict()
    assert "requires_options" not in plain.to_info_dict()

    constrained = click.Option(["--mode"], conflicts_with=["--raw"], requires_options=["--target"])
    info = constrained.to_info_dict()
    assert info["conflicts_with"] == ["raw"]
    assert info["requires_options"] == ["target"]


def test_unknown_target_option_raises_value_error() -> None:
    @click.command()
    @click.option("--alpha", conflicts_with=["nonexistent"])
    def cmd(alpha: str | None) -> None:
        click.echo(str(alpha))

    with click.Context(cmd) as ctx:
        with pytest.raises(ValueError, match="nonexistent"):
            cmd.validate_option_constraints(ctx)


def test_resilient_parsing_skips_constraint_errors() -> None:
    @click.command()
    @click.option("--a", is_flag=True, conflicts_with=["b"])
    @click.option("--b", is_flag=True)
    def cmd(a: bool, b: bool) -> None:
        pass

    ctx = cmd.make_context("cmd", ["--a", "--b"], resilient_parsing=True)
    assert ctx.params["a"] is True and ctx.params["b"] is True
