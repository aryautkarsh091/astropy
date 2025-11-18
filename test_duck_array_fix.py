"""Test for duck array compatibility with Quantity.__array_ufunc__"""
import dataclasses
import numpy as np
import astropy.units as u


@dataclasses.dataclass
class DuckArray(np.lib.mixins.NDArrayOperatorsMixin):
    """Minimal duck array implementation for testing"""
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
    """Test that duck arrays work with Quantity when units are the same"""
    # This should work
    result = DuckArray(1 * u.mm) + (1 * u.m)
    print(f"DuckArray(1 * u.mm) + (1 * u.m) = {result}")
    assert isinstance(result, DuckArray)

    # This should also work
    result = (1 * u.mm) + DuckArray(1 * u.mm)
    print(f"(1 * u.mm) + DuckArray(1 * u.mm) = {result}")
    assert isinstance(result, u.Quantity)


def test_duck_array_with_equivalent_units():
    """Test that duck arrays work with Quantity when units are equivalent but different"""
    # This is the problematic case mentioned in the issue
    # It should call __radd__ on DuckArray when __add__ on Quantity fails
    result = (1 * u.m) + DuckArray(1 * u.mm)
    print(f"(1 * u.m) + DuckArray(1 * u.mm) = {result}")
    assert isinstance(result, DuckArray)


if __name__ == "__main__":
    print("Testing duck array compatibility...")
    print()

    try:
        test_duck_array_with_same_units()
        print("✓ test_duck_array_with_same_units passed")
    except Exception as e:
        print(f"✗ test_duck_array_with_same_units failed: {e}")

    print()

    try:
        test_duck_array_with_equivalent_units()
        print("✓ test_duck_array_with_equivalent_units passed")
    except Exception as e:
        print(f"✗ test_duck_array_with_equivalent_units failed: {e}")
