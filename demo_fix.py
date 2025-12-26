"""
Demonstration of the NotImplemented fix for duck-typed Quantity-like objects.

This script demonstrates that after the fix, Quantity.__array_ufunc__()
properly returns NotImplemented when encountering duck-typed objects it cannot
convert, allowing Python's operator mechanism to use reflected operations.
"""

import dataclasses
import numpy as np
import astropy.units as u


@dataclasses.dataclass
class DuckQuantity(np.lib.mixins.NDArrayOperatorsMixin):
    """A simple duck-typed Quantity-like class."""

    ndarray: u.Quantity

    @property
    def unit(self) -> u.UnitBase:
        return self.ndarray.unit

    def __array_ufunc__(self, function, method, *inputs, **kwargs):
        print(f"  DuckQuantity.__array_ufunc__ called for {function.__name__}")

        # Unwrap DuckQuantity objects
        unwrapped = [inp.ndarray if isinstance(inp, DuckQuantity) else inp
                     for inp in inputs]

        # Try to delegate to underlying Quantity
        for inp in unwrapped:
            if isinstance(inp, np.ndarray):
                result = inp.__array_ufunc__(function, method, *unwrapped, **kwargs)
                if result is not NotImplemented:
                    return DuckQuantity(result)

        return NotImplemented


def test_case(description, operation, expected_type=DuckQuantity):
    """Test a single operation and print results."""
    print(f"\n{description}")
    try:
        result = operation()
        print(f"  ✓ Success: result type = {type(result).__name__}")
        if hasattr(result, 'ndarray'):
            print(f"    Value: {result.ndarray}")
        else:
            print(f"    Value: {result}")
        assert isinstance(result, expected_type), \
            f"Expected {expected_type.__name__}, got {type(result).__name__}"
    except Exception as e:
        print(f"  ✗ Error: {type(e).__name__}: {e}")
        raise


if __name__ == "__main__":
    print("=" * 70)
    print("Testing Duck-Typed Quantity Interoperability")
    print("=" * 70)

    # Test 1: DuckQuantity + Quantity (same units)
    test_case(
        "Test 1: DuckQuantity(1 * u.mm) + (1 * u.mm)",
        lambda: DuckQuantity(1 * u.mm) + (1 * u.mm)
    )

    # Test 2: DuckQuantity + Quantity (different compatible units)
    test_case(
        "Test 2: DuckQuantity(1 * u.mm) + (1 * u.m)",
        lambda: DuckQuantity(1 * u.mm) + (1 * u.m)
    )

    # Test 3: Quantity + DuckQuantity (same units)
    test_case(
        "Test 3: (1 * u.mm) + DuckQuantity(1 * u.mm)",
        lambda: (1 * u.mm) + DuckQuantity(1 * u.mm)
    )

    # Test 4: Quantity + DuckQuantity (different compatible units)
    # This is the critical test case from the issue
    test_case(
        "Test 4: (1 * u.m) + DuckQuantity(1 * u.mm) [CRITICAL TEST]",
        lambda: (1 * u.m) + DuckQuantity(1 * u.mm)
    )

    # Test 5: Subtraction
    test_case(
        "Test 5: (5 * u.mm) - DuckQuantity(2 * u.mm)",
        lambda: (5 * u.mm) - DuckQuantity(2 * u.mm)
    )

    # Test 6: Multiplication
    test_case(
        "Test 6: (2 * u.m) * DuckQuantity(3 * u.s)",
        lambda: (2 * u.m) * DuckQuantity(3 * u.s)
    )

    print("\n" + "=" * 70)
    print("✓ All tests passed! Duck typing works correctly.")
    print("=" * 70)
