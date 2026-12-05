"""Adversarial feature tests for Context.parameter_provenance, explicit_params, and to_diagnostic_dict."""

from __future__ import annotations

import json

import click
from click.testing import CliRunner


def test_context_parameter_provenance_and_explicit_params_sources() -> None:
    captured: dict[str, object] = {}

    @click.command()
    @click.option("--host", default="localhost")
    @click.option("--port", type=int, default=8080, envvar="APP_PORT")
    @click.option("--workers", type=int, default=2)
    @click.option("--tag", type=str)
    @click.pass_context
    def serve(ctx: click.Context, host: str, port: int, workers: int, tag: str | None) -> None:
        captured["prov"] = ctx.parameter_provenance()
        captured["prov_all"] = ctx.parameter_provenance(include_unset=True)
        captured["explicit"] = ctx.explicit_params()

    runner = CliRunner()
    res = runner.invoke(
        serve,
        ["--workers", "4"],
        env={"APP_PORT": "9090"},
        default_map={"host": "127.0.0.1"},
    )
    assert res.exit_code == 0

    prov = captured["prov"]
    assert isinstance(prov, dict)
    assert prov["host"] == {
        "value": "127.0.0.1",
        "source": "default_map",
        "is_explicit": False,
        "is_default": True,
    }
    assert prov["port"] == {
        "value": 9090,
        "source": "environment",
        "is_explicit": True,
        "is_default": False,
    }
    assert prov["workers"] == {
        "value": 4,
        "source": "commandline",
        "is_explicit": True,
        "is_default": False,
    }
    assert captured["explicit"] == {"port": 9090, "workers": 4}


def test_context_parameter_provenance_include_unset_toggle() -> None:
    @click.command()
    @click.option("--alpha", default="a")
    @click.option("--beta")
    def cmd(alpha: str, beta: str | None) -> None:
        pass

    ctx = click.Context(cmd)
    ctx.set_parameter_source("alpha", click.ParameterSource.DEFAULT)
    ctx.params["alpha"] = "a"

    default_prov = ctx.parameter_provenance()
    assert list(default_prov.keys()) == ["alpha"]

    without_unset = ctx.parameter_provenance(include_unset=False)
    assert list(without_unset.keys()) == ["alpha"]

    with_unset = ctx.parameter_provenance(include_unset=True)
    assert set(with_unset.keys()) == {"alpha", "beta"}
    assert with_unset["beta"] == {
        "value": None,
        "source": "unset",
        "is_explicit": False,
        "is_default": False,
    }


def test_exception_to_diagnostic_dict_for_base_and_subclasses() -> None:
    base_err = click.ClickException("generic failure")
    base_diag = base_err.to_diagnostic_dict()
    assert base_diag == {
        "error_type": "ClickException",
        "exit_code": 1,
        "message": "generic failure",
        "formatted_message": "generic failure",
    }

    @click.group(name="app")
    def app() -> None:
        pass

    @app.command(name="run")
    @click.option("--count", type=int)
    def run(count: int | None) -> None:
        pass

    with click.Context(app, info_name="app") as root_ctx:
        with click.Context(run, info_name="run", parent=root_ctx) as sub_ctx:
            usage = click.UsageError("bad usage", ctx=sub_ctx)
            u_diag = usage.to_diagnostic_dict()
            assert u_diag["error_type"] == "UsageError"
            assert u_diag["exit_code"] == 2
            assert u_diag["command_path"] == "app run"

            param = run.params[0]
            bad_p = click.BadParameter("must be positive", ctx=sub_ctx, param=param)
            bp_diag = bad_p.to_diagnostic_dict()
            assert bp_diag["param_name"] == "count"
            assert "--count" in str(bp_diag["param_hint"])
            assert "must be positive" in bp_diag["formatted_message"]

            no_opt = click.NoSuchOption("--cont", possibilities=["--count"], ctx=sub_ctx)
            no_opt_diag = no_opt.to_diagnostic_dict()
            assert no_opt_diag["option_name"] == "--cont"
            assert no_opt_diag["possibilities"] == ["--count"]

            no_cmd = click.NoSuchCommand("rnu", possibilities=["run"], ctx=root_ctx)
            no_cmd_diag = no_cmd.to_diagnostic_dict()
            assert no_cmd_diag["command_name"] == "rnu"
            assert no_cmd_diag["possibilities"] == ["run"]
            assert no_cmd_diag["command_path"] == "app"

            # Verify full JSON serializability
            assert json.loads(json.dumps([base_diag, u_diag, bp_diag, no_opt_diag, no_cmd_diag]))
