# Feature: Opt-In Subcommand Aliases and Alias Resolution on Group

## Context
- **Repository:** `pallets/click`
- **Base Commit:** `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1` (release `8.5.1`)
- **Variation Axis:** axis_3_dispatch_lifecycle
- **Current Behaviour:** click.Group in src/click/core.py maps subcommand names in self.commands and resolves them via get_command() and resolve_command(), but has no built-in support for registering and dispatching subcommand aliases.

## Objective
Add opt-in subcommand alias registration, resolution, introspection, and help-text annotation to click.Group while preserving default command listing and dispatch behavior when no aliases are configured.

## Public API & Requirements
- Initialize self._aliases: dict[str, str] = {} on Group.__init__ mapping alias_name -> canonical_command_name.
- Extend Group.add_command(self, cmd: Command, name: str | None = None, *, aliases: Sequence[str] | None = None) -> None so callers can register aliases alongside a subcommand.
- Update Group.command(...) and Group.group(...) decorators to accept optional aliases=... keyword argument, pop it before constructing the Command/Group, and forward it to self.add_command(cmd, aliases=aliases).
- Add Group.add_command_alias(self, alias: str, target: str) -> None. Validate and raise ValueError if: (a) alias is empty or whitespace-only, (b) target is not a registered command in self.commands, (c) alias == target, (d) alias collides with an existing canonical command name in self.commands, or (e) alias is already registered for a different target command (re-registering the identical alias->target pair is idempotent).
- Add Group.resolve_alias(self, cmd_name: str) -> str returning the canonical command name if cmd_name is a registered alias, otherwise returning cmd_name unchanged.
- Add Group.get_command_aliases(self, cmd_name: str) -> list[str] returning a sorted list of all aliases currently pointing to canonical command cmd_name.
- Update Group.get_command(self, ctx: Context, cmd_name: str) -> Command | None to check self.commands first and fall back to resolving self._aliases.get(cmd_name).
- Update Group.resolve_command(self, ctx: Context, args: list[str]) so that when a command is invoked via an alias, the returned resolved command name is the canonical command name (so ctx.info_name reflects the canonical command), and NoSuchCommand possibilities include both canonical commands and registered aliases.
- Keep Group.list_commands(ctx) returning ONLY canonical command names. In Group.format_commands(ctx, formatter), append ' (aliases: a, b)' to the command's help text ONLY when get_command_aliases(subcommand) is non-empty, leaving existing help output completely unchanged when no aliases exist.

## Constraints
- The change must be **strictly additive**: do not break or alter existing default Click behavior.
- Use only Python standard library and existing `pallets/click` dependencies.
- Do not introduce external network calls, external binaries, or credential dependencies.
- All existing repository tests must continue to pass without modification.

## Examples
```python
@click.group()
def cli(): pass

@cli.command(aliases=['rm', 'del'])
def remove():
    click.echo('removed')

assert cli.resolve_alias('rm') == 'remove'
assert cli.get_command_aliases('remove') == ['del', 'rm']
```

## Verification Guidance
Run the existing suite and targeted unit tests for the new behavior using `pytest` from `/repo`.

## Definition of Done
- Every requirement and edge case above is implemented cleanly and exported in the documented public API.
- All new feature behaviors pass unit verification and all existing `pallets/click` tests continue to pass.
