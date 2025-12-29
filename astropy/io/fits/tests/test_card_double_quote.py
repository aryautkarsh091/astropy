"""
Tests for the double single-quote ('') management in FITS Card.

This tests the fix for GitHub issue where double single-quotes ('') were
inconsistently handled when card values were converted to strings and parsed back.
"""
import pytest

from astropy.io import fits


class TestCardDoubleQuote:
    """Test that double single-quotes are handled correctly in FITS cards."""

    def test_double_quote_at_end_of_value(self):
        """
        Test that double single-quotes at the end of a value are preserved
        during round-trip (create card -> convert to string -> parse back).
        """
        # Test various lengths where the issue was observed
        for n in range(60, 70):
            card1 = fits.Card('CONFIG', "x" * n + "''")
            card2 = fits.Card.fromstring(str(card1))
            assert card1.value == card2.value, (
                f"Failed for n={n}: expected {card1.value!r}, "
                f"got {card2.value!r}"
            )

    def test_double_quote_in_middle_of_value(self):
        """
        Test that double single-quotes in the middle of a value are preserved
        during round-trip.
        """
        for n in range(50, 70):
            card1 = fits.Card('CONFIG', "x" * n + "''" + "x" * 10)
            card2 = fits.Card.fromstring(str(card1))
            assert card1.value == card2.value, (
                f"Failed for n={n}: expected {card1.value!r}, "
                f"got {card2.value!r}"
            )

    def test_multiple_double_quotes(self):
        """Test that multiple pairs of double single-quotes are preserved."""
        test_cases = [
            "test''value''with''quotes",
            "''start",
            "end''",
            "''",
            "x" * 50 + "''" + "y" * 50,
            "a''b''c''d''e",
        ]
        for value in test_cases:
            card1 = fits.Card('TEST', value)
            card2 = fits.Card.fromstring(str(card1))
            assert card1.value == card2.value, (
                f"Failed for value {value!r}: expected {card1.value!r}, "
                f"got {card2.value!r}"
            )

    def test_single_quote_in_value(self):
        """
        Test that single quotes (which get escaped to '') are handled correctly.
        """
        # A value containing a literal single quote
        value = "This string has a ' quote"
        card1 = fits.Card('TEST', value)
        card2 = fits.Card.fromstring(str(card1))
        assert card1.value == card2.value

    def test_long_string_with_double_quotes(self):
        """
        Test that long strings requiring CONTINUE cards handle double quotes.
        """
        # Create a long string with double quotes that will require CONTINUE cards
        value = "x" * 100 + "''" + "y" * 100
        card1 = fits.Card('LONGSTR', value)
        card2 = fits.Card.fromstring(str(card1))
        assert card1.value == card2.value

    def test_edge_case_lengths_with_double_quotes(self):
        """
        Test specific lengths where the string splitting might occur
        near the double quote boundary.
        """
        # These are specific lengths where the issue was more likely to occur
        problematic_lengths = [64, 65, 66, 67, 68]
        for length in problematic_lengths:
            # Test with '' at the end
            card1 = fits.Card('TEST', "x" * length + "''")
            card2 = fits.Card.fromstring(str(card1))
            assert card1.value == card2.value, (
                f"Failed for length {length} with '' at end"
            )

            # Test with '' in the middle
            card1 = fits.Card('TEST', "x" * (length // 2) + "''" + "x" * (length // 2))
            card2 = fits.Card.fromstring(str(card1))
            assert card1.value == card2.value, (
                f"Failed for length {length} with '' in middle"
            )
