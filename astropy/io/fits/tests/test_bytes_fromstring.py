# Licensed under a 3-clause BSD style license - see PYFITS.rst
"""
Tests for Header.fromstring and Card.fromstring accepting bytes in addition to str.
This test file addresses the issue where Python 3 bytes were not accepted even though
the documentation mentioned "byte string".
"""

import pytest
from astropy.io import fits
from astropy.io.fits.card import _pad


class TestBytesFromstring:
    """Test that fromstring methods accept both str and bytes types."""

    def test_card_fromstring_with_str(self):
        """Test Card.fromstring with a regular string."""
        card_str = "SIMPLE  =                    T / file does conform to FITS standard"
        card = fits.Card.fromstring(card_str)
        assert card.keyword == 'SIMPLE'
        assert card.value is True
        assert 'conform' in card.comment

    def test_card_fromstring_with_bytes(self):
        """Test Card.fromstring with bytes."""
        card_str = "SIMPLE  =                    T / file does conform to FITS standard"
        card_bytes = card_str.encode('ascii')
        card = fits.Card.fromstring(card_bytes)
        assert card.keyword == 'SIMPLE'
        assert card.value is True
        assert 'conform' in card.comment

    def test_card_fromstring_bytes_equals_str(self):
        """Test that Card.fromstring produces identical results for str and bytes."""
        card_str = "BITPIX  =                   16 / number of bits per data pixel"
        card_bytes = card_str.encode('ascii')

        card_from_str = fits.Card.fromstring(card_str)
        card_from_bytes = fits.Card.fromstring(card_bytes)

        assert card_from_str.keyword == card_from_bytes.keyword
        assert card_from_str.value == card_from_bytes.value
        assert card_from_str.comment == card_from_bytes.comment

    def test_header_fromstring_with_str(self):
        """Test Header.fromstring with a regular string."""
        header_str = (
            "SIMPLE  =                    T / file does conform to FITS standard             "
            "BITPIX  =                   16 / number of bits per data pixel                  "
            "NAXIS   =                    0 / number of data axes                            "
            "EXTEND  =                    T / FITS dataset may contain extensions            "
        )
        header = fits.Header.fromstring(header_str)
        assert len(header) == 4
        assert header['SIMPLE'] is True
        assert header['BITPIX'] == 16
        assert header['NAXIS'] == 0
        assert header['EXTEND'] is True

    def test_header_fromstring_with_bytes(self):
        """Test Header.fromstring with bytes."""
        header_str = (
            "SIMPLE  =                    T / file does conform to FITS standard             "
            "BITPIX  =                   16 / number of bits per data pixel                  "
            "NAXIS   =                    0 / number of data axes                            "
            "EXTEND  =                    T / FITS dataset may contain extensions            "
        )
        header_bytes = header_str.encode('ascii')
        header = fits.Header.fromstring(header_bytes)
        assert len(header) == 4
        assert header['SIMPLE'] is True
        assert header['BITPIX'] == 16
        assert header['NAXIS'] == 0
        assert header['EXTEND'] is True

    def test_header_fromstring_bytes_equals_str(self):
        """Test that Header.fromstring produces identical results for str and bytes."""
        header_str = (
            "SIMPLE  =                    T / file does conform to FITS standard             "
            "BITPIX  =                   16 / number of bits per data pixel                  "
            "NAXIS   =                    0 / number of data axes                            "
            "EXTEND  =                    T / FITS dataset may contain extensions            "
        )
        header_bytes = header_str.encode('ascii')

        header_from_str = fits.Header.fromstring(header_str)
        header_from_bytes = fits.Header.fromstring(header_bytes)

        assert len(header_from_str) == len(header_from_bytes)
        for key in header_from_str:
            assert header_from_str[key] == header_from_bytes[key]
            assert header_from_str.comments[key] == header_from_bytes.comments[key]

    def test_header_fromstring_with_separator_str(self):
        """Test Header.fromstring with separator using str."""
        header_str = "SIMPLE  = T\nBITPIX  = 16\nNAXIS   = 0\n"
        header = fits.Header.fromstring(header_str, sep='\n')
        assert len(header) == 3
        assert header['SIMPLE'] is True
        assert header['BITPIX'] == 16
        assert header['NAXIS'] == 0

    def test_header_fromstring_with_separator_bytes(self):
        """Test Header.fromstring with separator using bytes."""
        header_str = "SIMPLE  = T\nBITPIX  = 16\nNAXIS   = 0\n"
        header_bytes = header_str.encode('ascii')
        header = fits.Header.fromstring(header_bytes, sep='\n')
        assert len(header) == 3
        assert header['SIMPLE'] is True
        assert header['BITPIX'] == 16
        assert header['NAXIS'] == 0

    def test_card_fromstring_with_complex_value_bytes(self):
        """Test Card.fromstring with complex value using bytes."""
        card_str = "ABC     = (1.23E+10, -4.56E-05)"
        card_bytes = card_str.encode('ascii')
        card = fits.Card.fromstring(card_bytes)
        assert card.keyword == 'ABC'
        assert isinstance(card.value, complex)
        assert card.value.real == pytest.approx(1.23e10)
        assert card.value.imag == pytest.approx(-4.56e-05)

    def test_card_fromstring_with_string_value_bytes(self):
        """Test Card.fromstring with string value using bytes."""
        card_str = "AUTHOR  = 'John Doe'           / Name of author                          "
        card_bytes = card_str.encode('ascii')
        card = fits.Card.fromstring(card_bytes)
        assert card.keyword == 'AUTHOR'
        assert card.value == 'John Doe'
        assert 'author' in card.comment.lower()

    def test_card_fromstring_commentary_bytes(self):
        """Test Card.fromstring with commentary keywords using bytes."""
        card_str = "HISTORY This is a history card with some information                   "
        card_bytes = card_str.encode('ascii')
        card = fits.Card.fromstring(card_bytes)
        assert card.keyword == 'HISTORY'
        assert 'history card' in card.value

    def test_header_fromstring_with_end_card_bytes(self):
        """Test Header.fromstring with END card using bytes."""
        header_str = (
            "SIMPLE  =                    T                                                  "
            "END                                                                             "
        )
        header_bytes = header_str.encode('ascii')
        header = fits.Header.fromstring(header_bytes)
        assert len(header) == 1
        assert header['SIMPLE'] is True

    def test_card_fromstring_long_string_bytes(self):
        """Test Card.fromstring with CONTINUE card using bytes."""
        # Create a long string value that would require CONTINUE
        card_str = "LONGSTR = 'This is a very long string value that exceeds the normal limit&'"
        card_bytes = card_str.encode('ascii')
        card = fits.Card.fromstring(card_bytes)
        assert card.keyword == 'LONGSTR'
        assert 'very long string' in card.value

    def test_card_fromstring_empty_bytes(self):
        """Test Card.fromstring with empty bytes."""
        card_bytes = b""
        card = fits.Card.fromstring(card_bytes)
        # Empty input should create a blank card
        assert card.is_blank

    def test_header_fromstring_empty_bytes(self):
        """Test Header.fromstring with empty bytes."""
        header_bytes = b""
        header = fits.Header.fromstring(header_bytes)
        assert len(header) == 0

    def test_card_fromstring_bytes_with_padding(self):
        """Test that Card.fromstring properly handles bytes that need padding."""
        # A card shorter than 80 characters
        card_str = "SIMPLE  = T"
        card_bytes = card_str.encode('ascii')
        card = fits.Card.fromstring(card_bytes)
        assert card.keyword == 'SIMPLE'
        assert card.value is True
        # The card image should be padded to 80 characters
        assert len(card.image) == 80

    def test_header_fromstring_multiple_cards_bytes(self):
        """Test Header.fromstring with multiple concatenated cards as bytes."""
        # Create exactly 80-character cards concatenated
        card1 = "SIMPLE  =                    T                                                  "
        card2 = "BITPIX  =                   16                                                  "
        card3 = "NAXIS   =                    0                                                  "
        header_str = card1 + card2 + card3
        header_bytes = header_str.encode('ascii')

        header = fits.Header.fromstring(header_bytes)
        assert len(header) == 3
        assert header['SIMPLE'] is True
        assert header['BITPIX'] == 16
        assert header['NAXIS'] == 0
