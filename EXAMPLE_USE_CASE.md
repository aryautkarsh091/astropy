# Example Use Case: Duck-Typed Quantity Classes

This example demonstrates how the fix enables external libraries to create Quantity-like classes that interoperate with `astropy.units.Quantity`.

## The Problem (Before the Fix)

When implementing a duck-typed Quantity class, operations with `astropy.units.Quantity` would fail with a `ValueError` if the units needed conversion:

```python
import dataclasses
import numpy as np
import astropy.units as u


@dataclasses.dataclass
class MyQuantity(np.lib.mixins.NDArrayOperatorsMixin):
    """A custom Quantity-like class."""

    ndarray: u.Quantity

    @property
    def unit(self) -> u.UnitBase:
        return self.ndarray.unit

    def __array_ufunc__(self, function, method, *inputs, **kwargs):
        # Unwrap MyQuantity objects
        inputs = [inp.ndarray if isinstance(inp, MyQuantity) else inp
                  for inp in inputs]

        # Delegate to underlying Quantity
        for inp in inputs:
            if isinstance(inp, np.ndarray):
                result = inp.__array_ufunc__(function, method, *inputs, **kwargs)
                if result is not NotImplemented:
                    return MyQuantity(result)

        return NotImplemented


# This worked:
my_q = MyQuantity(1 * u.mm)
result = my_q + (1 * u.mm)  # OK: same units

# This FAILED before the fix:
result = (1 * u.m) + MyQuantity(1 * u.mm)
# ValueError: Value not scalar compatible or convertible to an int, float, or complex array
```

## The Solution (After the Fix)

With the fix, `Quantity.__array_ufunc__()` returns `NotImplemented` when it cannot convert the duck-typed object, allowing `MyQuantity.__radd__()` to handle the operation:

```python
# Now this works:
result = (1 * u.m) + MyQuantity(1 * u.mm)
# Returns: MyQuantity(1.001 * u.m)

# All operations work correctly:
result = (5 * u.m) - MyQuantity(2 * u.m)      # Subtraction
result = (2 * u.m) * MyQuantity(3 * u.s)      # Multiplication
result = (10 * u.m) / MyQuantity(2 * u.s)     # Division
result = (1 * u.km) + MyQuantity(500 * u.m)   # Unit conversion
```

## Real-World Applications

This fix enables several important use cases:

### 1. Named Arrays with Units
Libraries like [named_arrays](https://github.com/Kankelborg-Group/named_arrays) can now properly implement array types with both named dimensions and units that interoperate with Quantity:

```python
class NamedQuantity:
    """Array with named dimensions and units."""

    def __init__(self, data, dims, unit):
        self.data = data
        self.dims = dims
        self.unit = unit

    # Can now work with regular Quantity objects!
    def __array_ufunc__(self, ...): ...
```

### 2. Extended Quantity Classes
Projects can create Quantity subclasses with additional metadata that still work with plain Quantity:

```python
class AnnotatedQuantity:
    """Quantity with error bars and provenance tracking."""

    def __init__(self, value, unit, error=None, source=None):
        self.value = value
        self.unit = unit
        self.error = error
        self.source = source

    # Works seamlessly with Quantity
    def __array_ufunc__(self, ...): ...
```

### 3. Unit-Aware Data Structures
Custom data structures can implement unit awareness while remaining compatible with astropy:

```python
class StructuredData:
    """Data structure with units for each field."""

    def __init__(self, **fields):
        self.fields = {name: Quantity(value)
                      for name, value in fields.items()}

    # Can participate in operations with Quantity
    def __array_ufunc__(self, ...): ...
```

## Benefits

1. **Standards Compliance**: Follows NumPy's NEP 13 protocol
2. **Ecosystem Growth**: Enables third-party libraries to extend Quantity functionality
3. **Backward Compatible**: Existing code continues to work unchanged
4. **Clean Design**: Duck typing allows composition without inheritance
5. **Error Preservation**: Invalid operations still raise appropriate errors

## Technical Details

The fix changes this behavior:

**Before:**
- Quantity tries to convert all inputs
- Conversion fails for unknown types → `ValueError`
- Operation fails, no fallback

**After:**
- Quantity tries to convert all inputs
- Conversion fails for unknown types → return `NotImplemented`
- Python tries reflected operation on other operand
- Other operand handles the operation successfully

This follows the standard Python protocol for operator overloading and makes Quantity a better citizen in the NumPy ecosystem.
