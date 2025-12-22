# Licensed under a 3-clause BSD style license - see PYFITS.rst

"""Tests for bytes support in Header.fromstring and Card.fromstring"""

import pytest
from astropy.io import fits


class TestBytesSupport:
    """Test that Header.fromstring and Card.fromstring accept bytes."""

    def test_header_fromstring_with_bytes(self):
        """Test that Header.fromstring accepts bytes input."""
        # Create a simple FITS header as bytes
        header_bytes = b'SIMPLE  =                    T / conforms to FITS standard                      BITPIX  =                    8 / array data type                                NAXIS   =                    0 / number of array dimensions                     '

        # This should not raise an exception
        header = fits.Header.fromstring(header_bytes)

        # Verify the header was parsed correctly
        assert header['SIMPLE'] is True
        assert header['BITPIX'] == 8
        assert header['NAXIS'] == 0

    def test_header_fromstring_with_unicode(self):
        """Test that Header.fromstring still works with unicode strings."""
        # Create a simple FITS header as unicode string
        header_str = 'SIMPLE  =                    T / conforms to FITS standard                      BITPIX  =                    8 / array data type                                NAXIS   =                    0 / number of array dimensions                     '

        # This should not raise an exception
        header = fits.Header.fromstring(header_str)

        # Verify the header was parsed correctly
        assert header['SIMPLE'] is True
        assert header['BITPIX'] == 8
        assert header['NAXIS'] == 0

    def test_header_fromstring_with_separator_bytes(self):
        """Test Header.fromstring with bytes and separator."""
        header_bytes = b'SIMPLE  =                    T / conforms to FITS standard\nBITPIX  =                    8 / array data type\nNAXIS   =                    0 / number of array dimensions'

        header = fits.Header.fromstring(header_bytes, sep='\n')

        assert header['SIMPLE'] is True
        assert header['BITPIX'] == 8
        assert header['NAXIS'] == 0

    def test_header_fromstring_with_separator_unicode(self):
        """Test Header.fromstring with unicode string and separator."""
        header_str = 'SIMPLE  =                    T / conforms to FITS standard\nBITPIX  =                    8 / array data type\nNAXIS   =                    0 / number of array dimensions'

        header = fits.Header.fromstring(header_str, sep='\n')

        assert header['SIMPLE'] is True
        assert header['BITPIX'] == 8
        assert header['NAXIS'] == 0

    def test_card_fromstring_with_bytes(self):
        """Test that Card.fromstring accepts bytes input."""
        # Create a simple FITS card as bytes
        card_bytes = b'NAXIS   =                    2 / number of data axes                            '

        # This should not raise an exception
        card = fits.Card.fromstring(card_bytes)

        # Verify the card was parsed correctly
        assert card.keyword == 'NAXIS'
        assert card.value == 2
        assert 'number of data axes' in card.comment

    def test_card_fromstring_with_unicode(self):
        """Test that Card.fromstring still works with unicode strings."""
        # Create a simple FITS card as unicode string
        card_str = 'NAXIS   =                    2 / number of data axes                            '

        # This should not raise an exception
        card = fits.Card.fromstring(card_str)

        # Verify the card was parsed correctly
        assert card.keyword == 'NAXIS'
        assert card.value == 2
        assert 'number of data axes' in card.comment

    def test_card_fromstring_with_bytes_string_value(self):
        """Test Card.fromstring with bytes for a string value."""
        card_bytes = b"TELESCOP= 'HST     '           / Telescope name                                 "

        card = fits.Card.fromstring(card_bytes)

        assert card.keyword == 'TELESCOP'
        assert card.value == 'HST'
        assert 'Telescope name' in card.comment

    def test_card_fromstring_with_bytes_boolean_value(self):
        """Test Card.fromstring with bytes for a boolean value."""
        card_bytes = b'SIMPLE  =                    T / conforms to FITS standard                      '

        card = fits.Card.fromstring(card_bytes)

        assert card.keyword == 'SIMPLE'
        assert card.value is True

    def test_card_fromstring_with_bytes_float_value(self):
        """Test Card.fromstring with bytes for a float value."""
        card_bytes = b'CRVAL1  =    1.234567890123E+02 / Coordinate reference value                    '

        card = fits.Card.fromstring(card_bytes)

        assert card.keyword == 'CRVAL1'
        assert abs(card.value - 123.4567890123) < 1e-10

    def test_card_fromstring_with_bytes_commentary(self):
        """Test Card.fromstring with bytes for commentary cards."""
        history_bytes = b'HISTORY This is a history record                                               '

        card = fits.Card.fromstring(history_bytes)

        assert card.keyword == 'HISTORY'
        assert 'This is a history record' in card.value

    def test_card_fromstring_with_bytes_continue(self):
        """Test Card.fromstring with bytes for long string with CONTINUE."""
        # Create a long string card that would use CONTINUE
        long_card_bytes = (
            b"LONGSTR = 'This is a very long string value that exceeds the normal FITS &'  "
            b"CONTINUE  'card length and requires continuation cards to store properly.  &'  "
            b"CONTINUE  'This tests that bytes work with CONTINUE cards too.'                "
        )

        card = fits.Card.fromstring(long_card_bytes)

        assert card.keyword == 'LONGSTR'
        assert isinstance(card.value, str)
        assert len(card.value) > 68  # Longer than single card value

    def test_header_and_card_consistency(self):
        """Test that Header.fromstring and Card.fromstring handle bytes consistently."""
        # Create a card as both bytes and string
        card_bytes = b'AUTHOR  = \'John Doe\'           / Author of the data                             '
        card_str = 'AUTHOR  = \'John Doe\'           / Author of the data                             '

        # Parse with Card.fromstring
        card_from_bytes = fits.Card.fromstring(card_bytes)
        card_from_str = fits.Card.fromstring(card_str)

        # Both should produce identical results
        assert card_from_bytes.keyword == card_from_str.keyword
        assert card_from_bytes.value == card_from_str.value
        assert card_from_bytes.comment == card_from_str.comment

        # Create a header with both
        header_bytes = card_bytes
        header_str = card_str

        header_from_bytes = fits.Header.fromstring(header_bytes)
        header_from_str = fits.Header.fromstring(header_str)

        # Both headers should be identical
        assert header_from_bytes['AUTHOR'] == header_from_str['AUTHOR']
        assert header_from_bytes.comments['AUTHOR'] == header_from_str.comments['AUTHOR']
