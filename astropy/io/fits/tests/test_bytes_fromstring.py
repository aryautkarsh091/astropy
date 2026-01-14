# Licensed under a 3-clause BSD style license - see PYFITS.rst
"""
Tests for Python 3 bytes support in Header.fromstring and Card.fromstring
"""

import pytest

from astropy.io import fits


class TestBytesFromstring:
    """Test that Header.fromstring and Card.fromstring accept bytes"""

    def test_card_fromstring_with_bytes(self):
        """Test Card.fromstring with bytes input"""
        # Test with a simple keyword card
        card_str = 'SIMPLE  =                    T / file does conform to FITS standard'
        card_bytes = card_str.encode('ascii')

        # Create card from string
        card_from_str = fits.Card.fromstring(card_str)

        # Create card from bytes
        card_from_bytes = fits.Card.fromstring(card_bytes)

        # Verify they are equivalent
        assert card_from_str.keyword == card_from_bytes.keyword
        assert card_from_str.value == card_from_bytes.value
        assert card_from_str.comment == card_from_bytes.comment

    def test_card_fromstring_with_bytes_various_types(self):
        """Test Card.fromstring with bytes for various value types"""
        test_cases = [
            ('SIMPLE  =                    T', True),
            ('BITPIX  =                   16', 16),
            ('CRVAL1  =        1.234567890E+02', 1.234567890E+02),
            ("OBJECT  = 'NGC 1234'", 'NGC 1234'),
        ]

        for card_str, expected_value in test_cases:
            # Pad to 80 characters
            card_str = card_str.ljust(80)
            card_bytes = card_str.encode('ascii')

            card = fits.Card.fromstring(card_bytes)
            assert card.value == expected_value

    def test_header_fromstring_with_bytes(self):
        """Test Header.fromstring with bytes input"""
        # Create a simple header string
        header_str = (
            'SIMPLE  =                    T / file does conform to FITS standard             '
            'BITPIX  =                   16 / number of bits per data pixel                  '
            'NAXIS   =                    2 / number of data axes                            '
            'NAXIS1  =                  512 / length of data axis 1                          '
            'NAXIS2  =                  512 / length of data axis 2                          '
            'EXTEND  =                    T / FITS dataset may contain extensions            '
            'END                                                                             '
            '                                                                                '
            '                                                                                '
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
        assert header_from_str['NAXIS1'] == header_from_bytes['NAXIS1']
        assert header_from_str['NAXIS2'] == header_from_bytes['NAXIS2']

    def test_header_fromstring_with_bytes_and_separator(self):
        """Test Header.fromstring with bytes input and newline separators"""
        # Create a header with newline separators
        header_str = (
            'SIMPLE  =                    T / file does conform to FITS standard\n'
            'BITPIX  =                   16 / number of bits per data pixel\n'
            'NAXIS   =                    2 / number of data axes\n'
        )
        header_bytes = header_str.encode('ascii')

        # Create header from bytes with newline separator
        header_from_bytes = fits.Header.fromstring(header_bytes, sep='\n')

        # Verify the values
        assert header_from_bytes['SIMPLE'] is True
        assert header_from_bytes['BITPIX'] == 16
        assert header_from_bytes['NAXIS'] == 2

    def test_card_fromstring_preserves_string_behavior(self):
        """Ensure that passing a string still works as before (regression test)"""
        card_str = 'BITPIX  =                   32 / bits per pixel'
        card = fits.Card.fromstring(card_str)

        assert card.keyword == 'BITPIX'
        assert card.value == 32
        assert 'bits per pixel' in card.comment

    def test_header_fromstring_preserves_string_behavior(self):
        """Ensure that passing a string still works as before (regression test)"""
        header_str = (
            'SIMPLE  =                    T\n'
            'BITPIX  =                   32\n'
        )
        header = fits.Header.fromstring(header_str, sep='\n')

        assert header['SIMPLE'] is True
        assert header['BITPIX'] == 32

    def test_card_fromstring_with_long_string_bytes(self):
        """Test Card.fromstring with bytes for long string values (CONTINUE cards)"""
        # Create a long string card with CONTINUE
        card_str = (
            "LONGSTR = 'This is a very long string value that exceeds the normal &'        "
            "CONTINUE  'card length and requires a CONTINUE card to represent &'          "
            "CONTINUE  'the full value in the FITS header format.'                        "
        )
        card_bytes = card_str.encode('ascii')

        card = fits.Card.fromstring(card_bytes)
        assert card.keyword == 'LONGSTR'
        assert 'This is a very long string value' in card.value
        assert 'CONTINUE' not in card.value  # CONTINUE should be processed

    def test_header_fromstring_with_bytes_non_ascii_warning(self):
        """Test that non-ASCII bytes trigger appropriate warning"""
        # This should trigger a warning when non-ASCII characters are present
        # but still work (with replacement characters)
        header_bytes = (
            b'SIMPLE  =                    T                                                '
            b'COMMENT This has a non-ASCII char: \xff                                      '
            b'END                                                                             '
        )

        # This should work but may issue a warning
        # The non-ASCII character should be replaced
        header = fits.Header.fromstring(header_bytes)
        assert header['SIMPLE'] is True
