"""
Tests for bytes support in Header.fromstring and Card.fromstring.

This test file verifies that both Header.fromstring and Card.fromstring
can accept Python 3 bytes objects in addition to str objects.
"""
import pytest
from astropy.io import fits


class TestBytesSupport:
    """Test that Header and Card fromstring methods accept bytes."""

    def test_card_fromstring_with_bytes(self):
        """Test Card.fromstring accepts bytes."""
        card_str = "SIMPLE  =                    T / file does conform to FITS standard"
        card_bytes = card_str.encode('ascii')

        # Create card from string
        card_from_str = fits.Card.fromstring(card_str)

        # Create card from bytes
        card_from_bytes = fits.Card.fromstring(card_bytes)

        # Verify they are equivalent
        assert card_from_str.keyword == card_from_bytes.keyword
        assert card_from_str.value == card_from_bytes.value
        assert card_from_str.comment == card_from_bytes.comment

    def test_card_fromstring_with_unicode(self):
        """Test Card.fromstring still works with unicode strings."""
        card_str = "BITPIX  =                    8 / number of bits per data pixel"
        card = fits.Card.fromstring(card_str)

        assert card.keyword == 'BITPIX'
        assert card.value == 8
        assert 'bits' in card.comment

    def test_header_fromstring_with_bytes(self):
        """Test Header.fromstring accepts bytes."""
        # Create a simple header string (must be multiple of 2880 bytes)
        header_str = (
            "SIMPLE  =                    T / file does conform to FITS standard             "
            "BITPIX  =                    8 / number of bits per data pixel                  "
            "NAXIS   =                    0 / number of data axes                            "
            "EXTEND  =                    T / FITS dataset may contain extensions            "
            "END                                                                             "
            + " " * 2480  # Padding to 2880 bytes
        )
        header_bytes = header_str.encode('ascii')

        # Create header from string
        header_from_str = fits.Header.fromstring(header_str)

        # Create header from bytes
        header_from_bytes = fits.Header.fromstring(header_bytes)

        # Verify they are equivalent
        assert len(header_from_str) == len(header_from_bytes)
        assert header_from_str['SIMPLE'] == header_from_bytes['SIMPLE']
        assert header_from_str['BITPIX'] == header_from_bytes['BITPIX']
        assert header_from_str['NAXIS'] == header_from_bytes['NAXIS']

    def test_header_fromstring_with_bytes_and_separator(self):
        """Test Header.fromstring with bytes and separator."""
        header_str = (
            "SIMPLE  =                    T / file does conform to FITS standard\n"
            "BITPIX  =                    8 / number of bits per data pixel\n"
            "NAXIS   =                    0 / number of data axes\n"
            "END"
        )
        header_bytes = header_str.encode('ascii')

        # Create header from bytes with newline separator
        header = fits.Header.fromstring(header_bytes, sep='\n')

        assert header['SIMPLE'] is True
        assert header['BITPIX'] == 8
        assert header['NAXIS'] == 0

    def test_card_fromstring_with_continue(self):
        """Test Card.fromstring with bytes for long strings (CONTINUE)."""
        # A long string card with CONTINUE
        card_str = (
            "COMMENT This is a very long comment that would span multiple lines in a      "
            "CONTINUE  'normal FITS file but here we are just testing bytes support'      "
        )
        card_bytes = card_str.encode('ascii')

        # Should work with both string and bytes
        card_from_str = fits.Card.fromstring(card_str)
        card_from_bytes = fits.Card.fromstring(card_bytes)

        # Both should parse successfully (exact values depend on CONTINUE handling)
        assert card_from_str.keyword == card_from_bytes.keyword

    def test_header_fromstring_with_non_ascii_bytes_replaced(self):
        """Test that non-ASCII bytes are handled gracefully."""
        # Create a header with a non-ASCII byte (which should be replaced)
        header_bytes = b"SIMPLE  =                    T / test with \xff character             "
        header_bytes += b" " * (2880 - len(header_bytes))

        # This should not raise an exception; non-ASCII chars should be replaced
        header = fits.Header.fromstring(header_bytes)

        # The header should parse, even if the non-ASCII char is replaced
        assert 'SIMPLE' in header

    def test_card_fromstring_short_card_with_bytes(self):
        """Test Card.fromstring with bytes for a short card."""
        card_str = "NAXIS   =                    0"
        card_bytes = card_str.encode('ascii')

        card = fits.Card.fromstring(card_bytes)

        assert card.keyword == 'NAXIS'
        assert card.value == 0
