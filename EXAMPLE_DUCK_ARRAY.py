"""
Example demonstrating the fix for Quantity.__array_ufunc__() duck array compatibility.

This example shows how the fix enables proper interoperability between Quantity
and duck-typed arrays that implement __array_ufunc__.
"""

import dataclasses
import numpy as np
from astropy import units as u


@dataclasses.dataclass
class DuckArray(np.lib.mixins.NDArrayOperatorsMixin):
    """
    A duck-typed array that wraps a Quantity.

    This demonstrates a minimal implementation of a duck array that can
    interoperate with Quantity objects.
    """
    ndarray: u.Quantity

    @property
    def unit(self) -> u.UnitBase:
        return self.ndarray.unit

    def __array_ufunc__(self, function, method, *inputs, **kwargs):
        """
        Implement __array_ufunc__ to handle numpy ufuncs.

        This implementation converts DuckArray inputs to their underlying
        Quantity and delegates to Quantity's __array_ufunc__.
        """
        # Convert DuckArray inputs to Quantity
        inputs = [inp.ndarray if isinstance(inp, DuckArray) else inp for inp in inputs]

        # Try to delegate to Quantity's __array_ufunc__
        for inp in inputs:
            if isinstance(inp, np.ndarray):
                result = inp.__array_ufunc__(function, method, *inputs, **kwargs)
                if result is not NotImplemented:
                    return DuckArray(result)

        return NotImplemented

    def __repr__(self):
        return f"DuckArray({self.ndarray})"


def main():
    print("=" * 70)
    print("Quantity + DuckArray Compatibility Examples")
    print("=" * 70)

    # Example 1: DuckArray on left, Quantity on right
    print("\n1. DuckArray + Quantity (same units):")
    d1 = DuckArray(5 * u.mm)
    q1 = 10 * u.mm
    result1 = d1 + q1
    print(f"   {d1} + {q1} = {result1}")

    # Example 2: DuckArray on left, Quantity on right (different but compatible units)
    print("\n2. DuckArray + Quantity (different but compatible units):")
    d2 = DuckArray(5 * u.mm)
    q2 = 1 * u.m
    result2 = d2 + q2
    print(f"   {d2} + {q2} = {result2}")

    # Example 3: Quantity on left, DuckArray on right (same units)
    print("\n3. Quantity + DuckArray (same units):")
    q3 = 10 * u.mm
    d3 = DuckArray(5 * u.mm)
    result3 = q3 + d3
    print(f"   {q3} + {d3} = {result3}")

    # Example 4: THE KEY FIX - Quantity on left, DuckArray on right (different units)
    print("\n4. Quantity + DuckArray (different but compatible units) - THE FIX:")
    print("   Before fix: Would raise ValueError")
    print("   After fix: Returns NotImplemented, allowing DuckArray.__radd__ to handle it")
    q4 = 1 * u.m
    d4 = DuckArray(5 * u.mm)
    result4 = q4 + d4
    print(f"   {q4} + {d4} = {result4}")

    # Example 5: Incompatible units still raise proper errors
    print("\n5. Incompatible units (should raise UnitConversionError):")
    try:
        q5 = 1 * u.m
        d5 = DuckArray(5 * u.s)
        result5 = q5 + d5
        print(f"   ERROR: Should have raised UnitConversionError")
    except u.UnitConversionError as e:
        print(f"   ✓ Correctly raised UnitConversionError: {e}")

    # Example 6: Multiplication also works
    print("\n6. Multiplication with duck arrays:")
    q6 = 2 * u.m
    d6 = DuckArray(3 * u.s)
    result6 = q6 * d6
    print(f"   {q6} * {d6} = {result6}")

    print("\n" + "=" * 70)
    print("All examples completed successfully!")
    print("=" * 70)


if __name__ == "__main__":
    main()
