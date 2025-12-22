# Fix for quantity_input Decorator with -> None Return Annotation

## Issue
The `@u.quantity_input` decorator was failing when used on constructors (or any function) with a type-hinted return value of `-> None`. This resulted in an `AttributeError: 'NoneType' object has no attribute 'to'`.

## Root Cause
In `astropy/units/decorators.py`, the decorator's wrapper function (lines 223-230) was attempting to convert the return value to the specified unit annotation without checking if the annotation was `None`. When a function has `-> None` as the return annotation (common for `__init__` methods), the decorator would try to call `None.to(None)`, which fails because `None` has no `to` method.

## Solution
Added a check to handle the case where the return annotation is `None`. Before attempting to convert the return value using `.to()`, we now check if `wrapped_signature.return_annotation is None`, and if so, simply return the value as-is without attempting unit conversion.

## Changes Made

### File: `astropy/units/decorators.py`
- **Lines 223-230**: Added a check for `None` return annotation
  - If the return annotation is `None`, return the value without calling `.to()`
  - This preserves backward compatibility while fixing the bug

### File: `astropy/units/tests/py3_test_quantity_annotations.py`
- **Lines 290-302**: Added new test `test_return_annotation_none()`
  - Tests that `@u.quantity_input` works with `__init__` methods that have `-> None` annotation
  - Ensures the decorator doesn't raise an `AttributeError`

## Test Coverage
The fix has been tested with:
1. Basic `__init__` methods with `-> None` annotation
2. Regular functions with `-> None` annotation
3. Functions with explicit `return None` statements
4. Functions with implicit `None` returns (no return statement)
5. Unit conversion for non-None return annotations (regression test)
6. Multiple parameters with `-> None`
7. Optional parameters with `-> None`

## Backward Compatibility
This change is fully backward compatible:
- Functions without return annotations continue to work as before
- Functions with unit conversion return annotations (e.g., `-> u.deg`) continue to work as before
- The only new behavior is properly handling `-> None` annotations, which previously caused an error

## Example Usage
```python
import astropy.units as u

class PoC(object):
    @u.quantity_input
    def __init__(self, voltage: u.V) -> None:
        self.voltage = voltage

# This now works without raising AttributeError
poc = PoC(1.*u.V)
```
