"""
Tests for the fix of inconsistent double single-quote handling in FITS cards.

This module tests the fix for the issue where double single quotes ('') at the
end or middle of string values were sometimes incorrectly transformed into single
quotes (') when a card was converted to a string and then parsed back.

The issue occurred when string values were at specific lengths that caused them
to be split across CONTINUE cards at positions that would separate an escaped
quote sequence.
"""

import pytest
from astropy.io import fits


class TestCardDoubleQuoteHandling:
    """Test cases for double single-quote handling in FITS cards."""

    def test_double_quote_at_end_various_lengths(self):
        """
        Test that double single-quotes at the end of values are preserved
        across various string lengths, including those that trigger CONTINUE cards.

        This is the first test case from the original bug report.
        """
        for n in range(60, 70):
            value = "x" * n + "''"
            card1 = fits.Card('CONFIG', value)
            card2 = fits.Card.fromstring(str(card1))

            assert card1.value == card2.value, (
                f"Failed at n={n}: expected {repr(card1.value)}, "
                f"got {repr(card2.value)}"
            )

    def test_double_quote_in_middle_various_lengths(self):
        """
        Test that double single-quotes in the middle of values are preserved
        across various string lengths.

        This is the second test case from the original bug report.
        """
        for n in range(50, 70):
            value = "x" * n + "''" + "x" * 10
            card1 = fits.Card('CONFIG', value)
            card2 = fits.Card.fromstring(str(card1))

            assert card1.value == card2.value, (
                f"Failed at n={n}: expected {repr(card1.value)}, "
                f"got {repr(card2.value)}"
            )

    def test_multiple_double_quotes(self):
        """
        Test values with multiple double single-quote sequences.
        """
        test_values = [
            "a" * 30 + "''" + "b" * 30 + "''",
            "x" * 60 + "''" + "''" + "y" * 5,
            "''" * 20,  # Many consecutive empty string representations
            "'" + "x" * 50 + "''",  # Single quote followed by double quote
            "x" * 50 + "''" + "y" * 50,  # Double quote in very long string
        ]

        for value in test_values:
            card1 = fits.Card('CONFIG', value)
            card2 = fits.Card.fromstring(str(card1))

            assert card1.value == card2.value, (
                f"Failed for value {repr(value)}: expected {repr(card1.value)}, "
                f"got {repr(card2.value)}"
            )

    def test_empty_string(self):
        """
        Test that empty strings ('') are handled correctly.
        """
        card1 = fits.Card('CONFIG', '')
        card2 = fits.Card.fromstring(str(card1))

        assert card1.value == card2.value
        assert card2.value == ''

    def test_single_quote_patterns(self):
        """
        Test various patterns of single quotes to ensure escaping works correctly.
        """
        test_values = [
            "'",  # Single quote
            "''",  # Double quote (empty string)
            "'''",  # Three quotes (empty string + single quote)
            "''''",  # Four quotes (two empty strings)
            "test'value",  # Single quote in middle
            "test''value",  # Double quote in middle
            "test'''value",  # Three quotes in middle
        ]

        for value in test_values:
            card1 = fits.Card('CONFIG', value)
            card2 = fits.Card.fromstring(str(card1))

            assert card1.value == card2.value, (
                f"Failed for value {repr(value)}: expected {repr(card1.value)}, "
                f"got {repr(card2.value)}"
            )

    def test_quote_at_continue_boundary(self):
        """
        Test that quotes at CONTINUE card boundaries are handled correctly.

        This specifically tests the case where _words_group would split in the
        middle of an escaped quote sequence.
        """
        # These lengths are chosen to put quotes at split boundaries
        critical_lengths = [65, 66, 67, 68, 69]

        for n in critical_lengths:
            # Test with quotes at the end
            value = "x" * n + "''"
            card1 = fits.Card('CONFIG', value)
            card2 = fits.Card.fromstring(str(card1))

            assert card1.value == card2.value, (
                f"Failed at critical length n={n}: "
                f"expected {repr(card1.value)}, got {repr(card2.value)}"
            )

    def test_long_string_with_quotes(self):
        """
        Test very long strings with quotes that definitely use CONTINUE cards.
        """
        # Create a value that's definitely long enough for CONTINUE cards
        value = "x" * 100 + "''" + "y" * 100

        card1 = fits.Card('LONGKEY', value)
        card2 = fits.Card.fromstring(str(card1))

        assert card1.value == card2.value
        # Verify that CONTINUE cards were actually used
        assert len(str(card1)) > 80
