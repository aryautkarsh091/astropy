# Summary of Changes to Support Duck Arrays in `Quantity.__array_ufunc__`

## Problem
When using duck array types (e.g., classes inheriting from `np.lib.mixins.NDArrayOperatorsMixin`) with astropy `Quantity` objects, operations like `(1 * u.m) + DuckArray(1 * u.mm)` would raise a `ValueError` instead of returning `NotImplemented`. This prevented the duck array's reflected operators from being called, breaking interoperability.

## Root Cause
In `Quantity.__array_ufunc__()`, when converters are applied to inputs (line 670), the converter function calls `_condition_arg()` which validates that inputs are compatible types (ndarray, float, int, complex, np.void). Duck array types are not in this list, causing a `ValueError` to be raised.

According to NumPy's array protocol (NEP 18), `__array_ufunc__` should return `NotImplemented` when it cannot handle an operation, allowing Python to try reflected operators on other operands.

## Solution
Modified `Quantity.__array_ufunc__()` to catch `ValueError` and `TypeError` exceptions when applying converters and return `NotImplemented` in these cases. This allows duck array types to handle the operation through their own `__array_ufunc__` implementation.

## Changes Made

### 1. Modified `astropy/units/quantity.py`
- Changed the converter application loop (lines 666-670) to wrap converter calls in a try-except block
- Returns `NotImplemented` when `ValueError` or `TypeError` is raised during conversion
- Added explanatory comment

### 2. Added test in `astropy/units/tests/test_quantity_ufuncs.py`
- Added `TestDuckArrayInteroperability` class with 4 test cases
- Tests verify that duck arrays work as both left and right operands
- Tests verify that both same and different (but compatible) units work correctly

## Behavior
- **Before**: `(1 * u.m) + DuckArray(1 * u.mm)` raised `ValueError`
- **After**: `(1 * u.m) + DuckArray(1 * u.mm)` returns `NotImplemented`, allowing `DuckArray.__radd__` to handle it

## Compatibility
This change is backward compatible:
- Existing Quantity operations continue to work as before
- Only affects cases where conversion fails (previously would have raised an error anyway)
- Follows NumPy's documented protocol for `__array_ufunc__`
- Consistent with similar patterns already in the codebase (e.g., `__eq__`, `__ne__`, `__mul__`, `__truediv__`)
