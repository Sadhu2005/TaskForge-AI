# Feature: Context Parameter Provenance Audit and Structured Exception Diagnostics

## Context
- **Repository:** `pallets/click`
- **Base Commit:** `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1` (release `8.5.1`)
- **Variation Axis:** axis_5_context_error_recovery
- **Current Behaviour:** Click's Context records per-parameter ParameterSource values internally, and ClickException subclasses format human-readable CLI messages in src/click/exceptions.py, but Click lacks a high-level provenance audit report on Context and a structured diagnostic serializer on ClickException.

## Objective
Add opt-in Context.parameter_provenance() and Context.explicit_params() methods in src/click/core.py together with ClickException.to_diagnostic_dict() (and specialized overrides on UsageError, BadParameter, NoSuchOption, and NoSuchCommand) in src/click/exceptions.py for deterministic parameter auditing and machine-readable error diagnostics.

## Public API & Requirements
- Add Context.parameter_provenance(self, *, include_unset: bool = False) -> dict[str, dict[str, Any]] in src/click/core.py returning a sorted-key dict over declared parameters on self.command (excluding auto help option if not in self.params and source is None).
- Each entry in parameter_provenance() contains: 'value' (self.params.get(name)), 'source' (lowercase ParameterSource.name such as 'commandline', 'environment', 'default', 'default_map', 'prompt', or 'unset' when source is None), 'is_explicit' (True iff source in COMMANDLINE, ENVIRONMENT, PROMPT), and 'is_default' (True iff source in DEFAULT, DEFAULT_MAP).
- When include_unset is False (default), omit parameters whose get_parameter_source(name) is None. When include_unset is True, include them with source='unset', is_explicit=False, is_default=False.
- Add Context.explicit_params(self) -> dict[str, Any] returning {name: self.params[name]} sorted by key for ONLY parameters where is_explicit is True (COMMANDLINE, ENVIRONMENT, PROMPT).
- Add ClickException.to_diagnostic_dict(self) -> dict[str, Any] returning {'error_type': type(self).__name__, 'exit_code': self.exit_code, 'message': self.message, 'formatted_message': self.format_message()}.
- Override to_diagnostic_dict() on UsageError to add 'command_path' (self.ctx.command_path if self.ctx else None).
- Override to_diagnostic_dict() on BadParameter to add 'param_name' (self.param.name if self.param else None) and 'param_hint' (_join_param_hints(self.param_hint) if self.param_hint is not None else (self.param.get_error_hint(self.ctx) if self.param else None)).
- Override to_diagnostic_dict() on NoSuchOption to add 'option_name' and 'possibilities' (list(self.possibilities) if self.possibilities else []), and on NoSuchCommand to add 'command_name' and 'possibilities' (list(self.possibilities) if self.possibilities else []).
- Do not alter ClickException.show(), UsageError.show(), or __str__() output.

## Constraints
- The change must be **strictly additive**: do not break or alter existing default Click behavior.
- Use only Python standard library and existing `pallets/click` dependencies.
- Do not introduce external network calls, external binaries, or credential dependencies.
- All existing repository tests must continue to pass without modification.

## Examples
```python
@click.command()
@click.option('--host', default='localhost')
@click.option('--port', type=int, default=8080)
@click.pass_context
def serve(ctx, host, port):
    prov = ctx.parameter_provenance()
    assert prov['host']['source'] == 'default'
    assert prov['port']['is_explicit'] is True
    assert ctx.explicit_params() == {'port': 9000}
```

## Verification Guidance
Run the existing suite and targeted unit tests for the new behavior using `pytest` from `/repo`.

## Definition of Done
- Every requirement and edge case above is implemented cleanly and exported in the documented public API.
- All new feature behaviors pass unit verification and all existing `pallets/click` tests continue to pass.
