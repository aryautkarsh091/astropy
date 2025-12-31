#!/usr/bin/env python
"""
Final verification test for CDS unit parsing fix.
This test can be run independently to verify the fix works correctly.
"""

def test_grammar_change():
    """Verify that the grammar has been updated correctly."""
    import inspect
    from astropy.units.format.cds import CDS

    # Get the source code of the parser
    source = inspect.getsource(CDS._make_parser)

    # Check for new grammar rules
    assert 'division_of_units DIVISION unit_expression' in source, \
        "New grammar rule not found: division_of_units DIVISION unit_expression"
    assert 'product_of_units DIVISION unit_expression' in source, \
        "New grammar rule not found: product_of_units DIVISION unit_expression"

    # Check that old problematic rule is removed
    assert 'unit_expression DIVISION combined_units' not in source, \
        "Old problematic rule still present: unit_expression DIVISION combined_units"

    print("✓ Grammar changes verified")


def test_unit_parsing():
    """Test that units are parsed correctly with the new grammar."""
    from astropy.units.format import cds
    from astropy import units as u

    test_cases = [
        # (input_string, expected_unit)
        ("J/m/s", u.J / u.m / u.s),
        ("10+3J/m/s/kpc2", 1000 * u.J / u.m / u.s / u.kpc**2),
        ("10-7J/s/kpc2", 1e-7 * u.J / u.s / u.kpc**2),
        ("mW/m2", u.Unit(u.erg / u.cm**2 / u.s)),
    ]

    for unit_str, expected in test_cases:
        parsed = cds.CDS.parse(unit_str)
        assert parsed == expected, \
            f"Unit '{unit_str}' parsed incorrectly: got {parsed}, expected {expected}"
        print(f"✓ {unit_str:20s} -> {parsed}")

    print("✓ Unit parsing tests passed")


def test_mrt_table_reading():
    """Test reading MRT tables with composite units."""
    from astropy.io import ascii
    from astropy import units as u

    mrt_content = """\
Title:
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
"""

    dat = ascii.read(mrt_content, format='ascii.cds')

    # Check that units are parsed correctly
    expected_sbcont = u.Unit(1000 * u.J / (u.m * u.s * u.kpc**2))
    expected_sbline = u.Unit(1e-7 * u.J / (u.s * u.kpc**2))

    assert dat['SBCONT'].unit == expected_sbcont, \
        f"SBCONT unit incorrect: got {dat['SBCONT'].unit}, expected {expected_sbcont}"
    assert dat['SBLINE'].unit == expected_sbline, \
        f"SBLINE unit incorrect: got {dat['SBLINE'].unit}, expected {expected_sbline}"

    print(f"✓ SBCONT unit: {dat['SBCONT'].unit}")
    print(f"✓ SBLINE unit: {dat['SBLINE'].unit}")
    print("✓ MRT table reading tests passed")


if __name__ == "__main__":
    print("=" * 60)
    print("Running CDS Unit Parsing Fix Verification")
    print("=" * 60)
    print()

    try:
        test_grammar_change()
        print()
        test_unit_parsing()
        print()
        test_mrt_table_reading()
        print()
        print("=" * 60)
        print("All tests passed! ✓")
        print("=" * 60)
    except Exception as e:
        print()
        print("=" * 60)
        print(f"Test failed: {e}")
        print("=" * 60)
        raise
