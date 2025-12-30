"""
Tests for Quantity interaction with duck arrays via __array_ufunc__.

This specifically tests that Quantity.__array_ufunc__ returns NotImplemented
when it cannot handle the inputs, allowing duck arrays to handle operations
via their own __array_ufunc__ or reflected operators.
"""

import dataclasses

import numpy as np
import pytest

from astropy import units as u


@dataclasses.dataclass
class SimpleDuckArray(np.lib.mixins.NDArrayOperatorsMixin):
    """A simple duck array that wraps a Quantity for testing.

    This is similar to what external libraries might do when creating
    their own array-like types that interact with Quantity.
    """

    ndarray: u.Quantity

    @property
    def unit(self) -> u.UnitBase:
        return self.ndarray.unit

    def __array_ufunc__(self, function, method, *inputs, **kwargs):
        # Convert DuckArray inputs to their underlying Quantity
        inputs = [inp.ndarray if isinstance(inp, SimpleDuckArray) else inp for inp in inputs]

        # Try to delegate to any ndarray in the inputs
        for inp in inputs:
            if isinstance(inp, np.ndarray):
                result = inp.__array_ufunc__(function, method, *inputs, **kwargs)
                if result is not NotImplemented:
                    return SimpleDuckArray(result)

        return NotImplemented


class TestQuantityDuckArrayInteraction:
    """Test that Quantity works properly with duck arrays."""

    def test_duck_array_add_quantity_same_unit(self):
        """Duck array on left, Quantity on right with same units should work."""
        duck = SimpleDuckArray(1 * u.mm)
        quantity = 1 * u.mm
        result = duck + quantity
        assert isinstance(result, SimpleDuckArray)
        assert result.ndarray == 2 * u.mm

    def test_duck_array_add_quantity_compatible_unit(self):
        """Duck array on left, Quantity on right with compatible units should work."""
        duck = SimpleDuckArray(1 * u.mm)
        quantity = 1 * u.m
        result = duck + quantity
        assert isinstance(result, SimpleDuckArray)
        assert result.ndarray == 1001 * u.mm

    def test_quantity_add_duck_array_same_unit(self):
        """Quantity on left, duck array on right with same units should work."""
        quantity = 1 * u.mm
        duck = SimpleDuckArray(1 * u.mm)
        result = quantity + duck
        # When Quantity.__array_ufunc__ can handle it directly,
        # it may return a Quantity
        assert result == 2 * u.mm

    def test_quantity_add_duck_array_compatible_unit(self):
        """
        Quantity on left, duck array on right with different but compatible units.

        This is the key test case for the issue. Previously, this would raise
        ValueError because Quantity.__array_ufunc__ couldn't convert the duck
        array. Now it should return NotImplemented, allowing the duck array's
        __radd__ (via __array_ufunc__) to be called.
        """
        quantity = 1 * u.m
        duck = SimpleDuckArray(1 * u.mm)
        result = quantity + duck
        # The duck array's __array_ufunc__ should handle this
        assert isinstance(result, SimpleDuckArray)
        assert result.ndarray == 1001 * u.mm

    def test_quantity_multiply_duck_array(self):
        """Test multiplication between Quantity and duck array."""
        quantity = 2 * u.m
        duck = SimpleDuckArray(3 * u.s)
        result = quantity * duck
        # Should delegate to duck array
        assert isinstance(result, SimpleDuckArray)
        assert result.ndarray == 6 * u.m * u.s

    def test_duck_array_multiply_quantity(self):
        """Test multiplication with duck array on left."""
        duck = SimpleDuckArray(3 * u.s)
        quantity = 2 * u.m
        result = duck * quantity
        assert isinstance(result, SimpleDuckArray)
        assert result.ndarray == 6 * u.s * u.m


class IncompatibleDuckArray(np.lib.mixins.NDArrayOperatorsMixin):
    """
    A duck array that cannot be converted to numeric arrays.

    This tests that Quantity correctly returns NotImplemented when
    it encounters truly incompatible types.
    """

    def __init__(self, value):
        self.value = value

    def __array_ufunc__(self, function, method, *inputs, **kwargs):
        # This duck array doesn't know how to handle Quantity
        return NotImplemented


class TestQuantityIncompatibleDuckArray:
    """Test Quantity behavior with incompatible duck arrays."""

    def test_quantity_add_incompatible_duck_array(self):
        """
        When both sides return NotImplemented, TypeError should be raised.
        """
        quantity = 1 * u.m
        incompatible = IncompatibleDuckArray("foo")
        with pytest.raises(TypeError):
            quantity + incompatible

    def test_incompatible_duck_array_add_quantity(self):
        """
        When both sides return NotImplemented, TypeError should be raised.
        """
        incompatible = IncompatibleDuckArray("foo")
        quantity = 1 * u.m
        with pytest.raises(TypeError):
            incompatible + quantity
