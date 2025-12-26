"""
Test that Quantity.__array_ufunc__() returns NotImplemented for duck types.

This test verifies the fix for the issue where Quantity would raise ValueError
instead of returning NotImplemented when encountering incompatible duck-typed
array-like objects.
"""

import dataclasses
import numpy as np
import astropy.units as u


@dataclasses.dataclass
class DuckArray(np.lib.mixins.NDArrayOperatorsMixin):
    """A duck-typed Quantity-like class for testing."""
    ndarray: u.Quantity

    @property
    def unit(self) -> u.UnitBase:
        return self.ndarray.unit

    def __array_ufunc__(self, function, method, *inputs, **kwargs):
        """Handle ufuncs by unwrapping DuckArray objects."""
        # Unwrap DuckArray objects to Quantity
        inputs = [inp.ndarray if isinstance(inp, DuckArray) else inp for inp in inputs]

        # Try to delegate to Quantity's __array_ufunc__
        for inp in inputs:
            if isinstance(inp, np.ndarray):
                result = inp.__array_ufunc__(function, method, *inputs, **kwargs)
                if result is not NotImplemented:
                    return DuckArray(result)

        return NotImplemented


def test_duck_array_with_same_units():
    """Test DuckArray + Quantity with same units works."""
    print("Test 1: DuckArray(1 * u.mm) + (1 * u.mm)")
    result = DuckArray(1 * u.mm) + (1 * u.mm)
    assert isinstance(result, DuckArray)
    assert result.ndarray.value == 2
    assert result.ndarray.unit == u.mm
    print("  ✓ Success")


def test_duck_array_with_compatible_units():
    """Test DuckArray + Quantity with compatible but different units works."""
    print("\nTest 2: DuckArray(1 * u.mm) + (1 * u.m)")
    result = DuckArray(1 * u.mm) + (1 * u.m)
    assert isinstance(result, DuckArray)
    assert abs(result.ndarray.to_value(u.mm) - 1001) < 1e-10
    print("  ✓ Success")


def test_quantity_with_duck_array_same_units():
    """Test Quantity + DuckArray with same units works."""
    print("\nTest 3: (1 * u.mm) + DuckArray(1 * u.mm)")
    result = (1 * u.mm) + DuckArray(1 * u.mm)
    assert isinstance(result, DuckArray)
    assert result.ndarray.value == 2
    assert result.ndarray.unit == u.mm
    print("  ✓ Success")


def test_quantity_with_duck_array_different_units():
    """
    Test Quantity + DuckArray with different but compatible units.

    This is the key test - it should use the reflected operation (__radd__)
    on DuckArray since Quantity.__array_ufunc__ cannot handle the DuckArray.
    """
    print("\nTest 4: (1 * u.m) + DuckArray(1 * u.mm)")
    try:
        result = (1 * u.m) + DuckArray(1 * u.mm)
        assert isinstance(result, DuckArray), f"Expected DuckArray, got {type(result)}"
        # The result should be in meters (left operand's unit)
        assert abs(result.ndarray.to_value(u.m) - 1.001) < 1e-10
        print("  ✓ Success")
    except Exception as e:
        print(f"  ✗ Failed: {e}")
        raise


def test_incompatible_units():
    """Test that incompatible units still raise appropriate errors."""
    print("\nTest 5: DuckArray(1 * u.m) + (1 * u.kg) should fail")
    try:
        result = DuckArray(1 * u.m) + (1 * u.kg)
        print(f"  ✗ Should have raised an error but got {result}")
        raise AssertionError("Should have raised UnitsError")
    except u.UnitsError:
        print("  ✓ Correctly raised UnitsError")
    except Exception as e:
        print(f"  ✗ Raised wrong exception: {type(e).__name__}: {e}")
        raise


if __name__ == "__main__":
    test_duck_array_with_same_units()
    test_duck_array_with_compatible_units()
    test_quantity_with_duck_array_same_units()
    test_quantity_with_duck_array_different_units()
    test_incompatible_units()
    print("\n✓ All tests passed!")
