# Licensed under a 3-clause BSD style license - see LICENSE.rst
"""Tests for Quantity interactions with duck-typed arrays."""

import dataclasses

import numpy as np
import pytest

from astropy import units as u


@dataclasses.dataclass
class DuckArray(np.lib.mixins.NDArrayOperatorsMixin):
    """
    A minimal duck-typed array implementing the array protocol.

    This class is used to test that Quantity.__array_ufunc__() properly
    returns NotImplemented when it cannot handle the operation, allowing
    the duck-typed array to use its reflected method.
    """
    ndarray: u.Quantity

    @property
    def unit(self) -> u.UnitBase:
        return self.ndarray.unit

    def __array_ufunc__(self, function, method, *inputs, **kwargs):
        # Convert DuckArray inputs to their underlying Quantity
        inputs = [inp.ndarray if isinstance(inp, DuckArray) else inp for inp in inputs]

        # Try to handle the operation
        for inp in inputs:
            if isinstance(inp, np.ndarray):
                result = inp.__array_ufunc__(function, method, *inputs, **kwargs)
                if result is not NotImplemented:
                    return DuckArray(result)

        return NotImplemented


class TestQuantityDuckArrayInteraction:
    """Test that Quantity properly interacts with duck-typed arrays."""

    def test_duck_array_plus_quantity_same_units(self):
        """Test DuckArray + Quantity with same units."""
        duck = DuckArray(1 * u.mm)
        result = duck + (1 * u.mm)
        assert isinstance(result, DuckArray)
        assert result.ndarray == 2 * u.mm

    def test_duck_array_plus_quantity_different_units(self):
        """Test DuckArray + Quantity with different but compatible units."""
        duck = DuckArray(1 * u.mm)
        result = duck + (1 * u.m)
        assert isinstance(result, DuckArray)
        assert result.ndarray == 1001 * u.mm

    def test_quantity_plus_duck_array_same_units(self):
        """Test Quantity + DuckArray with same units."""
        duck = DuckArray(1 * u.mm)
        result = (1 * u.mm) + duck
        assert isinstance(result, DuckArray)
        assert result.ndarray == 2 * u.mm

    def test_quantity_plus_duck_array_different_units(self):
        """
        Test Quantity + DuckArray with different but compatible units.

        This is the key test case from the issue. Previously, this would
        raise a ValueError from _condition_arg. Now it should return
        NotImplemented from Quantity.__array_ufunc__, allowing
        DuckArray.__radd__ to be called.
        """
        duck = DuckArray(1 * u.mm)
        result = (1 * u.m) + duck
        assert isinstance(result, DuckArray)
        # The result should be in the unit of the left operand (m)
        assert result.ndarray == 1.001 * u.m

    def test_quantity_multiply_duck_array(self):
        """Test Quantity * DuckArray."""
        duck = DuckArray(5 * u.mm)
        result = (2 * u.m) * duck
        assert isinstance(result, DuckArray)
        assert result.ndarray == 10 * u.m * u.mm

    def test_duck_array_multiply_quantity(self):
        """Test DuckArray * Quantity."""
        duck = DuckArray(5 * u.mm)
        result = duck * (2 * u.m)
        assert isinstance(result, DuckArray)
        assert result.ndarray == 10 * u.mm * u.m

    def test_quantity_subtract_duck_array(self):
        """Test Quantity - DuckArray with compatible units."""
        duck = DuckArray(1 * u.mm)
        result = (2 * u.m) - duck
        assert isinstance(result, DuckArray)
        assert result.ndarray == 1.999 * u.m

    def test_incompatible_units_still_raises(self):
        """
        Test that incompatible units still raise an appropriate error.

        Even though we return NotImplemented from Quantity.__array_ufunc__,
        the duck array's reflected method will also fail to handle it,
        and an error should eventually be raised.
        """
        duck = DuckArray(1 * u.mm)
        with pytest.raises(u.UnitConversionError):
            (1 * u.second) + duck
