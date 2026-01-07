"""
Test for proper parsing of composite units in CDS/MRT format files.
This is a regression test for the issue where units like "10+3J/m/s/kpc2"
were incorrectly parsed due to right-associative division in the grammar.
"""
from io import StringIO

import pytest

from astropy import units as u
from astropy.io import ascii
from astropy.table import Table


def test_cds_composite_units_division():
    """
    Test that composite units with multiple divisions are parsed correctly.

    The CDS standard specifies that units should be SI without spaces.
    Multiple divisions should be left-associative, so:
    - J/m/s/kpc2 means (((J/m)/s)/kpc2) = J / (m * s * kpc2)
    - NOT J/(m/(s/kpc2)) = J * s / (m * kpc2)
    """
    mrt_content = """Title:
Authors:
Table:
================================================================================
Byte-by-byte Description of file: tab.txt
--------------------------------------------------------------------------------
   Bytes Format Units          Label      Explanations
--------------------------------------------------------------------------------
   1- 10 A10    ---            ID         ID
  12- 21 F10.5  10+3J/m/s/kpc2 SBCONT     Cont surface brightness
  23- 32 F10.5  10-7J/s/kpc2   SBLINE     Line surface brightness
--------------------------------------------------------------------------------
ID0001     70.99200   38.51040
ID0001     13.05120   28.19240
ID0001     3.83610    10.98370
ID0001     1.99101    6.78822
ID0001     1.31142    5.01932
"""

    dat = Table.read(StringIO(mrt_content), format='ascii.cds')

    # Expected units:
    # SBCONT: 10^3 J / m / s / kpc^2 = 1000 * J / (m * s * kpc^2)
    # SBLINE: 10^-7 J / s / kpc^2 = 1e-7 * J / (s * kpc^2)

    # Check SBCONT unit
    expected_sbcont = u.Unit(1000 * u.J / (u.m * u.s * u.kpc**2))
    assert dat['SBCONT'].unit == expected_sbcont, (
        f"SBCONT unit is {dat['SBCONT'].unit}, "
        f"expected {expected_sbcont}"
    )

    # Check SBLINE unit
    expected_sbline = u.Unit(1e-7 * u.J / (u.s * u.kpc**2))
    assert dat['SBLINE'].unit == expected_sbline, (
        f"SBLINE unit is {dat['SBLINE'].unit}, "
        f"expected {expected_sbline}"
    )


def test_cds_unit_parser_left_associative_division():
    """
    Test that the CDS unit parser handles multiple divisions correctly
    with left-to-right associativity.
    """
    from astropy.units import format as u_format

    # Test cases: (input_string, expected_unit)
    test_cases = [
        # Simple division (should work already)
        ("J/s", u.J / u.s),

        # Two divisions - left associative
        # J/m/s should be (J/m)/s = J/(m*s), NOT J/(m/s) = J*s/m
        ("J/m/s", u.J / (u.m * u.s)),

        # Three divisions - left associative
        # J/m/s/kpc2 should be ((J/m)/s)/kpc2 = J/(m*s*kpc2)
        ("J/m/s/kpc2", u.J / (u.m * u.s * u.kpc**2)),

        # With scale factor
        ("10+3J/m/s/kpc2", u.Unit(1000 * u.J / (u.m * u.s * u.kpc**2))),
        ("10-7J/s/kpc2", u.Unit(1e-7 * u.J / (u.s * u.kpc**2))),

        # Mixed with products (. for product in CDS)
        # m.s/kg should be (m*s)/kg = m*s/kg
        ("m.s/kg", u.m * u.s / u.kg),
    ]

    for unit_str, expected in test_cases:
        parsed = u_format.CDS.parse(unit_str)
        assert parsed == expected, (
            f"Parsing '{unit_str}': got {parsed}, expected {expected}"
        )


def test_cds_roundtrip_composite_units():
    """
    Test that composite units can be written and read back correctly.
    """
    # Create a table with composite units
    t = Table()
    t['col1'] = [1.0, 2.0, 3.0]
    t['col2'] = [4.0, 5.0, 6.0]

    # Set units with multiple divisions
    t['col1'].unit = u.Unit(u.J / (u.m * u.s))  # J/m/s
    t['col2'].unit = u.Unit(u.erg / (u.cm**2 * u.s * u.AA))  # erg/cm^2/s/AA

    # Write to MRT format
    out = StringIO()
    t.write(out, format='ascii.mrt')

    # Read back
    t_read = Table.read(StringIO(out.getvalue()), format='ascii.cds')

    # Check that units match
    assert t_read['col1'].unit == t['col1'].unit, (
        f"col1 unit mismatch: {t_read['col1'].unit} != {t['col1'].unit}"
    )
    assert t_read['col2'].unit == t['col2'].unit, (
        f"col2 unit mismatch: {t_read['col2'].unit} != {t['col2'].unit}"
    )
