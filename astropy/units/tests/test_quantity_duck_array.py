"""
Test Quantity interaction with duck-typed arrays.

This module tests that Quantity properly returns NotImplemented when it
encounters incompatible duck-typed arrays during ufunc operations, allowing
the duck-typed array's reflected operators to be called instead of raising
exceptions.
"""

import dataclasses

import numpy as np
import pytest

from astropy import units as u


@dataclasses.dataclass
class DuckArray(np.lib.mixins.NDArrayOperatorsMixin):
    """A minimal duck-typed array implementation for testing.

    This class implements the NDArrayOperatorsMixin protocol and delegates
    operations to an underlying Quantity array.
    """

    ndarray: u.Quantity

    @property
    def unit(self) -> u.UnitBase:
        return self.ndarray.unit

    def __array_ufunc__(self, function, method, *inputs, **kwargs):
        """Handle ufunc operations by delegating to the underlying ndarray."""
        # Convert DuckArray inputs to their underlying ndarrays
        inputs = [inp.ndarray if isinstance(inp, DuckArray) else inp for inp in inputs]

        # Try to delegate to any ndarray in the inputs
        for inp in inputs:
            if isinstance(inp, np.ndarray):
                result = inp.__array_ufunc__(function, method, *inputs, **kwargs)
                if result is not NotImplemented:
                    return DuckArray(result)

        return NotImplemented


class TestQuantityDuckArray:
    """Test Quantity interaction with duck-typed arrays."""

    def test_duck_array_left_quantity_right_same_units(self):
        """Test DuckArray + Quantity with same units."""
        duck = DuckArray(1 * u.mm)
        quantity = 1 * u.mm
        result = duck + quantity
        assert isinstance(result, DuckArray)
        assert result.ndarray.value == 2
        assert result.ndarray.unit == u.mm

    def test_duck_array_left_quantity_right_different_units(self):
        """Test DuckArray + Quantity with different but compatible units."""
        duck = DuckArray(1 * u.mm)
        quantity = 1 * u.m
        result = duck + quantity
        assert isinstance(result, DuckArray)
        assert result.ndarray.value == 1001
        assert result.ndarray.unit == u.mm

    def test_quantity_left_duck_array_right_same_units(self):
        """Test Quantity + DuckArray with same units."""
        quantity = 1 * u.mm
        duck = DuckArray(1 * u.mm)
        result = quantity + duck
        assert isinstance(result, DuckArray)
        assert result.ndarray.value == 2
        assert result.ndarray.unit == u.mm

    def test_quantity_left_duck_array_right_different_units(self):
        """Test Quantity + DuckArray with different but compatible units.

        This is the key test case that motivated this fix. When a Quantity
        with different (but compatible) units is on the left and a DuckArray
        is on the right, Quantity.__array_ufunc__ should return NotImplemented
        instead of raising a ValueError, allowing DuckArray.__radd__ to be called.
        """
        quantity = 1 * u.m
        duck = DuckArray(1 * u.mm)
        result = quantity + duck
        assert isinstance(result, DuckArray)
        # The DuckArray's __array_ufunc__ gets both inputs as Quantities,
        # so the result should be in mm (the DuckArray's unit)
        assert result.ndarray.value == 1001
        assert result.ndarray.unit == u.mm

    def test_quantity_left_duck_array_right_subtraction(self):
        """Test Quantity - DuckArray with different units."""
        quantity = 1 * u.m
        duck = DuckArray(1 * u.mm)
        result = quantity - duck
        assert isinstance(result, DuckArray)
        assert result.ndarray.value == 999
        assert result.ndarray.unit == u.mm

    def test_quantity_left_duck_array_right_multiplication(self):
        """Test Quantity * DuckArray."""
        quantity = 2 * u.m
        duck = DuckArray(3 * u.s)
        result = quantity * duck
        assert isinstance(result, DuckArray)
        assert result.ndarray.value == 6
        assert result.ndarray.unit == u.m * u.s

    def test_quantity_left_duck_array_right_division(self):
        """Test Quantity / DuckArray."""
        quantity = 6 * u.m
        duck = DuckArray(2 * u.s)
        result = quantity / duck
        assert isinstance(result, DuckArray)
        assert result.ndarray.value == 3
        assert result.ndarray.unit == u.m / u.s

    def test_quantity_array_left_duck_array_right(self):
        """Test array Quantity + DuckArray."""
        quantity = np.array([1, 2, 3]) * u.m
        duck = DuckArray(np.array([100, 200, 300]) * u.mm)
        result = quantity + duck
        assert isinstance(result, DuckArray)
        np.testing.assert_array_equal(result.ndarray.value, [1100, 2200, 3300])
        assert result.ndarray.unit == u.mm

    def test_incompatible_units_still_raises(self):
        """Test that incompatible units still raise appropriate errors.

        When units are truly incompatible (e.g., length + time), the operation
        should still fail, but now it will fail in the DuckArray's __array_ufunc__
        rather than in Quantity's __array_ufunc__.
        """
        quantity = 1 * u.m
        duck = DuckArray(1 * u.s)
        with pytest.raises(u.UnitConversionError):
            quantity + duck


class TestQuantityDuckArrayEdgeCases:
    """Test edge cases for Quantity and duck-typed array interaction."""

    def test_comparison_operations(self):
        """Test comparison operations with duck arrays."""
        quantity = 1 * u.m
        duck = DuckArray(1000 * u.mm)
        result = quantity == duck
        assert isinstance(result, DuckArray)
        # The comparison should return a boolean array wrapped in DuckArray
        assert result.ndarray.value == True

    def test_power_operations(self):
        """Test power operations with duck arrays."""
        quantity = 2 * u.m
        duck = DuckArray(3 * u.dimensionless_unscaled)
        result = quantity**duck
        assert isinstance(result, DuckArray)
        assert result.ndarray.value == 8
        assert result.ndarray.unit == u.m**3

    def test_trigonometric_functions(self):
        """Test that trigonometric functions work with duck arrays."""
        # Create a dimensionless duck array for trig functions
        duck = DuckArray(0 * u.dimensionless_unscaled)
        result = np.sin(duck)
        assert isinstance(result, DuckArray)
        assert result.ndarray.value == 0
