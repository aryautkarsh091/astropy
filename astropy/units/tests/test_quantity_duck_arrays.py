"""
Tests for Quantity interoperability with duck-typed array classes.

This tests that Quantity.__array_ufunc__() properly returns NotImplemented
when it encounters incompatible types, allowing reflected operations to be tried.
"""

import dataclasses

import numpy as np
import pytest

from astropy import units as u


@dataclasses.dataclass
class MinimalDuckArray(np.lib.mixins.NDArrayOperatorsMixin):
    """
    A minimal duck-typed array that wraps a Quantity.

    This class demonstrates the pattern described in NumPy's NEP 13,
    where custom array types implement __array_ufunc__ to work with NumPy ufuncs.
    """

    ndarray: u.Quantity

    @property
    def unit(self) -> u.UnitBase:
        return self.ndarray.unit

    def __array_ufunc__(self, function, method, *inputs, **kwargs):
        # Convert any MinimalDuckArray inputs to their underlying Quantity
        inputs = [inp.ndarray if isinstance(inp, MinimalDuckArray) else inp for inp in inputs]

        # Try to delegate to the Quantity's __array_ufunc__
        for inp in inputs:
            if isinstance(inp, np.ndarray):
                result = inp.__array_ufunc__(function, method, *inputs, **kwargs)
                if result is not NotImplemented:
                    return MinimalDuckArray(result)

        return NotImplemented


class TestDuckArrayInteroperability:
    """Test that Quantity works properly with duck-typed arrays."""

    def test_duck_array_on_left_compatible_units(self):
        """Duck array on left with compatible units should work."""
        duck = MinimalDuckArray(1 * u.mm)
        result = duck + (1 * u.m)
        assert isinstance(result, MinimalDuckArray)
        assert result.ndarray.value == pytest.approx(1001)
        assert result.ndarray.unit == u.mm

    def test_quantity_on_left_same_units(self):
        """Quantity on left with same units should work."""
        duck = MinimalDuckArray(1 * u.mm)
        result = (1 * u.mm) + duck
        # Result should be a Quantity since Quantity's __add__ handles it
        assert isinstance(result, u.Quantity)
        assert result.value == pytest.approx(2)
        assert result.unit == u.mm

    def test_quantity_on_left_compatible_different_units(self):
        """
        Quantity on left with compatible but different units should work.

        This is the key test case - when Quantity.__array_ufunc__ encounters
        an incompatible duck array during unit conversion, it should return
        NotImplemented, allowing the duck array's __radd__ to be called.
        """
        duck = MinimalDuckArray(1 * u.mm)
        result = (1 * u.m) + duck
        # Should successfully call MinimalDuckArray.__radd__
        assert isinstance(result, MinimalDuckArray)
        assert result.ndarray.value == pytest.approx(1.001)
        assert result.ndarray.unit == u.m

    def test_duck_array_multiply(self):
        """Test multiplication with duck arrays."""
        duck = MinimalDuckArray(2 * u.m)
        result = duck * (3 * u.s)
        assert isinstance(result, MinimalDuckArray)
        assert result.ndarray.value == pytest.approx(6)
        assert result.ndarray.unit == u.m * u.s

    def test_quantity_multiply_duck_array(self):
        """Test multiplication with Quantity on left."""
        duck = MinimalDuckArray(2 * u.m)
        result = (3 * u.s) * duck
        assert isinstance(result, MinimalDuckArray)
        assert result.ndarray.value == pytest.approx(6)
        assert result.ndarray.unit == u.s * u.m

    def test_duck_array_subtract(self):
        """Test subtraction with duck arrays."""
        duck = MinimalDuckArray(10 * u.m)
        result = duck - (3 * u.m)
        assert isinstance(result, MinimalDuckArray)
        assert result.ndarray.value == pytest.approx(7)
        assert result.ndarray.unit == u.m

    def test_quantity_subtract_duck_array_different_units(self):
        """Test subtraction with different but compatible units."""
        duck = MinimalDuckArray(1 * u.mm)
        result = (1 * u.m) - duck
        assert isinstance(result, MinimalDuckArray)
        assert result.ndarray.value == pytest.approx(0.999)
        assert result.ndarray.unit == u.m

    def test_duck_array_divide(self):
        """Test division with duck arrays."""
        duck = MinimalDuckArray(10 * u.m)
        result = duck / (2 * u.s)
        assert isinstance(result, MinimalDuckArray)
        assert result.ndarray.value == pytest.approx(5)
        assert result.ndarray.unit == u.m / u.s

    def test_quantity_divide_duck_array(self):
        """Test division with Quantity on left."""
        duck = MinimalDuckArray(2 * u.s)
        result = (10 * u.m) / duck
        assert isinstance(result, MinimalDuckArray)
        assert result.ndarray.value == pytest.approx(5)
        assert result.ndarray.unit == u.m / u.s

    def test_duck_array_power(self):
        """Test power operation with duck arrays."""
        duck = MinimalDuckArray(2 * u.m)
        result = duck**2
        assert isinstance(result, MinimalDuckArray)
        assert result.ndarray.value == pytest.approx(4)
        assert result.ndarray.unit == u.m**2

    def test_incompatible_units_still_raises(self):
        """
        Incompatible units should still raise an error eventually.

        When neither operand can handle the operation, an error should be raised.
        """
        duck = MinimalDuckArray(1 * u.m)
        with pytest.raises((u.UnitConversionError, TypeError)):
            # This should fail because meters and seconds are incompatible for addition
            result = duck + (1 * u.s)
