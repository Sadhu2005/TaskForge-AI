"""Adversarial feature tests for click.Group subcommand aliases."""

from __future__ import annotations

import pytest

import click
from click.testing import CliRunner


def test_group_command_decorator_aliases_dispatch_and_canonical_info_name() -> None:
    @click.group()
    def cli() -> None:
        pass

    @cli.command(aliases=["rm", "del"])
    @click.pass_context
    def remove(ctx: click.Context) -> None:
        click.echo(f"ran:{ctx.info_name}")

    assert cli.resolve_alias("rm") == "remove"
    assert cli.resolve_alias("del") == "remove"
    assert cli.resolve_alias("unknown") == "unknown"
    assert cli.get_command_aliases("remove") == ["del", "rm"]

    runner = CliRunner()
    for token in ("remove", "rm", "del"):
        res = runner.invoke(cli, [token])
        assert res.exit_code == 0
        assert res.output.strip() == "ran:remove"

    with click.Context(cli) as ctx:
        assert cli.list_commands(ctx) == ["remove"]


def test_group_add_command_and_nested_group_aliases() -> None:
    @click.group()
    def root() -> None:
        pass

    @root.group(aliases=["cfg"])
    def config() -> None:
        pass

    @click.command(name="show")
    def show_cmd() -> None:
        click.echo("shown")

    config.add_command(show_cmd, aliases=["ls"])
    runner = CliRunner()
    res = runner.invoke(root, ["cfg", "ls"])
    assert res.exit_code == 0
    assert res.output.strip() == "shown"


def test_group_alias_validation_rejects_invalid_and_conflicting_aliases() -> None:
    @click.group()
    def cli() -> None:
        pass

    @cli.command()
    def build() -> None:
        pass

    @cli.command()
    def test() -> None:
        pass

    with pytest.raises(ValueError):
        cli.add_command_alias("", "build")
    with pytest.raises(ValueError):
        cli.add_command_alias("   ", "build")
    with pytest.raises(ValueError):
        cli.add_command_alias("b", "missing")
    with pytest.raises(ValueError):
        cli.add_command_alias("build", "build")
    with pytest.raises(ValueError):
        cli.add_command_alias("test", "build")

    cli.add_command_alias("b", "build")
    # Idempotent re-registration for same target succeeds
    cli.add_command_alias("b", "build")
    # Re-registering for a different target fails
    with pytest.raises(ValueError):
        cli.add_command_alias("b", "test")


def test_group_help_displays_aliases_and_suggestions_include_aliases() -> None:
    @click.group()
    def cli() -> None:
        pass

    @cli.command(aliases=["dep"])
    def deploy() -> None:
        """Deploy the service."""

    @cli.command()
    def status() -> None:
        """Check status."""

    runner = CliRunner()
    help_res = runner.invoke(cli, ["--help"])
    assert help_res.exit_code == 0
    assert "(aliases: dep)" in help_res.output
    assert "status" in help_res.output
    assert "status" in help_res.output and "aliases:" not in [
        line for line in help_res.output.splitlines() if "status" in line
    ][0]

    typo_res = runner.invoke(cli, ["depl"])
    assert typo_res.exit_code == 2
    assert "deploy" in typo_res.output or "dep" in typo_res.output
