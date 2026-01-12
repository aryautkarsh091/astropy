"""Tests for compact float formatting in FITS Cards.

This test module verifies the fix for the issue where Card may use
unnecessarily long string representations of floats, causing comment truncation.

GitHub Issue: Card may use a string representation of floats that is larger than necessary
"""
import pytest
import numpy as np

from astropy.io import fits
from astropy.io.fits.card import _format_float


class TestFormatFloat:
    """Test the _format_float function for compact float representations."""

    def test_compact_float_representation(self):
        """Test that _format_float uses compact representations when possible."""
        # The main issue: 0.009125 should be formatted as "0.009125" not "0.009124999999999999"
        value = 0.009125
        result = _format_float(value)

        # The formatted string should be compact (much shorter than 20 chars)
        assert len(result) <= 10, f"Expected compact format, got {result} (length {len(result)})"

        # It should round-trip correctly
        assert float(result) == value, f"Round-trip failed: {result} != {value}"

        # It should have a decimal point
        assert "." in result or "E" in result, f"Expected decimal point or exponent in {result}"

    def test_format_float_simple_values(self):
        """Test _format_float with simple float values."""
        test_cases = [
            (0.009125, 10),   # The main issue - should be short
            (1.5, 5),         # Simple value
            (1.0, 5),         # Integer value
            (3.14159, 10),    # Pi-ish value
            (-1.5, 5),        # Negative value
            (0.0, 5),         # Zero
        ]

        for value, max_len in test_cases:
            result = _format_float(value)
            assert len(result) <= max_len, f"Result too long for {value}: {result}"
            assert float(result) == value, f"Round-trip failed for {value}: {result}"

    def test_format_float_exponent_notation(self):
        """Test _format_float with values requiring exponent notation."""
        test_cases = [
            (1e-10, 10),      # Small exponent
            (1e10, 15),       # Large value (may be written as integer or exponent)
            (1e-100, 10),     # Very small exponent
            (1e100, 10),      # Very large exponent
        ]

        for value, max_len in test_cases:
            result = _format_float(value)
            assert len(result) <= max_len, f"Result too long for {value}: {result}"
            assert float(result) == value, f"Round-trip failed for {value}: {result}"
            # Exponent should be uppercase and properly formatted
            if "E" in result:
                # Check exponent format (should be E+XX or E-XX with 2 digits)
                assert result.count("E") == 1, f"Multiple E's in {result}"

    def test_format_float_numpy_types(self):
        """Test _format_float with numpy float types."""
        test_cases = [
            np.float32(1.5),
            np.float64(0.009125),
        ]

        for value in test_cases:
            result = _format_float(value)
            assert float(result) == float(value), f"Round-trip failed for {value}: {result}"


class TestCardFloatFormatting:
    """Test FITS Card creation with float values."""

    def test_card_with_compact_float(self):
        """Test that Card uses compact float representations to preserve comments."""
        value = 0.009125
        comment = "This is a test comment that should not be truncated unnecessarily"

        c = fits.Card('TESTKEY', value, comment)

        # Verify the value is correct
        assert c.value == value, f"Value mismatch: {c.value} != {value}"

        # The comment should be mostly preserved (not truncated due to long float)
        # With compact formatting, we have more room for the comment
        assert len(c.comment) >= 40, f"Comment was truncated too much: '{c.comment}'"

    def test_hierarch_card_with_compact_float(self):
        """Test HIERARCH card with compact float to avoid comment truncation.

        This is the exact scenario from the GitHub issue.
        """
        value = 0.009125
        keyword = 'HIERARCH ESO IFM CL RADIUS'
        comment = '[m] radius arround actuator to avoid'

        # Create the card
        c = fits.Card(keyword, value, comment)

        # Verify the card was created correctly
        assert c.value == value, f"Value mismatch: {c.value} != {value}"
        assert c.keyword == 'ESO IFM CL RADIUS', f"Keyword mismatch: {c.keyword}"

        # The comment should be mostly preserved
        # Before fix: comment would be truncated due to long float representation
        # After fix: comment should be preserved (at least 35 chars)
        assert len(c.comment) >= 35, f"Comment was truncated: '{c.comment}'"

        # Verify the value is formatted compactly in the card string
        card_str = str(c)
        if '/' in card_str:
            value_part = card_str.split('=')[1].split('/')[0].strip()
            assert len(value_part) <= 10, f"Value should be compact, got '{value_part}'"

    def test_card_float_values_various(self):
        """Test Card creation with various float values."""
        test_cases = [
            0.009125,
            1.5,
            1.0,
            3.14159265,
            1e-10,
            -1.5,
            0.0,
        ]

        comment = "Test comment for verification"

        for value in test_cases:
            c = fits.Card('TEST', value, comment)

            # Verify round-trip
            assert c.value == value, f"Round-trip failed for {value}"

            # Comment should be preserved
            assert len(c.comment) >= len(comment) - 10, (
                f"Comment significantly truncated for {value}: '{c.comment}'"
            )
