"""
Test for double single-quote ('') management in FITS Card.
This test reproduces the issue described in the bug report.
"""

import pytest
from astropy.io import fits


class TestDoubleQuoteHandling:
    """Test cases for handling double single quotes in FITS cards."""

    def test_double_quote_at_end_short_string(self):
        """Test that double quotes at the end of short strings work correctly."""
        for n in range(60, 65):
            card1 = fits.Card('CONFIG', "x" * n + "''")
            card2 = fits.Card.fromstring(str(card1))
            assert card1.value == card2.value, f"Mismatch at n={n}"

    def test_double_quote_at_end_long_string(self):
        """Test that double quotes at the end of long strings work correctly."""
        # These cases are known to fail in the original bug report
        for n in range(65, 70):
            card1 = fits.Card('CONFIG', "x" * n + "''")
            card2 = fits.Card.fromstring(str(card1))
            assert card1.value == card2.value, (
                f"Mismatch at n={n}: "
                f"expected {card1.value!r}, got {card2.value!r}"
            )

    def test_double_quote_in_middle_of_string(self):
        """Test that double quotes in the middle of long strings work correctly."""
        for n in range(50, 70):
            card1 = fits.Card('CONFIG', "x" * n + "''" + "x"*10)
            card2 = fits.Card.fromstring(str(card1))
            assert card1.value == card2.value, (
                f"Mismatch at n={n} (len={len(card1.value)}): "
                f"expected {card1.value!r}, got {card2.value!r}"
            )

    def test_multiple_double_quotes(self):
        """Test multiple double quotes in a long string."""
        # Test various positions of double quotes
        test_cases = [
            "x" * 50 + "''" + "y" * 20 + "''",
            "''" + "x" * 70 + "''",
            "x" * 30 + "''" * 5 + "x" * 30,
        ]
        for value in test_cases:
            card1 = fits.Card('CONFIG', value)
            card2 = fits.Card.fromstring(str(card1))
            assert card1.value == card2.value, (
                f"Mismatch for value with length {len(value)}: "
                f"expected {card1.value!r}, got {card2.value!r}"
            )

    def test_only_double_quotes(self):
        """Test strings containing only double quotes."""
        for n in range(1, 10):
            value = "''" * n
            card1 = fits.Card('CONFIG', value)
            card2 = fits.Card.fromstring(str(card1))
            assert card1.value == card2.value, (
                f"Mismatch for {n} pairs of quotes: "
                f"expected {card1.value!r}, got {card2.value!r}"
            )
