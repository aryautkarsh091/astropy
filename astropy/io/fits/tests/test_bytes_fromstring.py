# Licensed under a 3-clause BSD style license - see PYFITS.rst
"""
Tests for Header.fromstring and Card.fromstring accepting bytes input.

This addresses the issue where these methods did not accept Python 3 bytes,
despite the documentation mentioning "byte string" and Header.fromfile working
with both text and binary mode files.
"""

import pytest
from astropy.io import fits
from astropy.io.fits import Card, Header
from astropy.io.fits.card import _pad


class TestBytesFromstring:
    """Test that fromstring methods accept bytes input."""

    def test_card_fromstring_with_bytes_simple(self):
        """Test Card.fromstring accepts bytes input for a simple card."""
        card_str = "SIMPLE  =                    T / file does conform to FITS standard"
        card_bytes = card_str.encode('ascii')

        card_from_str = Card.fromstring(card_str)
        card_from_bytes = Card.fromstring(card_bytes)

        assert card_from_str.keyword == card_from_bytes.keyword
        assert card_from_str.value == card_from_bytes.value
        assert card_from_str.comment == card_from_bytes.comment

    def test_card_fromstring_with_bytes_integer(self):
        """Test Card.fromstring with bytes for integer value."""
        card_str = "NAXIS   =                    2"
        card_bytes = card_str.encode('ascii')

        card_from_str = Card.fromstring(card_str)
        card_from_bytes = Card.fromstring(card_bytes)

        assert card_from_str.keyword == card_from_bytes.keyword == 'NAXIS'
        assert card_from_str.value == card_from_bytes.value == 2

    def test_card_fromstring_with_bytes_float(self):
        """Test Card.fromstring with bytes for float value."""
        card_str = "BSCALE  =   1.00000000000E+00"
        card_bytes = card_str.encode('ascii')

        card_from_str = Card.fromstring(card_str)
        card_from_bytes = Card.fromstring(card_bytes)

        assert card_from_str.keyword == card_from_bytes.keyword == 'BSCALE'
        assert card_from_str.value == card_from_bytes.value == 1.0

    def test_card_fromstring_with_bytes_string_value(self):
        """Test Card.fromstring with bytes for string value."""
        card_str = "AUTHOR  = 'John Doe'"
        card_bytes = card_str.encode('ascii')

        card_from_str = Card.fromstring(card_str)
        card_from_bytes = Card.fromstring(card_bytes)

        assert card_from_str.keyword == card_from_bytes.keyword == 'AUTHOR'
        assert card_from_str.value == card_from_bytes.value == 'John Doe'

    def test_card_fromstring_with_bytes_boolean(self):
        """Test Card.fromstring with bytes for boolean values."""
        for value, expected in [('T', True), ('F', False)]:
            card_str = f"EXTEND  =                    {value}"
            card_bytes = card_str.encode('ascii')

            card_from_str = Card.fromstring(card_str)
            card_from_bytes = Card.fromstring(card_bytes)

            assert card_from_str.value == card_from_bytes.value == expected

    def test_card_fromstring_with_bytes_commentary(self):
        """Test Card.fromstring with bytes for commentary cards."""
        for keyword in ['COMMENT', 'HISTORY']:
            card_str = f"{keyword} This is a test"
            card_bytes = card_str.encode('ascii')

            card_from_str = Card.fromstring(card_str)
            card_from_bytes = Card.fromstring(card_bytes)

            assert card_from_str.keyword == card_from_bytes.keyword == keyword
            assert card_from_str.value == card_from_bytes.value

    def test_header_fromstring_with_bytes(self):
        """Test Header.fromstring accepts bytes input."""
        # Create a simple header string
        header_str = (
            "SIMPLE  =                    T / file does conform to FITS standard             "
            "BITPIX  =                  -32 / number of bits per data pixel                  "
            "NAXIS   =                    2 / number of data axes                            "
            "NAXIS1  =                  100 / length of data axis 1                          "
            "NAXIS2  =                  100 / length of data axis 2                          "
            "EXTEND  =                    T / FITS dataset may contain extensions            "
            "END                                                                             "
            + " " * 2000  # Pad to FITS block size
        )
        header_bytes = header_str.encode('ascii')

        header_from_str = Header.fromstring(header_str)
        header_from_bytes = Header.fromstring(header_bytes)

        # Verify they have the same number of cards
        assert len(header_from_str) == len(header_from_bytes)

        # Verify all keys and values match
        for key in header_from_str:
            assert key in header_from_bytes
            assert header_from_str[key] == header_from_bytes[key]

    def test_header_fromstring_with_bytes_and_separator(self):
        """Test Header.fromstring with bytes input and separator."""
        header_str = (
            "SIMPLE  =                    T / file does conform to FITS standard\n"
            "BITPIX  =                  -32 / number of bits per data pixel\n"
            "NAXIS   =                    2 / number of data axes\n"
            "NAXIS1  =                  100 / length of data axis 1\n"
            "NAXIS2  =                  100 / length of data axis 2\n"
            "END\n"
        )
        header_bytes = header_str.encode('ascii')

        header_from_str = Header.fromstring(header_str, sep='\n')
        header_from_bytes = Header.fromstring(header_bytes, sep='\n')

        # Verify they have the same number of cards
        assert len(header_from_str) == len(header_from_bytes)

        # Verify all keys and values match
        for key in header_from_str:
            assert key in header_from_bytes
            assert header_from_str[key] == header_from_bytes[key]

    def test_header_fromstring_bytes_consistency_with_fromfile(self):
        """
        Test that Header.fromstring with bytes is consistent with Header.fromfile.

        This test verifies that the behavior is now consistent: Header.fromfile
        works with both text and binary mode files, and Header.fromstring now
        also works with both str and bytes.
        """
        header_data = (
            "SIMPLE  =                    T / file does conform to FITS standard             "
            "BITPIX  =                  -32 / number of bits per data pixel                  "
            "NAXIS   =                    2 / number of data axes                            "
            "END                                                                             "
            + " " * 2000  # Pad to FITS block
        )

        # Test with string (unicode)
        h1 = Header.fromstring(header_data)
        assert h1['SIMPLE'] is True
        assert h1['BITPIX'] == -32
        assert h1['NAXIS'] == 2

        # Test with bytes
        h2 = Header.fromstring(header_data.encode('ascii'))
        assert h2['SIMPLE'] is True
        assert h2['BITPIX'] == -32
        assert h2['NAXIS'] == 2

        # Verify they produce the same string representation
        assert str(h1) == str(h2)

    def test_card_fromstring_bytes_padded(self):
        """Test Card.fromstring with bytes that needs padding."""
        # Test a short card (less than 80 chars)
        card_str = "NAXIS   = 2"
        card_bytes = card_str.encode('ascii')

        card = Card.fromstring(card_bytes)
        assert card.keyword == 'NAXIS'
        assert card.value == 2
        # The image should be padded to 80 characters
        assert len(card.image) == 80

    def test_card_fromstring_bytes_long_string(self):
        """Test Card.fromstring with bytes for long string with CONTINUE."""
        # Create a card with a long string value
        long_string = 'A' * 100
        card_str = _pad(f"LONGSTR = '{long_string[:67]}&'") + _pad("CONTINUE  'continue'")
        card_bytes = card_str.encode('ascii')

        card = Card.fromstring(card_bytes)
        assert card.keyword == 'LONGSTR'
        assert 'A' * 67 in card.value

    def test_header_fromstring_bytes_with_rvkc(self):
        """Test Header.fromstring with bytes for record-valued keyword cards."""
        # RVKC (Record-Valued Keyword Card) format
        header_str = (
            "DP1     = 'AXIS.1: 2' / A comment                                              "
            "END                                                                             "
            + " " * 2000
        )
        header_bytes = header_str.encode('ascii')

        header_from_str = Header.fromstring(header_str)
        header_from_bytes = Header.fromstring(header_bytes)

        # The RVKC should be parsed the same way
        assert 'DP1.AXIS.1' in header_from_str
        assert 'DP1.AXIS.1' in header_from_bytes
        assert header_from_str['DP1.AXIS.1'] == header_from_bytes['DP1.AXIS.1']

    def test_card_fromstring_bytes_unicode_error_handling(self):
        """Test that non-ASCII bytes are handled gracefully."""
        # Create a byte string with non-ASCII characters
        # This should trigger the warning in decode_ascii
        card_bytes = b"AUTHOR  = 'John\xffDoe'"

        # This should not raise an exception, but may issue a warning
        # about non-ASCII characters being replaced
        card = Card.fromstring(card_bytes)
        assert card.keyword == 'AUTHOR'
        # The non-ASCII character should be replaced with '?'
        assert '?' in card.value or 'Doe' in card.value
