"""
Test for double single-quote ('') handling in FITS cards.

This tests the fix for the issue where strings ending with '' (representing
an empty string or escaped quote) were sometimes incorrectly parsed when
the card required CONTINUE cards.
"""

import pytest

from astropy.io.fits import Card


class TestDoubleQuoteBug:
    """Tests for the double single-quote bug fix."""

    def test_double_quote_at_end_various_lengths(self):
        """
        Test that double quotes at the end of strings are preserved
        across round-trip formatting for various string lengths.

        This is the primary test case from the bug report.
        """
        for n in range(60, 70):
            original_value = "x" * n + "''"
            card1 = Card('CONFIG', original_value)
            card_str = str(card1)
            card2 = Card.fromstring(card_str)

            assert card1.value == card2.value, (
                f"Failed for n={n}: original={repr(card1.value[-20:])}, "
                f"parsed={repr(card2.value[-20:])}"
            )

    def test_double_quote_in_middle_various_lengths(self):
        """
        Test that double quotes in the middle of strings are preserved
        across round-trip formatting for various string lengths.

        This is the secondary test case from the bug report.
        """
        for n in range(50, 70):
            original_value = "x" * n + "''" + "x" * 10
            card1 = Card('CONFIG', original_value)
            card_str = str(card1)
            card2 = Card.fromstring(card_str)

            assert card1.value == card2.value, (
                f"Failed for n={n}: original={repr(card1.value[n-5:n+15])}, "
                f"parsed={repr(card2.value[n-5:n+15])}"
            )

    def test_multiple_double_quote_sequences(self):
        """Test strings with multiple '' sequences."""
        test_values = [
            "x" * 60 + "''" + "y" * 5 + "''" + "z" * 5,  # two '' sequences
            "x" * 65 + "'''",  # three quotes at end
            "x" * 64 + "''''",  # four quotes at end
            "x" * 63 + "'''''",  # five quotes at end
        ]

        for value in test_values:
            card1 = Card('CONFIG', value)
            card_str = str(card1)
            card2 = Card.fromstring(card_str)

            assert card1.value == card2.value, (
                f"Failed for value ending with {repr(value[-10:])}"
            )

    def test_edge_cases(self):
        """Test edge cases with quotes."""
        test_values = [
            "",  # empty string
            "''",  # just double quote
            "x" * 100 + "''",  # very long string with ''
            "'" * 10,  # many quotes
            "x'y'z'",  # single quotes throughout
        ]

        for value in test_values:
            card1 = Card('CONFIG', value)
            card_str = str(card1)
            card2 = Card.fromstring(card_str)

            assert card1.value == card2.value, (
                f"Failed for value={repr(value)}"
            )

    def test_quote_sequences_at_split_boundary(self):
        """
        Test that quote sequences are handled correctly when they fall
        exactly at the boundary where _words_group splits the string.

        This specifically tests the fix that ensures no word ends with
        an odd number of quotes.
        """
        # These specific lengths were problematic before the fix
        # because _words_group would split in the middle of quote sequences
        problematic_lengths = [64, 66]

        for n in problematic_lengths:
            original_value = "x" * n + "''"
            card1 = Card('CONFIG', original_value)
            card_str = str(card1)
            card2 = Card.fromstring(card_str)

            assert card1.value == card2.value, (
                f"Failed for n={n} (problematic length): "
                f"original={repr(card1.value)}, parsed={repr(card2.value)}"
            )
