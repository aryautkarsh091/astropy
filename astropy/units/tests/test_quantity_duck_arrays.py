"""Test Quantity interaction with duck arrays."""

import dataclasses

import numpy as np
import pytest

from astropy import units as u


@dataclasses.dataclass
class DuckArray(np.lib.mixins.NDArrayOperatorsMixin):
    """A minimal duck array implementation for testing.

    This class mimics a Quantity-like interface but is not a subclass of Quantity.
    It's used to test that Quantity.__array_ufunc__ returns NotImplemented when
    it encounters an incompatible duck array, allowing reflected operations to work.
    """
    ndarray: u.Quantity

    @property
    def unit(self) -> u.UnitBase:
        return self.ndarray.unit

    def __array_ufunc__(self, function, method, *inputs, **kwargs):
        # Convert DuckArray inputs to their underlying Quantity
        inputs = [inp.ndarray if isinstance(inp, DuckArray) else inp for inp in inputs]

        # Try to delegate to the first ndarray-like input
        for inp in inputs:
            if isinstance(inp, np.ndarray):
                result = inp.__array_ufunc__(function, method, *inputs, **kwargs)
                if result is not NotImplemented:
                    return DuckArray(result)

        return NotImplemented


class TestQuantityDuckArrays:
    """Test that Quantity properly returns NotImplemented for duck arrays."""

    def test_quantity_duckarray_add_same_units(self):
        """Test addition when both operands have the same units."""
        # DuckArray on left with same units - should work via DuckArray.__array_ufunc__
        result = DuckArray(1 * u.mm) + (1 * u.mm)
        assert isinstance(result, DuckArray)
        assert result.ndarray == 2 * u.mm

        # Quantity on left with same units - should work via Quantity.__array_ufunc__
        result = (1 * u.mm) + DuckArray(1 * u.mm)
        assert isinstance(result, DuckArray)
        assert result.ndarray == 2 * u.mm

    def test_quantity_duckarray_add_compatible_units(self):
        """Test addition when operands have compatible but different units.

        This is the main test case for the issue. When a Quantity with one unit
        (e.g., meters) is on the left and a DuckArray with a compatible but
        different unit (e.g., millimeters) is on the right, Quantity.__array_ufunc__
        should return NotImplemented (not raise ValueError) so that the reflected
        __radd__ operation can be tried.
        """
        # DuckArray on left with different but compatible units
        result = DuckArray(1 * u.mm) + (1 * u.m)
        assert isinstance(result, DuckArray)
        assert result.ndarray == 1001 * u.mm

        # Quantity on left with different but compatible units
        # This previously raised ValueError, but should now work via __radd__
        result = (1 * u.m) + DuckArray(1 * u.mm)
        assert isinstance(result, DuckArray)
        assert result.ndarray == 1.001 * u.m

    def test_quantity_duckarray_multiply(self):
        """Test multiplication with duck arrays."""
        # DuckArray on left
        result = DuckArray(2 * u.m) * (3 * u.s)
        assert isinstance(result, DuckArray)
        assert result.ndarray == 6 * u.m * u.s

        # Quantity on left
        result = (2 * u.m) * DuckArray(3 * u.s)
        assert isinstance(result, DuckArray)
        assert result.ndarray == 6 * u.m * u.s

    def test_quantity_duckarray_subtract(self):
        """Test subtraction with duck arrays."""
        # DuckArray on left with compatible units
        result = DuckArray(5 * u.mm) - (1 * u.m)
        assert isinstance(result, DuckArray)
        assert result.ndarray == -995 * u.mm

        # Quantity on left with compatible units
        result = (5 * u.m) - DuckArray(1 * u.mm)
        assert isinstance(result, DuckArray)
        assert result.ndarray == 4.999 * u.m

    def test_quantity_returns_notimplemented_for_incompatible_input(self):
        """Test that Quantity returns NotImplemented for truly incompatible inputs.

        This ensures that when the converter fails, we return NotImplemented
        rather than raising an exception.
        """
        # Create a mock object that will cause the converter to fail
        class IncompatibleObject:
            def __array_ufunc__(self, function, method, *inputs, **kwargs):
                # Should never reach here if Quantity properly returns NotImplemented
                raise AssertionError("Should not reach IncompatibleObject.__array_ufunc__")

        # This should return NotImplemented from Quantity.__array_ufunc__
        # and then raise a TypeError since IncompatibleObject doesn't implement __radd__
        with pytest.raises(TypeError):
            (1 * u.m) + IncompatibleObject()

    def test_quantity_duck_array_incompatible_units(self):
        """Test that incompatible units still raise appropriate errors.

        Even with the NotImplemented return, operations with truly incompatible
        units should still fail appropriately.
        """
        # When DuckArray is on the left, it should handle the error
        with pytest.raises(u.UnitConversionError):
            DuckArray(1 * u.m) + (1 * u.kg)

        # When Quantity is on the left, it should return NotImplemented,
        # then DuckArray.__radd__ is called and should raise an error
        with pytest.raises(u.UnitConversionError):
            (1 * u.m) + DuckArray(1 * u.kg)

    def test_quantity_with_plain_numbers(self):
        """Test that operations with plain numbers still work correctly.

        This ensures our change doesn't break existing functionality where
        Quantity interacts with plain Python numbers or numpy arrays.
        """
        # Dimensionless quantities can be added to numbers
        result = (1 * u.dimensionless_unscaled) + 2
        assert result == 3 * u.dimensionless_unscaled

        # Quantities can be multiplied by numbers
        result = (5 * u.m) * 3
        assert result == 15 * u.m

        # Quantities can be divided by numbers
        result = (10 * u.m) / 2
        assert result == 5 * u.m

    def test_quantity_duck_array_comparison_operators(self):
        """Test that comparison operators work with duck arrays."""
        # Test equality
        assert np.all((DuckArray(5 * u.m) == (5 * u.m)).ndarray)
        assert np.all(((5 * u.m) == DuckArray(5 * u.m)).ndarray)

        # Test with unit conversion
        assert np.all((DuckArray(1000 * u.mm) == (1 * u.m)).ndarray)
        assert np.all(((1 * u.m) == DuckArray(1000 * u.mm)).ndarray)

        # Test less than
        assert np.all((DuckArray(1 * u.m) < (2 * u.m)).ndarray)
        assert np.all(((1 * u.m) < DuckArray(2 * u.m)).ndarray)
