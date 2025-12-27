"""Tests for Quantity interaction with duck-typed array-like objects."""
import dataclasses

import numpy as np
import pytest

from astropy import units as u


@dataclasses.dataclass
class DuckArray(np.lib.mixins.NDArrayOperatorsMixin):
    """A minimal duck-typed array that wraps a Quantity.

    This is a test class to verify that Quantity.__array_ufunc__ properly
    returns NotImplemented when it cannot handle an operation, allowing
    the duck type to handle it via reflected operators.
    """
    ndarray: u.Quantity

    @property
    def unit(self) -> u.UnitBase:
        return self.ndarray.unit

    def __array_ufunc__(self, function, method, *inputs, **kwargs):
        # Convert DuckArray inputs to Quantity
        inputs = [inp.ndarray if isinstance(inp, DuckArray) else inp for inp in inputs]

        # Try to delegate to any Quantity inputs
        for inp in inputs:
            if isinstance(inp, np.ndarray):
                result = inp.__array_ufunc__(function, method, *inputs, **kwargs)
                if result is not NotImplemented:
                    return DuckArray(result)

        return NotImplemented


class TestQuantityDuckType:
    """Test Quantity interactions with duck-typed array-like objects."""

    def test_duckarray_plus_quantity_same_units(self):
        """DuckArray + Quantity with same units should work."""
        result = DuckArray(1 * u.mm) + (1 * u.mm)
        assert isinstance(result, DuckArray)
        assert result.ndarray.value == 2
        assert result.ndarray.unit == u.mm

    def test_duckarray_plus_quantity_compatible_units(self):
        """DuckArray + Quantity with compatible units should work."""
        result = DuckArray(1 * u.mm) + (1 * u.m)
        assert isinstance(result, DuckArray)
        assert result.ndarray.value == 1001
        assert result.ndarray.unit == u.mm

    def test_quantity_plus_duckarray_same_units(self):
        """Quantity + DuckArray with same units should work."""
        result = (1 * u.mm) + DuckArray(1 * u.mm)
        assert isinstance(result, DuckArray)
        assert result.ndarray.value == 2
        assert result.ndarray.unit == u.mm

    def test_quantity_plus_duckarray_compatible_units(self):
        """Quantity + DuckArray with different but compatible units.

        This is the key test case for the fix. Previously, this would raise
        a ValueError because Quantity.__array_ufunc__ couldn't convert the
        DuckArray. Now it should return NotImplemented and allow DuckArray
        to handle it via __radd__.
        """
        result = (1 * u.m) + DuckArray(1 * u.mm)
        assert isinstance(result, DuckArray)
        # DuckArray's __array_ufunc__ delegates to Quantity, which converts
        # the meter to mm and returns a Quantity in mm
        assert result.ndarray.value == 1001
        assert result.ndarray.unit == u.mm

    def test_quantity_minus_duckarray_compatible_units(self):
        """Test subtraction with reflected operators."""
        result = (1 * u.m) - DuckArray(1 * u.mm)
        assert isinstance(result, DuckArray)
        assert result.ndarray.value == 999
        assert result.ndarray.unit == u.mm

    def test_quantity_multiply_duckarray(self):
        """Test multiplication with duck array."""
        result = (2 * u.m) * DuckArray(3 * u.mm)
        assert isinstance(result, DuckArray)
        assert result.ndarray.value == 6
        assert result.ndarray.unit == u.m * u.mm

    def test_quantity_divide_duckarray(self):
        """Test division with duck array."""
        result = (6 * u.m) / DuckArray(2 * u.mm)
        assert isinstance(result, DuckArray)
        assert result.ndarray.value == 3
        assert result.ndarray.unit == u.m / u.mm

    def test_quantity_with_incompatible_units_still_raises(self):
        """Incompatible units should still raise an error."""
        with pytest.raises(u.UnitConversionError):
            DuckArray(1 * u.m) + (1 * u.s)
