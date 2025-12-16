"""
Test Quantity's __array_ufunc__ returning NotImplemented for duck arrays.

This tests the behavior when Quantity encounters incompatible types in ufuncs,
ensuring it returns NotImplemented to allow duck arrays to handle the operation.
"""
import dataclasses

import numpy as np
import pytest

from astropy import units as u
from astropy.units import Quantity


@dataclasses.dataclass
class DuckArray(np.lib.mixins.NDArrayOperatorsMixin):
    """
    A minimal duck array type that wraps a Quantity.

    This is used to test that Quantity properly returns NotImplemented
    when it cannot handle operations with duck array types, allowing
    the duck array's reflected methods to be called.
    """
    ndarray: Quantity

    @property
    def unit(self) -> u.UnitBase:
        return self.ndarray.unit

    def __array_ufunc__(self, function, method, *inputs, **kwargs):
        # Convert DuckArray inputs to their wrapped Quantity
        inputs = [inp.ndarray if isinstance(inp, DuckArray) else inp for inp in inputs]

        # Try to delegate to any Quantity in the inputs
        for inp in inputs:
            if isinstance(inp, np.ndarray):
                result = inp.__array_ufunc__(function, method, *inputs, **kwargs)
                if result is not NotImplemented:
                    return DuckArray(result)

        return NotImplemented


class TestQuantityDuckArrays:
    """Test Quantity behavior with duck arrays."""

    def test_duck_array_right_operand_same_unit(self):
        """Test DuckArray + Quantity with same units."""
        duck = DuckArray(1 * u.mm)
        quantity = 1 * u.mm

        result = duck + quantity
        assert isinstance(result, DuckArray)
        assert result.ndarray == 2 * u.mm

    def test_duck_array_right_operand_compatible_unit(self):
        """Test DuckArray + Quantity with compatible but different units."""
        duck = DuckArray(1 * u.mm)
        quantity = 1 * u.m

        result = duck + quantity
        assert isinstance(result, DuckArray)
        # The result should be in mm (left operand's unit)
        assert result.ndarray.value == pytest.approx(1001.0)
        assert result.ndarray.unit == u.mm

    def test_quantity_left_duck_array_right_same_unit(self):
        """Test Quantity + DuckArray with same units."""
        quantity = 1 * u.mm
        duck = DuckArray(1 * u.mm)

        result = quantity + duck
        # When Quantity is on the left and can handle it, result should be Quantity
        assert isinstance(result, Quantity)
        assert result == 2 * u.mm

    def test_quantity_left_duck_array_right_compatible_unit(self):
        """
        Test Quantity + DuckArray with compatible but different units.

        This is the key test case from the issue. When the left operand
        (Quantity) has different but compatible units from the right operand
        (DuckArray), Quantity should return NotImplemented if it cannot
        convert the duck array, allowing __radd__ to be called.
        """
        quantity = 1 * u.m
        duck = DuckArray(1 * u.mm)

        result = quantity + duck
        # The duck array's __radd__ should be called, returning a DuckArray
        assert isinstance(result, DuckArray)
        # The result should be in mm (right operand's unit takes precedence in __radd__)
        assert result.ndarray.value == pytest.approx(1001.0)
        assert result.ndarray.unit == u.mm

    def test_quantity_subtraction_with_duck_array(self):
        """Test subtraction operations with duck arrays."""
        quantity = 2 * u.m
        duck = DuckArray(500 * u.mm)

        result = quantity - duck
        assert isinstance(result, DuckArray)
        assert result.ndarray.value == pytest.approx(1500.0)
        assert result.ndarray.unit == u.mm

    def test_quantity_multiplication_with_duck_array(self):
        """Test multiplication operations with duck arrays."""
        quantity = 2 * u.m
        duck = DuckArray(3 * u.s)

        result = quantity * duck
        assert isinstance(result, DuckArray)
        assert result.ndarray.value == pytest.approx(6.0)
        assert result.ndarray.unit == u.m * u.s

    def test_quantity_division_with_duck_array(self):
        """Test division operations with duck arrays."""
        quantity = 6 * u.m
        duck = DuckArray(2 * u.s)

        result = quantity / duck
        assert isinstance(result, DuckArray)
        assert result.ndarray.value == pytest.approx(3.0)
        assert result.ndarray.unit == u.m / u.s

    def test_duck_array_reflected_operations(self):
        """Test that reflected operations are properly called."""
        # Test __radd__
        result = (1 * u.m) + DuckArray(1 * u.mm)
        assert isinstance(result, DuckArray)

        # Test __rsub__
        result = (2 * u.m) - DuckArray(500 * u.mm)
        assert isinstance(result, DuckArray)

        # Test __rmul__
        result = (2 * u.m) * DuckArray(3 * u.dimensionless_unscaled)
        assert isinstance(result, DuckArray)

        # Test __rtruediv__
        result = (6 * u.m) / DuckArray(2 * u.dimensionless_unscaled)
        assert isinstance(result, DuckArray)

    def test_incompatible_units_still_raise(self):
        """
        Test that truly incompatible units still raise an error.

        When both operands cannot handle the operation, an error should
        still be raised (not from Quantity, but from the operation itself).
        """
        quantity = 1 * u.m
        duck = DuckArray(1 * u.s)

        # This should fail because meters and seconds cannot be added
        with pytest.raises(u.UnitConversionError):
            _ = quantity + duck


class IncompatibleDuckArray:
    """
    A duck array that cannot be converted by Quantity.

    This does not have a unit attribute and cannot be handled by Quantity's
    __array_ufunc__, testing that NotImplemented is properly returned.
    """

    def __init__(self, value):
        self.value = value

    def __array_ufunc__(self, function, method, *inputs, **kwargs):
        # This duck array knows how to handle addition with Quantities
        if function is np.add:
            # Extract values from inputs
            values = []
            for inp in inputs:
                if isinstance(inp, IncompatibleDuckArray):
                    values.append(inp.value)
                elif isinstance(inp, Quantity):
                    # Just use the numeric value, ignoring units
                    values.append(float(inp.value))
                else:
                    values.append(inp)
            return IncompatibleDuckArray(sum(values))
        return NotImplemented

    def __radd__(self, other):
        # This should be called when Quantity is on left and returns NotImplemented
        if isinstance(other, Quantity):
            return IncompatibleDuckArray(float(other.value) + self.value)
        return NotImplemented

    def __eq__(self, other):
        if isinstance(other, IncompatibleDuckArray):
            return self.value == other.value
        return False

    def __repr__(self):
        return f"IncompatibleDuckArray({self.value})"


class TestQuantityIncompatibleDuckArrays:
    """Test Quantity behavior with truly incompatible duck arrays."""

    def test_incompatible_duck_array_reflected_method_called(self):
        """
        Test that reflected method is called when Quantity returns NotImplemented.

        When Quantity's __array_ufunc__ cannot handle an IncompatibleDuckArray,
        it should return NotImplemented. This allows Python to fall back to
        IncompatibleDuckArray's __radd__ method.
        """
        quantity = 1 * u.m
        incompatible = IncompatibleDuckArray(5)

        # Quantity's __array_ufunc__ will return NotImplemented because
        # IncompatibleDuckArray doesn't have the right structure.
        # Then IncompatibleDuckArray's __radd__ will be called.
        result = quantity + incompatible
        assert isinstance(result, IncompatibleDuckArray)
        assert result.value == 6  # 1 + 5
