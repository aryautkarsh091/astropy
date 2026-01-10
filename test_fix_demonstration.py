#!/usr/bin/env python
"""
Demonstration script showing the fix for CDS unit parsing.

This script demonstrates how the fix resolves the issue with
chained division units in CDS/MRT format files.

Usage:
    python test_fix_demonstration.py

Note: Requires astropy to be properly built and installed.
"""

from astropy.table import Table
from astropy import units as u
from io import StringIO


def test_original_issue():
    """Test the exact example from the GitHub issue."""
    print("=" * 70)
    print("TEST: Original Issue from GitHub")
    print("=" * 70)

    # The exact MRT table from the issue report
    mrt_content = """Title:
Authors:
Table:
================================================================================
Byte-by-byte Description of file: tab.txt
--------------------------------------------------------------------------------
   Bytes Format Units          		Label      Explanations
--------------------------------------------------------------------------------
   1- 10 A10    ---            		ID         ID
  12- 21 F10.5  10+3J/m/s/kpc2    	SBCONT     Cont surface brightness
  23- 32 F10.5  10-7J/s/kpc2 		SBLINE     Line surface brightness
--------------------------------------------------------------------------------
ID0001     70.99200   38.51040
ID0001     13.05120   28.19240
ID0001     3.83610    10.98370
ID0001     1.99101    6.78822
ID0001     1.31142    5.01932
"""

    # Read the table
    dat = Table.read(StringIO(mrt_content), format='ascii.cds')

    print("\nTable read successfully!")
    print("\nColumn units:")
    print(f"  ID:     {dat['ID'].unit}")
    print(f"  SBCONT: {dat['SBCONT'].unit}")
    print(f"  SBLINE: {dat['SBLINE'].unit}")

    # Verify the units are correct
    expected_sbcont = 1000 * u.J / (u.m * u.s * u.kpc**2)
    expected_sbline = 1e-7 * u.J / (u.s * u.kpc**2)

    print("\nVerification:")
    if dat['SBCONT'].unit == expected_sbcont:
        print("  ✓ SBCONT unit is CORRECT!")
        print(f"    Expected: {expected_sbcont}")
        print(f"    Got:      {dat['SBCONT'].unit}")
    else:
        print("  ✗ SBCONT unit is WRONG!")
        print(f"    Expected: {expected_sbcont}")
        print(f"    Got:      {dat['SBCONT'].unit}")

    if dat['SBLINE'].unit == expected_sbline:
        print("  ✓ SBLINE unit is CORRECT!")
        print(f"    Expected: {expected_sbline}")
        print(f"    Got:      {dat['SBLINE'].unit}")
    else:
        print("  ✗ SBLINE unit is WRONG!")
        print(f"    Expected: {expected_sbline}")
        print(f"    Got:      {dat['SBLINE'].unit}")

    print("\nFirst row of data:")
    print(dat[0])


def test_cds_parser_directly():
    """Test the CDS parser directly with various inputs."""
    from astropy.units.format import cds

    print("\n" + "=" * 70)
    print("TEST: CDS Parser Direct Tests")
    print("=" * 70)

    test_cases = [
        ("m/s", "Simple division"),
        ("J/m/s", "Triple division"),
        ("J/m/s/kpc2", "Quadruple division"),
        ("10+3J/m/s/kpc2", "With positive scale factor"),
        ("10-7J/s/kpc2", "With negative scale factor"),
        ("/s", "Leading division"),
        ("J.m/s/kg", "Mixed product and division"),
    ]

    for unit_str, description in test_cases:
        print(f"\n{description}: {unit_str}")
        try:
            parsed = cds.CDS.parse(unit_str)
            print(f"  Parsed: {parsed}")
            print(f"  Decomposed: {parsed.decompose()}")
        except Exception as e:
            print(f"  ERROR: {e}")


if __name__ == '__main__':
    print("CDS Unit Parsing Fix Demonstration")
    print("=" * 70)

    try:
        test_original_issue()
        test_cds_parser_directly()

        print("\n" + "=" * 70)
        print("All tests completed!")
        print("=" * 70)

    except Exception as e:
        print(f"\nERROR: {e}")
        print("\nNote: This script requires astropy to be properly built.")
        print("Run: python setup.py build_ext --inplace")
        import traceback
        traceback.print_exc()
