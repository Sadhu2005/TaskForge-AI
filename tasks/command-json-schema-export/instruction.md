# Feature: Structured Machine-Readable CLI Schema Export

## Context
- **Repository:** `pallets/click`
- **Base Commit:** `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1` (release `8.5.1`)
- **Variation Axis:** axis_4_introspection_formatting
- **Current Behaviour:** Click provides text help formatting in src/click/formatting.py and internal Python object dictionaries via Command.to_info_dict(), which can contain non-JSON-serializable callables or Sentinels and does not offer visibility filtering or a standardized JSON schema export.

## Objective
Implement click.export_command_schema(command, *, prog_name=None, include_hidden=False, as_json=False) in src/click/formatting.py (re-exported at top-level click) and convenience method Command.export_schema(...) returning a deterministic, strictly JSON-serializable schema representation of any Command or Group tree.

## Public API & Requirements
- Add export_command_schema(command: Command, *, prog_name: str | None = None, include_hidden: bool = False, as_json: bool = False) -> dict[str, Any] | str in src/click/formatting.py and export it from src/click/__init__.py.
- Add Command.export_schema(self, *, prog_name: str | None = None, include_hidden: bool = False, as_json: bool = False) -> dict[str, Any] | str in src/click/core.py delegating to export_command_schema.
- Top-level schema dict keys: 'schema_version' (literal '1.0'), 'name' (prog_name or command.name or ''), 'kind' ('group' if isinstance(command, Group) else 'command'), 'help' (command.help or ''), 'deprecated' (command.deprecated), 'hidden' (bool(command.hidden)), 'parameters' (list of parameter dicts in declaration order).
- Each parameter dict contains: 'name' (param.name), 'kind' (param.param_type_name: 'option' or 'argument'), 'opts' (list[str]), 'secondary_opts' (list[str]), 'type_name' (param.type.name), 'required' (bool), 'multiple' (bool), 'is_flag' (bool, False for Argument), 'default' (JSON-safe value: None for UNSET or callable defaults, primitives/lists/dicts preserved, other objects stringified via str()), 'envvar' (None, str, or list[str]), 'help' (str or ''), 'hidden' (bool, False for Argument).
- When include_hidden is False (the default), exclude any parameter where hidden is True and exclude any subcommand where hidden is True. When include_hidden is True, include hidden parameters and hidden subcommands.
- For click.Group instances, also include keys 'chain' (bool(command.chain)) and 'subcommands' (dict mapping sorted subcommand name -> recursive schema dict, using the same include_hidden setting).
- When as_json is True, return a deterministic JSON string produced by json.dumps(schema, indent=2, sort_keys=True). When as_json is False, return the Python dict (which must always be directly serializable by json.dumps).
- Must not modify default Command.format_help() or Command.to_info_dict() behavior.

## Constraints
- The change must be **strictly additive**: do not break or alter existing default Click behavior.
- Use only Python standard library and existing `pallets/click` dependencies.
- Do not introduce external network calls, external binaries, or credential dependencies.
- All existing repository tests must continue to pass without modification.

## Examples
```python
@click.group()
def cli(): pass

@cli.command()
@click.option('--count', type=int, default=1, help='Number of items.')
def run(count): pass

schema = cli.export_schema()
assert schema['schema_version'] == '1.0'
assert schema['kind'] == 'group'
assert 'run' in schema['subcommands']
```

## Verification Guidance
Run the existing suite and targeted unit tests for the new behavior using `pytest` from `/repo`.

## Definition of Done
- Every requirement and edge case above is implemented cleanly and exported in the documented public API.
- All new feature behaviors pass unit verification and all existing `pallets/click` tests continue to pass.
