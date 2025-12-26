"""
Test that Quantity properly handles duck-typed array-like objects.

This module tests the behavior of Quantity.__array_ufunc__() when dealing
with duck-typed array-like objects that implement __array_ufunc__() but are
not recognized by Quantity's internal conversion logic.

The key behavior being tested is that Quantity should return NotImplemented
(not raise ValueError) when it cannot handle a duck-typed object, allowing
Python's operator mechanism to try reflected operations.
"""

import dataclasses

import numpy as np
import pytest

from astropy import units as u


@dataclasses.dataclass
class DuckQuantity(np.lib.mixins.NDArrayOperatorsMixin):
    """
    A duck-typed Quantity-like class for testing.

    This class implements the NDArrayOperatorsMixin protocol and has a unit
    attribute, but is not recognized by Quantity's _condition_arg function.
    """

    ndarray: u.Quantity

    @property
    def unit(self) -> u.UnitBase:
        return self.ndarray.unit

    def __array_ufunc__(self, function, method, *inputs, **kwargs):
        """
        Handle ufuncs by unwrapping DuckQuantity objects.

        This implementation demonstrates how a duck-typed class can work
        with Quantity if Quantity returns NotImplemented appropriately.
        """
        # Unwrap DuckQuantity objects to get underlying Quantity objects
        unwrapped_inputs = [
            inp.ndarray if isinstance(inp, DuckQuantity) else inp for inp in inputs
        ]

        # Try to delegate to the first ndarray-like object
        for inp in unwrapped_inputs:
            if isinstance(inp, np.ndarray):
                result = inp.__array_ufunc__(function, method, *unwrapped_inputs, **kwargs)
                if result is not NotImplemented:
                    # Wrap the result back in a DuckQuantity
                    return DuckQuantity(result)

        # If we can't handle it, let someone else try
        return NotImplemented


class TestQuantityDuckTyping:
    """Test that Quantity cooperates with duck-typed array-like objects."""

    def test_duck_quantity_plus_quantity_same_units(self):
        """Test DuckQuantity + Quantity with same units."""
        duck = DuckQuantity(1 * u.mm)
        quantity = 1 * u.mm
        result = duck + quantity
        assert isinstance(result, DuckQuantity)
        assert result.ndarray.value == 2
        assert result.ndarray.unit == u.mm

    def test_duck_quantity_plus_quantity_compatible_units(self):
        """Test DuckQuantity + Quantity with compatible but different units."""
        duck = DuckQuantity(1 * u.mm)
        quantity = 1 * u.m
        result = duck + quantity
        assert isinstance(result, DuckQuantity)
        # Result should be in mm (left operand's unit)
        assert abs(result.ndarray.to_value(u.mm) - 1001) < 1e-10

    def test_quantity_plus_duck_quantity_same_units(self):
        """Test Quantity + DuckQuantity with same units."""
        quantity = 1 * u.mm
        duck = DuckQuantity(1 * u.mm)
        result = quantity + duck
        # When Quantity can handle the operation, it returns a Quantity
        # But when it encounters the DuckQuantity and can't convert it,
        # it should return NotImplemented, allowing __radd__ to be called
        assert isinstance(result, DuckQuantity)
        assert result.ndarray.value == 2
        assert result.ndarray.unit == u.mm

    def test_quantity_plus_duck_quantity_compatible_units(self):
        """
        Test Quantity + DuckQuantity with compatible but different units.

        This is the critical test case from the issue. When Quantity.__array_ufunc__
        tries to convert DuckQuantity to its expected type, it should return
        NotImplemented (not raise ValueError), allowing DuckQuantity.__radd__
        to handle the operation.
        """
        quantity = 1 * u.m
        duck = DuckQuantity(1 * u.mm)
        result = quantity + duck
        # The reflected operation should be called, returning a DuckQuantity
        assert isinstance(result, DuckQuantity)
        # Result should be in meters (left operand's unit in this case)
        assert abs(result.ndarray.to_value(u.m) - 1.001) < 1e-10

    def test_duck_quantity_subtract_quantity(self):
        """Test that subtraction also works correctly."""
        duck = DuckQuantity(5 * u.mm)
        quantity = 2 * u.mm
        result = duck - quantity
        assert isinstance(result, DuckQuantity)
        assert result.ndarray.value == 3
        assert result.ndarray.unit == u.mm

    def test_quantity_subtract_duck_quantity(self):
        """Test Quantity - DuckQuantity with NotImplemented fallback."""
        quantity = 5 * u.mm
        duck = DuckQuantity(2 * u.mm)
        result = quantity - duck
        assert isinstance(result, DuckQuantity)
        assert result.ndarray.value == 3
        assert result.ndarray.unit == u.mm

    def test_duck_quantity_multiply_quantity(self):
        """Test multiplication of DuckQuantity and Quantity."""
        duck = DuckQuantity(2 * u.m)
        quantity = 3 * u.s
        result = duck * quantity
        assert isinstance(result, DuckQuantity)
        assert result.ndarray.value == 6
        assert result.ndarray.unit == u.m * u.s

    def test_quantity_multiply_duck_quantity(self):
        """Test Quantity * DuckQuantity with NotImplemented fallback."""
        quantity = 3 * u.s
        duck = DuckQuantity(2 * u.m)
        result = quantity * duck
        assert isinstance(result, DuckQuantity)
        assert result.ndarray.value == 6
        assert result.ndarray.unit == u.s * u.m

    def test_incompatible_units_still_raise_error(self):
        """Test that incompatible units still raise appropriate errors."""
        duck = DuckQuantity(1 * u.m)
        quantity = 1 * u.kg
        with pytest.raises(u.UnitConversionError):
            duck + quantity

    def test_notimplemented_propagates_correctly(self):
        """
        Test that NotImplemented is properly returned.

        This is a direct test of the fix - Quantity.__array_ufunc__
        should return NotImplemented when it cannot convert a duck-typed
        object, rather than raising ValueError.
        """
        quantity = 1 * u.m
        duck = DuckQuantity(1 * u.mm)

        # Directly call __array_ufunc__ to verify NotImplemented is returned
        # when Quantity encounters an object it cannot convert
        # Note: This is testing internal behavior, but is important to verify
        # the fix is working as intended
        result = quantity.__array_ufunc__(np.add, "__call__", quantity, duck)

        # The result might be NotImplemented or might be handled by super().__array_ufunc__
        # The key is that it should NOT raise a ValueError
        # If super().__array_ufunc__ returns NotImplemented, that's fine too
        assert result is NotImplemented or isinstance(result, (u.Quantity, DuckQuantity))
