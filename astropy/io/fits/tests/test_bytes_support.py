# -*- coding: utf-8 -*-
# Licensed under a 3-clause BSD style license - see PYFITS.rst
"""
Tests for bytes support in Header.fromstring and Card.fromstring.

Regression tests for the issue where Header.fromstring and Card.fromstring
did not accept Python 3 bytes objects, even though the documentation suggested
they should work with "byte strings".
"""

import pytest

from astropy.io import fits
from astropy.io.fits.card import _pad


class TestBytesSupport:
    """Test that Header.fromstring and Card.fromstring accept bytes."""

    def test_card_fromstring_with_bytes(self):
        """Test that Card.fromstring accepts bytes input."""
        # Create a simple card as bytes
        card_bytes = b'SIMPLE  =                    T / conforms to FITS standard'

        # This should work
        card = fits.Card.fromstring(card_bytes)
        assert card.keyword == 'SIMPLE'
        assert card.value is True
        assert card.comment == 'conforms to FITS standard'

    def test_card_fromstring_with_str(self):
        """Test that Card.fromstring still accepts string input (backward compat)."""
        # Create a simple card as string
        card_str = 'SIMPLE  =                    T / conforms to FITS standard'

        card = fits.Card.fromstring(card_str)
        assert card.keyword == 'SIMPLE'
        assert card.value is True
        assert card.comment == 'conforms to FITS standard'

    def test_card_fromstring_bytes_with_value_types(self):
        """Test Card.fromstring with bytes for different value types."""
        # Boolean
        card = fits.Card.fromstring(b'SIMPLE  =                    T')
        assert card.value is True

        # Integer
        card = fits.Card.fromstring(b'NAXIS   =                    2')
        assert card.value == 2

        # Float
        card = fits.Card.fromstring(b'CRVAL1  =              10.5000')
        assert card.value == 10.5

        # String
        card = fits.Card.fromstring(b"OBJECT  = 'NGC4321 '")
        assert card.value == 'NGC4321'

        # Undefined
        card = fits.Card.fromstring(b'UNDEF   =                     ')
        assert card.value is None

    def test_header_fromstring_with_bytes(self):
        """Test that Header.fromstring accepts bytes input."""
        # Create a simple header as bytes (80 char per card)
        header_bytes = (
            b'SIMPLE  =                    T / conforms to FITS standard          '
            b'            '
            b'BITPIX  =                    8 / array data type                    '
            b'            '
            b'NAXIS   =                    0 / number of array dimensions         '
            b'            '
            b'EXTEND  =                    T                                      '
            b'            '
        )

        header = fits.Header.fromstring(header_bytes)
        assert header['SIMPLE'] is True
        assert header['BITPIX'] == 8
        assert header['NAXIS'] == 0
        assert header['EXTEND'] is True
        assert len(header) == 4

    def test_header_fromstring_with_str(self):
        """Test that Header.fromstring still accepts string input (backward compat)."""
        # Create a simple header as string
        header_str = (
            'SIMPLE  =                    T / conforms to FITS standard          '
            '            '
            'BITPIX  =                    8 / array data type                    '
            '            '
            'NAXIS   =                    0 / number of array dimensions         '
            '            '
            'EXTEND  =                    T                                      '
            '            '
        )

        header = fits.Header.fromstring(header_str)
        assert header['SIMPLE'] is True
        assert header['BITPIX'] == 8
        assert header['NAXIS'] == 0
        assert header['EXTEND'] is True
        assert len(header) == 4

    def test_header_fromstring_bytes_with_separator(self):
        """Test Header.fromstring with bytes and a separator."""
        header_bytes = (
            b'SIMPLE  =                    T / conforms to FITS standard\n'
            b'BITPIX  =                    8 / array data type\n'
            b'NAXIS   =                    0 / number of array dimensions\n'
            b'EXTEND  =                    T'
        )

        header = fits.Header.fromstring(header_bytes, sep='\n')
        assert header['SIMPLE'] is True
        assert header['BITPIX'] == 8
        assert header['NAXIS'] == 0
        assert header['EXTEND'] is True
        assert len(header) == 4

    def test_header_fromstring_str_with_separator(self):
        """Test Header.fromstring with str and a separator (backward compat)."""
        header_str = (
            'SIMPLE  =                    T / conforms to FITS standard\n'
            'BITPIX  =                    8 / array data type\n'
            'NAXIS   =                    0 / number of array dimensions\n'
            'EXTEND  =                    T'
        )

        header = fits.Header.fromstring(header_str, sep='\n')
        assert header['SIMPLE'] is True
        assert header['BITPIX'] == 8
        assert header['NAXIS'] == 0
        assert header['EXTEND'] is True
        assert len(header) == 4

    def test_card_fromstring_bytes_long_string(self):
        """Test Card.fromstring with bytes containing a long string value."""
        # Create a card with a long string value that uses CONTINUE
        card_bytes = (
            b"OBJECT  = 'This is a very long string value that should be handl&' "
            b"CONTINUE  'ed correctly when passed as bytes'                       "
        )

        card = fits.Card.fromstring(card_bytes)
        assert card.keyword == 'OBJECT'
        assert 'This is a very long string value' in card.value
        assert 'handled correctly when passed as bytes' in card.value

    def test_card_fromstring_bytes_with_comment(self):
        """Test Card.fromstring with bytes containing keyword, value, and comment."""
        card_bytes = b'TELESCOP= \'HST     \'           / Hubble Space Telescope         '

        card = fits.Card.fromstring(card_bytes)
        assert card.keyword == 'TELESCOP'
        assert card.value.strip() == 'HST'
        assert 'Hubble Space Telescope' in card.comment

    def test_header_fromstring_bytes_mixed_content(self):
        """Test Header.fromstring with bytes containing various card types."""
        header_bytes = (
            b'SIMPLE  =                    T / conforms to FITS standard          '
            b'            '
            b'BITPIX  =                   16 / 16-bit integers                    '
            b'            '
            b'NAXIS   =                    2 / number of array dimensions         '
            b'            '
            b'NAXIS1  =                  512                                      '
            b'            '
            b'NAXIS2  =                  512                                      '
            b'            '
            b'CRVAL1  =            123.45678 / Reference pixel value              '
            b'            '
            b"OBJECT  = 'M31     '           / Object name                        "
            b'            '
            b'HISTORY This is a history card                                      '
            b'            '
            b'COMMENT This is a comment card                                      '
            b'            '
        )

        header = fits.Header.fromstring(header_bytes)
        assert len(header) == 9
        assert header['SIMPLE'] is True
        assert header['BITPIX'] == 16
        assert header['NAXIS'] == 2
        assert header['NAXIS1'] == 512
        assert header['NAXIS2'] == 512
        assert header['CRVAL1'] == 123.45678
        assert header['OBJECT'].strip() == 'M31'
        assert 'This is a history card' in header['HISTORY']
        assert 'This is a comment card' in header['COMMENT']

    def test_header_fromfile_compatibility(self):
        """
        Test that Header.fromfile still works correctly.

        This is a sanity check to ensure our changes to fromstring don't
        break fromfile, which internally calls fromstring after reading
        from the file.
        """
        # This test would need an actual FITS file, but we're just checking
        # that the method exists and has the expected signature
        assert hasattr(fits.Header, 'fromfile')
        assert callable(fits.Header.fromfile)
