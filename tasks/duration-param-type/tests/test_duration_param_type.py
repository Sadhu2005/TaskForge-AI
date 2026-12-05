"""Adversarial feature tests for DurationParamType and DURATION."""

from __future__ import annotations

from datetime import timedelta

import pytest

import click
from click.testing import CliRunner


def test_duration_single_and_compound_units() -> None:
    pt = click.DURATION
    assert isinstance(pt, click.DurationParamType)
    assert pt.name == "duration"
    assert pt.convert("500ms", None, None) == timedelta(milliseconds=500)
    assert pt.convert(" 30s ", None, None) == timedelta(seconds=30)
    assert pt.convert("1h30m", None, None) == timedelta(hours=1, minutes=30)
    assert pt.convert("2D4H15M10S", None, None) == timedelta(days=2, hours=4, minutes=15, seconds=10)
    assert pt.convert("1.5h", None, None) == timedelta(minutes=90)


def test_duration_timedelta_passthrough_and_allow_zero() -> None:
    pt_default = click.DurationParamType()
    assert pt_default.allow_zero is False
    with pytest.raises(click.BadParameter):
        pt_default.convert("0s", None, None)

    pt_no_zero = click.DurationParamType(allow_zero=False)
    assert pt_no_zero.convert(timedelta(seconds=12), None, None) == timedelta(seconds=12)
    with pytest.raises(click.BadParameter):
        pt_no_zero.convert("0s", None, None)
    with pytest.raises(click.BadParameter):
        pt_no_zero.convert(timedelta(0), None, None)

    pt_zero = click.DurationParamType(allow_zero=True)
    assert pt_zero.convert("0s", None, None) == timedelta(0)
    assert pt_zero.convert(timedelta(0), None, None) == timedelta(0)


def test_duration_min_max_bounds_and_constructor_validation() -> None:
    with pytest.raises(ValueError):
        click.DurationParamType(min=timedelta(seconds=10), max=timedelta(seconds=5))

    min_only = click.DurationParamType(min=timedelta(seconds=5))
    assert min_only.convert("5s", None, None) == timedelta(seconds=5)
    with pytest.raises(click.BadParameter):
        min_only.convert("4s", None, None)

    max_only = click.DurationParamType(max=timedelta(seconds=10))
    assert max_only.convert("10s", None, None) == timedelta(seconds=10)
    with pytest.raises(click.BadParameter):
        max_only.convert("11s", None, None)

    bounded = click.DurationParamType(min=timedelta(seconds=5), max=timedelta(minutes=2))
    assert bounded.convert("5s", None, None) == timedelta(seconds=5)
    assert bounded.convert("2m", None, None) == timedelta(minutes=2)

    with pytest.raises(click.BadParameter):
        bounded.convert("4s", None, None)
    with pytest.raises(click.BadParameter):
        bounded.convert("121s", None, None)


def test_duration_rejects_malformed_duplicates_and_negative_values() -> None:
    pt = click.DurationParamType(allow_zero=True)
    for bad in ("", "   ", "-5s", "1h2h", "10w", "abc", "5s garbage", 123, timedelta(seconds=-1)):
        with pytest.raises(click.BadParameter):
            pt.convert(bad, None, None)


def test_duration_metavar_info_dict_and_cli_runner() -> None:
    pt = click.DurationParamType(min=timedelta(seconds=1), max=timedelta(seconds=60), allow_zero=False)
    info = pt.to_info_dict()
    assert info["name"] == "duration"
    assert info["min"] == 1.0
    assert info["max"] == 60.0
    assert info["allow_zero"] is False

    @click.command()
    @click.option("--timeout", type=pt, required=True)
    def run(timeout: timedelta) -> None:
        click.echo(f"seconds={int(timeout.total_seconds())}")

    runner = CliRunner()
    help_res = runner.invoke(run, ["--help"])
    assert "DURATION" in help_res.output

    ok_res = runner.invoke(run, ["--timeout", "45s"])
    assert ok_res.exit_code == 0
    assert ok_res.output.strip() == "seconds=45"

    bad_res = runner.invoke(run, ["--timeout", "2m"])
    assert bad_res.exit_code == 2
