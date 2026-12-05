# Feature: DurationParamType for Human-Readable Time Durations

## Context
- **Repository:** `pallets/click`
- **Base Commit:** `cf19179e8e2fd54c601378cec9e0d21bb12b6fb1` (release `8.5.1`)
- **Variation Axis:** axis_1_param_type
- **Current Behaviour:** Click provides built-in ParamType subclasses (such as IntRange, FloatRange, DateTime, and UUIDParameterType) in src/click/types.py and re-exports them from src/click/__init__.py, but has no built-in parameter type for parsing human-readable durations into datetime.timedelta objects.

## Objective
Implement an additive DurationParamType(ParamType[datetime.timedelta]) class and a default singleton instance DURATION in click.types (and re-exported from top-level click) that parses single and compound duration strings into datetime.timedelta objects with optional min/max bounds and zero-duration control.

## Public API & Requirements
- Define class DurationParamType(ParamType[timedelta]) in src/click/types.py with class attribute name = 'duration', and export both DurationParamType and singleton DURATION = DurationParamType() from src/click/types.py and src/click/__init__.py.
- Constructor signature: DurationParamType(self, min: timedelta | None = None, max: timedelta | None = None, allow_zero: bool = False). Raise ValueError during construction if both min and max are provided and min > max.
- Supported case-insensitive duration units in convert(value, param, ctx): 'ms' (milliseconds), 's' (seconds), 'm' (minutes), 'h' (hours), 'd' (days). Leading/trailing whitespace is stripped.
- Support single expressions ('30s', '500ms', '1.5h') and compound expressions with non-repeated units ('1h30m', '2d4h15m10s'). Reject duplicate units (e.g., '1h2h'), negative numbers, empty/whitespace-only strings, unknown units (e.g., '5w'), or non-string/non-timedelta values by calling self.fail(..., param, ctx) (raising click.BadParameter).
- If value is already a datetime.timedelta instance, validate it against the same allow_zero, min, and max rules and return it.
- If the parsed timedelta is negative, call self.fail(). If total_seconds() == 0 and allow_zero is False, call self.fail(); if allow_zero is True, allow timedelta(0).
- If min is set and parsed timedelta < min, call self.fail(). If max is set and parsed timedelta > max, call self.fail().
- Implement get_metavar(self, param, ctx) returning 'DURATION' and to_info_dict(self) extending super().to_info_dict() with min (float seconds or None), max (float seconds or None), and allow_zero (bool).

## Constraints
- The change must be **strictly additive**: do not break or alter existing default Click behavior.
- Use only Python standard library and existing `pallets/click` dependencies.
- Do not introduce external network calls, external binaries, or credential dependencies.
- All existing repository tests must continue to pass without modification.

## Examples
```python
import datetime, click
assert click.DURATION.convert('1h30m', None, None) == datetime.timedelta(hours=1, minutes=30)
assert click.DurationParamType(allow_zero=True).convert('0s', None, None) == datetime.timedelta(0)
```

```python
@click.command()
@click.option('--timeout', type=click.DurationParamType(min=datetime.timedelta(seconds=5), max=datetime.timedelta(minutes=10)))
def run(timeout):
    click.echo(int(timeout.total_seconds()))
```

## Verification Guidance
Run the existing suite and targeted unit tests for the new behavior using `pytest` from `/repo`.

## Definition of Done
- Every requirement and edge case above is implemented cleanly and exported in the documented public API.
- All new feature behaviors pass unit verification and all existing `pallets/click` tests continue to pass.
