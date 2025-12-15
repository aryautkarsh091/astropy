# Licensed under a 3-clause BSD style license - see LICENSE.rst
"""Test duck array type support in Quantity.__array_ufunc__."""

import dataclasses

import numpy as np
import pytest

from astropy import units as u


@dataclasses.dataclass
class DuckArray(np.lib.mixins.NDArrayOperatorsMixin):
    """
    A minimal duck array type that wraps a Quantity.

    This is used to test that Quantity.__array_ufunc__ returns NotImplemented
    for incompatible inputs, allowing the duck array's __radd__, __rsub__, etc.
    to be called.
    """
    ndarray: u.Quantity

    @property
    def unit(self) -> u.UnitBase:
        return self.ndarray.unit

    def __array_ufunc__(self, function, method, *inputs, **kwargs):
        # Convert DuckArray inputs to Quantity
        inputs = [inp.ndarray if isinstance(inp, DuckArray) else inp for inp in inputs]

        # Try to delegate to the Quantity's __array_ufunc__
        for inp in inputs:
            if isinstance(inp, np.ndarray):
                result = inp.__array_ufunc__(function, method, *inputs, **kwargs)
                if result is not NotImplemented:
                    return DuckArray(result)

        return NotImplemented


class TestQuantityDuckArray:
    """Test Quantity interoperability with duck array types."""

    def test_quantity_duckarray_same_unit(self):
        """Test DuckArray + Quantity with same units."""
        da = DuckArray(1 * u.mm)
        q = 1 * u.mm

        # Both orders should work
        result1 = da + q
        assert isinstance(result1, DuckArray)
        assert result1.ndarray == 2 * u.mm

        result2 = q + da
        assert isinstance(result2, DuckArray)
        assert result2.ndarray == 2 * u.mm

    def test_quantity_duckarray_compatible_units(self):
        """Test Quantity + DuckArray with compatible but different units."""
        da = DuckArray(1 * u.mm)
        q = 1 * u.m

        # DuckArray.__radd__ should be called when Quantity.__add__ returns NotImplemented
        result = q + da
        assert isinstance(result, DuckArray)
        # The result should be in meters (1 m + 0.001 m = 1.001 m)
        assert np.isclose(result.ndarray.to_value(u.m), 1.001)

    def test_duckarray_quantity_compatible_units(self):
        """Test DuckArray + Quantity with compatible but different units."""
        da = DuckArray(1 * u.mm)
        q = 1 * u.m

        # DuckArray.__add__ should handle this directly
        result = da + q
        assert isinstance(result, DuckArray)
        # The result should be in millimeters (1 mm + 1000 mm = 1001 mm)
        assert np.isclose(result.ndarray.to_value(u.mm), 1001)

    def test_quantity_duckarray_incompatible_units(self):
        """Test that incompatible units still raise appropriate errors."""
        da = DuckArray(1 * u.m)
        q = 1 * u.s

        # This should still raise an error (units are incompatible)
        with pytest.raises((u.UnitsError, u.UnitConversionError)):
            _ = q + da

    def test_quantity_duckarray_multiply(self):
        """Test multiplication with duck arrays."""
        da = DuckArray(2 * u.m)
        q = 3 * u.s

        # Multiplication should work
        result = q * da
        assert isinstance(result, DuckArray)
        assert result.ndarray == 6 * u.m * u.s

    def test_quantity_duckarray_subtract(self):
        """Test subtraction with duck arrays and compatible units."""
        da = DuckArray(5 * u.mm)
        q = 1 * u.cm

        # Subtraction should work (1 cm - 5 mm = 5 mm)
        result = q - da
        assert isinstance(result, DuckArray)
        assert np.isclose(result.ndarray.to_value(u.mm), 5)
