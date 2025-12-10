# Licensed under a 3-clause BSD style license - see LICENSE.rst
"""
Tests for Quantity interaction with duck arrays via __array_ufunc__.

This tests that Quantity properly returns NotImplemented when it cannot handle
an input, allowing duck array types to use their reflected operators.
"""

import dataclasses

import numpy as np
import pytest

from astropy import units as u


@dataclasses.dataclass
class MinimalDuckArray(np.lib.mixins.NDArrayOperatorsMixin):
    """
    A minimal duck array implementation for testing __array_ufunc__ protocol.

    This duck array wraps a Quantity and defers to it for all operations.
    It should be able to participate in operations with Quantity objects.
    """

    ndarray: u.Quantity

    @property
    def unit(self) -> u.UnitBase:
        return self.ndarray.unit

    def __array_ufunc__(self, function, method, *inputs, **kwargs):
        # Convert MinimalDuckArray inputs to their underlying Quantity
        inputs = [inp.ndarray if isinstance(inp, MinimalDuckArray) else inp for inp in inputs]

        # Try to delegate to the first array-like input
        for inp in inputs:
            if isinstance(inp, np.ndarray):
                result = inp.__array_ufunc__(function, method, *inputs, **kwargs)
                if result is not NotImplemented:
                    return MinimalDuckArray(result)

        return NotImplemented


class TestQuantityDuckArrayInteraction:
    """Test Quantity interaction with duck arrays via __array_ufunc__."""

    def test_duck_array_plus_quantity_same_units(self):
        """Duck array + Quantity with same units should work."""
        duck = MinimalDuckArray(1 * u.mm)
        result = duck + (1 * u.mm)
        assert isinstance(result, MinimalDuckArray)
        assert result.ndarray == 2 * u.mm

    def test_quantity_plus_duck_array_same_units(self):
        """Quantity + duck array with same units should work."""
        duck = MinimalDuckArray(1 * u.mm)
        result = (1 * u.mm) + duck
        assert isinstance(result, MinimalDuckArray)
        assert result.ndarray == 2 * u.mm

    def test_quantity_plus_duck_array_different_units(self):
        """
        Quantity + duck array with different but compatible units.

        This is the main test case for the issue. When the left operand is a
        Quantity with different (but compatible) units, Quantity.__array_ufunc__
        should return NotImplemented to allow duck.__radd__ to be called.

        Before the fix, this raises:
        ValueError: Value not scalar compatible or convertible to an int, float,
        or complex array
        """
        duck = MinimalDuckArray(1 * u.mm)
        result = (1 * u.m) + duck
        assert isinstance(result, MinimalDuckArray)
        # The duck array's __radd__ is called, which converts units properly
        assert result.ndarray == 1.001 * u.m or result.ndarray == 1001 * u.mm

    def test_duck_array_plus_quantity_different_units(self):
        """Duck array + Quantity with different but compatible units."""
        duck = MinimalDuckArray(1 * u.m)
        result = duck + (1 * u.mm)
        assert isinstance(result, MinimalDuckArray)
        assert result.ndarray == 1.001 * u.m or result.ndarray == 1001 * u.mm

    def test_quantity_multiply_duck_array(self):
        """Test multiplication between Quantity and duck array."""
        duck = MinimalDuckArray(2 * u.m)
        result = (3 * u.s) * duck
        assert isinstance(result, MinimalDuckArray)
        assert result.ndarray == 6 * u.m * u.s

    def test_duck_array_multiply_quantity(self):
        """Test multiplication between duck array and Quantity."""
        duck = MinimalDuckArray(2 * u.m)
        result = duck * (3 * u.s)
        assert isinstance(result, MinimalDuckArray)
        assert result.ndarray == 6 * u.m * u.s
