"""Test script to reproduce the duck array issue with Quantity.__array_ufunc__()"""
import dataclasses
import numpy as np
import astropy.units as u


@dataclasses.dataclass
class DuckArray(np.lib.mixins.NDArrayOperatorsMixin):
    ndarray: u.Quantity

    @property
    def unit(self) -> u.UnitBase:
        return self.ndarray.unit

    def __array_ufunc__(self, function, method, *inputs, **kwargs):
        inputs = [inp.ndarray if isinstance(inp, DuckArray) else inp for inp in inputs]

        for inp in inputs:
            if isinstance(inp, np.ndarray):
                result = inp.__array_ufunc__(function, method, *inputs, **kwargs)
                if result is not NotImplemented:
                    return DuckArray(result)

        return NotImplemented


def test_duck_array_with_same_units():
    """Test that works: DuckArray on left with same units"""
    result = DuckArray(1 * u.mm) + (1 * u.mm)
    print(f"✓ DuckArray(1 mm) + (1 mm) = {result}")


def test_quantity_on_left_with_same_units():
    """Test that works: Quantity on left with same units"""
    result = (1 * u.mm) + DuckArray(1 * u.mm)
    print(f"✓ (1 mm) + DuckArray(1 mm) = {result}")


def test_duck_array_with_different_units():
    """Test that works: DuckArray on left with different but compatible units"""
    result = DuckArray(1 * u.mm) + (1 * u.m)
    print(f"✓ DuckArray(1 mm) + (1 m) = {result}")


def test_quantity_on_left_with_different_units():
    """Test that fails: Quantity on left with different but compatible units"""
    try:
        result = (1 * u.m) + DuckArray(1 * u.mm)
        print(f"✓ (1 m) + DuckArray(1 mm) = {result}")
    except ValueError as e:
        print(f"✗ (1 m) + DuckArray(1 mm) raised ValueError: {e}")
        return False
    return True


if __name__ == "__main__":
    print("Testing duck array operations with Quantity:")
    print()

    test_duck_array_with_same_units()
    test_quantity_on_left_with_same_units()
    test_duck_array_with_different_units()

    print()
    print("Testing the problematic case:")
    success = test_quantity_on_left_with_different_units()

    if not success:
        print()
        print("This test demonstrates the issue: Quantity.__array_ufunc__() raises")
        print("ValueError instead of returning NotImplemented, which prevents the")
        print("reflected operator (__radd__) from being called on DuckArray.")
