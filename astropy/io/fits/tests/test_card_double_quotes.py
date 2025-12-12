"""
Tests for double single-quote ('') handling in FITS Cards, especially
when they appear at CONTINUE card boundaries.

This is a regression test for the issue where double single-quotes at the
end of long strings were incorrectly converted to single quotes when the
card was parsed back from its string representation.
"""

import pytest

from astropy.io import fits


class TestCardDoubleSingleQuotes:
    """Test handling of double single-quotes in FITS cards."""

    def test_double_quotes_at_end_of_long_string(self):
        """
        Test that double single-quotes at the end of a long string value
        are preserved when the card is converted to string and back.

        This tests various lengths around the CONTINUE card boundary (67 chars).
        """
        for n in range(60, 70):
            card1 = fits.Card("CONFIG", "x" * n + "''")
            card2 = fits.Card.fromstring(str(card1))
            assert card1.value == card2.value, (
                f"Failed for length {n}: "
                f"card1.value={repr(card1.value)}, "
                f"card2.value={repr(card2.value)}"
            )

    def test_double_quotes_in_middle_of_long_string(self):
        """
        Test that double single-quotes in the middle of a long string value
        are preserved across CONTINUE card boundaries.
        """
        for n in range(50, 70):
            card1 = fits.Card("CONFIG", "x" * n + "''" + "x" * 10)
            card2 = fits.Card.fromstring(str(card1))
            assert card1.value == card2.value, (
                f"Failed for length {n}: "
                f"card1.value={repr(card1.value[-20:])}, "
                f"card2.value={repr(card2.value[-20:])}"
            )

    def test_multiple_double_quotes_in_long_string(self):
        """
        Test that multiple double single-quotes are preserved in long strings.
        """
        # String with multiple '' scattered throughout
        value = "x" * 30 + "''" + "y" * 30 + "''" + "z" * 20
        card1 = fits.Card("TESTKEY", value)
        card2 = fits.Card.fromstring(str(card1))
        assert card1.value == card2.value

    def test_double_quotes_at_continue_boundary(self):
        """
        Test the specific case where '' falls exactly at a CONTINUE boundary.

        With value_length=67 in _format_long_image(), a string of 65 x's + ''
        (which becomes 65 x's + '''' when escaped) will have the '''' split
        across cards.
        """
        # This specific length triggers the bug
        value = "x" * 65 + "''"
        card1 = fits.Card("CONFIG", value)
        card_str = str(card1)

        # The card should span multiple 80-char chunks if it's a CONTINUE card
        if len(card_str) > 80:
            # Verify it's actually using CONTINUE cards
            assert "CONTINUE" in card_str

        card2 = fits.Card.fromstring(card_str)
        assert card1.value == card2.value, (
            f"card1.value={repr(card1.value)}, "
            f"card2.value={repr(card2.value)}, "
            f"card_str={repr(card_str)}"
        )

    def test_single_quote_in_short_string(self):
        """
        Test that single quotes (not pairs) work correctly in short strings.
        This is a baseline test to ensure we didn't break the normal case.
        """
        card1 = fits.Card("KEY", "don't")
        card2 = fits.Card.fromstring(str(card1))
        assert card1.value == card2.value
        assert card2.value == "don't"

    def test_double_quotes_in_short_string(self):
        """
        Test that double single-quotes work correctly in short strings
        (no CONTINUE cards needed).
        """
        card1 = fits.Card("KEY", "test''value")
        card2 = fits.Card.fromstring(str(card1))
        assert card1.value == card2.value
        assert card2.value == "test''value"

    def test_empty_string_roundtrip(self):
        """
        Test that empty strings (represented as '' in FITS) work correctly.
        """
        card1 = fits.Card("EMPTY", "")
        card2 = fits.Card.fromstring(str(card1))
        assert card1.value == card2.value
        assert card2.value == ""

    def test_string_ending_with_single_quote(self):
        """
        Test strings ending with a single quote (as '', escaped as '''').
        """
        card1 = fits.Card("KEY", "value'")
        card2 = fits.Card.fromstring(str(card1))
        assert card1.value == card2.value
        assert card2.value == "value'"

    def test_long_string_ending_with_single_quote(self):
        """
        Test long strings ending with a single quote.
        """
        value = "x" * 65 + "'"
        card1 = fits.Card("KEY", value)
        card2 = fits.Card.fromstring(str(card1))
        assert card1.value == card2.value

    def test_consecutive_double_quotes(self):
        """
        Test strings with consecutive double quote sequences.
        """
        # This represents the string: test''''more
        # Which in FITS is escaped as: test''''''''more
        value = "test''''more"
        card1 = fits.Card("KEY", value)
        card2 = fits.Card.fromstring(str(card1))
        assert card1.value == card2.value
        assert card2.value == "test''''more"

    def test_long_string_with_consecutive_double_quotes(self):
        """
        Test long strings with consecutive double quote sequences.
        """
        value = "x" * 60 + "''''" + "y" * 10
        card1 = fits.Card("KEY", value)
        card2 = fits.Card.fromstring(str(card1))
        assert card1.value == card2.value
