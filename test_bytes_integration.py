"""
Test for bytes support in Header.fromstring and Card.fromstring.

This test file demonstrates the fix for the issue where Header.fromstring
and Card.fromstring did not accept Python 3 bytes type.

These tests can be integrated into astropy/io/fits/tests/test_header.py
and astropy/io/fits/tests/test_core.py (for Card tests).
"""

import pytest


def test_header_fromstring_bytes():
    """
    Test that Header.fromstring accepts bytes input.

    In Python 3, FITS header data from binary files comes as bytes.
    The method should accept both bytes and str types.
    """
    from astropy.io.fits import Header

    # Create a simple FITS header string
    header_str = (
        "SIMPLE  =                    T / conforms to FITS standard                      "
        "BITPIX  =                   16 / bits per data value                            "
        "NAXIS   =                    2 / number of axes                                 "
        "NAXIS1  =                  100 / length of axis 1                               "
        "NAXIS2  =                  200 / length of axis 2                               "
        "END" + " " * 77
    )

    # Test with bytes (the main fix)
    header_bytes = header_str.encode('ascii')
    header = Header.fromstring(header_bytes)

    assert header['SIMPLE'] is True
    assert header['BITPIX'] == 16
    assert header['NAXIS'] == 2
    assert header['NAXIS1'] == 100
    assert header['NAXIS2'] == 200

    # Test with str (should still work)
    header2 = Header.fromstring(header_str)
    assert header2['SIMPLE'] is True
    assert header2['BITPIX'] == 16
    assert header2['NAXIS'] == 2


def test_header_fromstring_bytes_with_separator():
    """
    Test Header.fromstring with bytes and a separator.
    """
    from astropy.io.fits import Header

    # Header with newline separators
    header_str = "SIMPLE  = T\nBITPIX  = 16\nNAXIS   = 2\nEND\n"
    header_bytes = header_str.encode('ascii')

    # Test with bytes and separator
    header = Header.fromstring(header_bytes, sep='\n')
    assert header['SIMPLE'] is True
    assert header['BITPIX'] == 16
    assert header['NAXIS'] == 2


def test_card_fromstring_bytes():
    """
    Test that Card.fromstring accepts bytes input.
    """
    from astropy.io.fits import Card

    # Simple keyword=value card
    card_str = "NAXIS   =                    2 / number of axes                                 "
    card_bytes = card_str.encode('ascii')

    # Test with bytes
    card = Card.fromstring(card_bytes)
    assert card.keyword == 'NAXIS'
    assert card.value == 2
    assert 'number of axes' in card.comment

    # Test with str (should still work)
    card2 = Card.fromstring(card_str)
    assert card2.keyword == 'NAXIS'
    assert card2.value == 2


def test_card_fromstring_bytes_string_value():
    """
    Test Card.fromstring with bytes containing a string value.
    """
    from astropy.io.fits import Card

    # Card with string value
    card_str = "OBJECT  = 'NGC 1234'           / Target object name                             "
    card_bytes = card_str.encode('ascii')

    card = Card.fromstring(card_bytes)
    assert card.keyword == 'OBJECT'
    assert 'NGC 1234' in card.value
    assert 'Target object' in card.comment


def test_card_fromstring_bytes_boolean():
    """
    Test Card.fromstring with bytes containing a boolean value.
    """
    from astropy.io.fits import Card

    card_str = "SIMPLE  =                    T / conforms to standard                          "
    card_bytes = card_str.encode('ascii')

    card = Card.fromstring(card_bytes)
    assert card.keyword == 'SIMPLE'
    assert card.value is True


def test_card_fromstring_bytes_float():
    """
    Test Card.fromstring with bytes containing a float value.
    """
    from astropy.io.fits import Card

    card_str = "CRVAL1  =            123.45678 / Coordinate value                               "
    card_bytes = card_str.encode('ascii')

    card = Card.fromstring(card_bytes)
    assert card.keyword == 'CRVAL1'
    assert abs(card.value - 123.45678) < 1e-6


def test_header_fromfile_binary_mode():
    """
    Test that Header.fromfile works with files opened in binary mode.

    This is an integration test showing the practical use case:
    reading FITS headers from binary file objects.
    """
    from astropy.io.fits import Header
    from io import BytesIO

    # Create a minimal FITS header
    header_data = (
        b"SIMPLE  =                    T / conforms to standard                          "
        b"BITPIX  =                    8 / bits per pixel                                "
        b"NAXIS   =                    0 / number of axes                                "
        b"END" + b" " * 77
    )

    # Create a BytesIO object (simulating a binary file)
    fileobj = BytesIO(header_data)

    # This should work because Header.fromfile calls Header.fromstring
    # which now accepts bytes
    header_str, header = Header._from_blocks(
        lambda n: iter([fileobj.read(n)]),
        is_binary=True,
        sep='',
        endcard=True,
        padding=True
    )

    assert header['SIMPLE'] is True
    assert header['BITPIX'] == 8
    assert header['NAXIS'] == 0


if __name__ == '__main__':
    # Run the tests
    print("Running tests for bytes support in Header.fromstring and Card.fromstring")
    print("=" * 70)

    try:
        test_header_fromstring_bytes()
        print("✓ test_header_fromstring_bytes")
    except Exception as e:
        print(f"✗ test_header_fromstring_bytes: {e}")

    try:
        test_header_fromstring_bytes_with_separator()
        print("✓ test_header_fromstring_bytes_with_separator")
    except Exception as e:
        print(f"✗ test_header_fromstring_bytes_with_separator: {e}")

    try:
        test_card_fromstring_bytes()
        print("✓ test_card_fromstring_bytes")
    except Exception as e:
        print(f"✗ test_card_fromstring_bytes: {e}")

    try:
        test_card_fromstring_bytes_string_value()
        print("✓ test_card_fromstring_bytes_string_value")
    except Exception as e:
        print(f"✗ test_card_fromstring_bytes_string_value: {e}")

    try:
        test_card_fromstring_bytes_boolean()
        print("✓ test_card_fromstring_bytes_boolean")
    except Exception as e:
        print(f"✗ test_card_fromstring_bytes_boolean: {e}")

    try:
        test_card_fromstring_bytes_float()
        print("✓ test_card_fromstring_bytes_float")
    except Exception as e:
        print(f"✗ test_card_fromstring_bytes_float: {e}")

    try:
        test_header_fromfile_binary_mode()
        print("✓ test_header_fromfile_binary_mode")
    except Exception as e:
        print(f"✗ test_header_fromfile_binary_mode: {e}")

    print("=" * 70)
    print("All tests completed!")
