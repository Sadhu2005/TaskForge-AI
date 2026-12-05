# Feature: Declarative Option Mutual Exclusion and Requirement Rules

## Context
- **Repository:** `pallets/click`
- **Base Commit:** `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1` (release `8.5.1`)
- **Variation Axis:** axis_2_option_constraints
- **Current Behaviour:** Click's Option and Command classes in src/click/core.py track where each parameter value came from via Context.get_parameter_source(name) (ParameterSource enum), but do not provide a declarative mechanism to declare mutually exclusive options or options that require companion options.

## Objective
Add strictly opt-in conflicts_with and requires_options parameters to click.Option (accessible via @click.option) and a Command.validate_option_constraints(ctx) method invoked automatically at the end of Command.parse_args() that enforces mutual exclusion and dependency rules exclusively on explicitly provided options.

## Public API & Requirements
- Extend Option.__init__ in src/click/core.py with two optional keyword arguments: conflicts_with: Sequence[str] | None = None and requires_options: Sequence[str] | None = None, defaulting to None (normalized internally to immutable tuple[str, ...]).
- An option reference in conflicts_with or requires_options is normalized via lstrip('-').replace('-', '_') and may match either the target option's Python parameter name OR any of its declared option flags (e.g., '--yaml' resolves to parameter 'as_yaml'). Raise ValueError in Option.__init__ if an option lists its own parameter name in conflicts_with or requires_options, or lists the same name in both conflicts_with and requires_options.
- Store normalized tuples on self.conflicts_with and self.requires_options. In Option.to_info_dict(), include 'conflicts_with' and 'requires_options' keys ONLY when non-empty so existing Option.to_info_dict() output remains 100% unchanged when unused.
- Add Command.validate_option_constraints(self, ctx: Context) -> None and call it at the end of Command.parse_args(ctx, args) unless ctx.resilient_parsing is True.
- An option is considered explicitly provided iff ctx.get_parameter_source(name) is in (ParameterSource.COMMANDLINE, ParameterSource.ENVIRONMENT, ParameterSource.PROMPT). Values sourced from ParameterSource.DEFAULT, ParameterSource.DEFAULT_MAP, or None are NOT explicit.
- If a declared conflicts_with or requires_options entry names a parameter that does not exist on the command, raise ValueError naming the unknown parameter.
- If an option with conflicts_with is explicitly provided AND any target option in its conflicts_with tuple is also explicitly provided, raise click.UsageError(message, ctx=ctx) naming both options (using their primary CLI flag or parameter name).
- If an option with requires_options is explicitly provided AND any target option in its requires_options tuple is NOT explicitly provided, raise click.UsageError(message, ctx=ctx) naming both options.

## Constraints
- The change must be **strictly additive**: do not break or alter existing default Click behavior.
- Use only Python standard library and existing `pallets/click` dependencies.
- Do not introduce external network calls, external binaries, or credential dependencies.
- All existing repository tests must continue to pass without modification.

## Examples
```python
@click.command()
@click.option('--json', 'as_json', is_flag=True, conflicts_with=['as_yaml'])
@click.option('--yaml', 'as_yaml', is_flag=True)
def export(as_json, as_yaml):
    click.echo(f'{as_json}:{as_yaml}')
```

```python
@click.command()
@click.option('--tls-cert', requires_options=['tls_key'])
@click.option('--tls-key', default='default.key')
def serve(tls_cert, tls_key):
    click.echo(f'{tls_cert}:{tls_key}')
```

## Verification Guidance
Run the existing suite and targeted unit tests for the new behavior using `pytest` from `/repo`.

## Definition of Done
- Every requirement and edge case above is implemented cleanly and exported in the documented public API.
- All new feature behaviors pass unit verification and all existing `pallets/click` tests continue to pass.
