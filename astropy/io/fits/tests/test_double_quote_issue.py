"""
Tests for double single-quote ('') handling in FITS Card.

This tests the fix for the issue where double single-quotes were incorrectly
handled when they appeared at specific positions in long strings that require
CONTINUE cards.
"""

import pytest
from astropy.io import fits


class TestDoubleQuoteHandling:
    """Test handling of double single-quotes in FITS cards."""

    def test_double_quote_at_end_of_string(self):
        """
        Test that double single-quotes at the end of strings are preserved
        correctly through the format/parse cycle.

        This is a regression test for the issue where strings ending with ''
        would lose one of the quotes after being formatted and parsed back,
        particularly when the string was long enough to require CONTINUE cards.
        """
        # Test various lengths that trigger different splitting behaviors
        for n in range(60, 70):
            card1 = fits.Card('CONFIG', "x" * n + "''")
            card2 = fits.Card.fromstring(str(card1))

            assert card1.value == card2.value, (
                f"Failed for n={n}: "
                f"original={card1.value!r}, "
                f"parsed={card2.value!r}"
            )

    def test_double_quote_in_middle_of_string(self):
        """
        Test that double single-quotes in the middle of strings are preserved
        correctly through the format/parse cycle.
        """
        # Test various lengths with '' in the middle
        for n in range(50, 70):
            card1 = fits.Card('CONFIG', "x" * n + "''" + "x" * 10)
            card2 = fits.Card.fromstring(str(card1))

            assert card1.value == card2.value, (
                f"Failed for n={n}: "
                f"original={card1.value!r}, "
                f"parsed={card2.value!r}"
            )

    def test_multiple_double_quotes(self):
        """Test strings with multiple double single-quotes."""
        test_cases = [
            "''",           # Just two quotes
            "''''",         # Four quotes (two pairs)
            "''''''",       # Six quotes (three pairs)
            "x''y''z",      # Multiple quotes in middle
            "''x",          # Quotes at start
            "x''",          # Quotes at end
            "x" * 65 + "''",  # Long string ending with quotes
            "x" * 30 + "''" + "y" * 30,  # Long string with quotes in middle
        ]

        for value in test_cases:
            card1 = fits.Card('TEST', value)
            card2 = fits.Card.fromstring(str(card1))

            assert card1.value == card2.value, (
                f"Failed for value={value!r}: "
                f"original={card1.value!r}, "
                f"parsed={card2.value!r}"
            )

    def test_empty_string_with_quotes(self):
        """Test edge case of strings that are only quotes."""
        test_cases = [
            "''",      # Two quotes
            "''''",    # Four quotes
            "''''''",  # Six quotes
        ]

        for value in test_cases:
            card1 = fits.Card('TEST', value)
            card2 = fits.Card.fromstring(str(card1))

            assert card1.value == card2.value, (
                f"Failed for value={value!r}: "
                f"original={card1.value!r}, "
                f"parsed={card2.value!r}"
            )

    def test_long_string_with_quotes_at_split_boundary(self):
        """
        Test that quotes at or near the split boundary are handled correctly.

        The bug occurred when the _words_group function split the escaped
        string in a way that separated a pair of escaped quotes ('').
        """
        # Test strings where the '' falls at various positions relative to
        # the 67-character split boundary
        for offset in range(-3, 4):
            # Position the '' near the 67-char boundary
            # (accounting for escaping, '' becomes '''' in the formatted string)
            n = 65 + offset
            if n > 0:
                card1 = fits.Card('TEST', "x" * n + "''")
                card2 = fits.Card.fromstring(str(card1))

                assert card1.value == card2.value, (
                    f"Failed for offset={offset}, n={n}: "
                    f"original={card1.value!r}, "
                    f"parsed={card2.value!r}"
                )
