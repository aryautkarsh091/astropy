"""
Manual test to demonstrate the fix works.

This script tests that Quantity.__array_ufunc__() now returns NotImplemented
instead of raising ValueError when encountering incompatible duck-typed arrays.
"""

import dataclasses
import sys

# Add the astropy directory to the path so we can import the modified version
sys.path.insert(0, '/app/.stitch-workspace/astropy')

import numpy as np
from astropy import units as u


@dataclasses.dataclass
class DuckArray(np.lib.mixins.NDArrayOperatorsMixin):
    """A minimal duck-typed array implementation for testing."""

    ndarray: u.Quantity

    @property
    def unit(self) -> u.UnitBase:
        return self.ndarray.unit

    def __array_ufunc__(self, function, method, *inputs, **kwargs):
        """Handle ufunc operations by delegating to the underlying ndarray."""
        print(f"  DuckArray.__array_ufunc__ called with function={function.__name__}")

        # Convert DuckArray inputs to their underlying ndarrays
        inputs = [inp.ndarray if isinstance(inp, DuckArray) else inp for inp in inputs]

        # Try to delegate to any ndarray in the inputs
        for inp in inputs:
            if isinstance(inp, np.ndarray):
                result = inp.__array_ufunc__(function, method, *inputs, **kwargs)
                if result is not NotImplemented:
                    print(f"  Returning DuckArray with result: {result}")
                    return DuckArray(result)

        return NotImplemented


def test_case_1():
    """Test DuckArray + Quantity with different units."""
    print("\n=== Test 1: DuckArray(1 * u.mm) + (1 * u.m) ===")
    duck = DuckArray(1 * u.mm)
    quantity = 1 * u.m
    result = duck + quantity
    print(f"Result: {result}")
    print(f"Result type: {type(result)}")
    print(f"Result value: {result.ndarray.value}")
    print(f"Result unit: {result.ndarray.unit}")
    assert isinstance(result, DuckArray)
    assert result.ndarray.value == 1001
    assert result.ndarray.unit == u.mm
    print("✓ Test 1 passed!")


def test_case_2():
    """Test Quantity + DuckArray with same units."""
    print("\n=== Test 2: (1 * u.mm) + DuckArray(1 * u.mm) ===")
    quantity = 1 * u.mm
    duck = DuckArray(1 * u.mm)
    result = quantity + duck
    print(f"Result: {result}")
    print(f"Result type: {type(result)}")
    print(f"Result value: {result.ndarray.value}")
    print(f"Result unit: {result.ndarray.unit}")
    assert isinstance(result, DuckArray)
    assert result.ndarray.value == 2
    assert result.ndarray.unit == u.mm
    print("✓ Test 2 passed!")


def test_case_3():
    """Test Quantity + DuckArray with different units (the key test case)."""
    print("\n=== Test 3: (1 * u.m) + DuckArray(1 * u.mm) ===")
    print("This is the problematic case that motivated the fix.")
    quantity = 1 * u.m
    duck = DuckArray(1 * u.mm)

    try:
        result = quantity + duck
        print(f"Result: {result}")
        print(f"Result type: {type(result)}")
        print(f"Result value: {result.ndarray.value}")
        print(f"Result unit: {result.ndarray.unit}")
        assert isinstance(result, DuckArray)
        assert result.ndarray.value == 1001
        assert result.ndarray.unit == u.mm
        print("✓ Test 3 passed!")
        return True
    except ValueError as e:
        print(f"✗ Test 3 failed with ValueError: {e}")
        print("This means the fix is not working correctly.")
        return False


if __name__ == "__main__":
    print("Testing Quantity duck-typed array interoperability fix")
    print("=" * 60)

    try:
        test_case_1()
        test_case_2()
        success = test_case_3()

        if success:
            print("\n" + "=" * 60)
            print("All tests passed! ✓")
            print("The fix is working correctly.")
        else:
            print("\n" + "=" * 60)
            print("Some tests failed.")
            sys.exit(1)

    except Exception as e:
        print(f"\nUnexpected error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
