"""
Tests for float formatting in FITS cards to ensure compact representation.

This test module focuses on the fix for the issue where io.fits.Card may use
unnecessarily long string representations of floats, causing comments to be
truncated when shorter representations would be valid.
"""

import pytest

from astropy.io import fits


class TestFloatFormatting:
    """Test that float values are formatted compactly when possible."""

    def test_compact_float_representation(self):
        """
        Test that simple float values use compact representation.

        This is the primary test case from the bug report. The value 0.009125
        should be represented as "0.009125" (8 chars) rather than
        "0.009124999999999999" (20 chars).
        """
        value = 0.009125
        keyword = "HIERARCH ESO IFM CL RADIUS"
        comment = "[m] radius arround actuator to avoid"

        # Create the card
        c = fits.Card(keyword, value, comment)

        # The card should be created without warnings about truncation
        card_str = str(c)

        # The value in the card string should be the compact form
        assert "0.009125" in card_str
        assert "0.009124999999999999" not in card_str

        # The comment should not be truncated
        assert "[m] radius arround actuator to avoid" in card_str

        # Verify the card can be correctly parsed back
        assert c.value == value
        assert c.comment == comment

    def test_float_with_full_comment(self):
        """Test that compact float representation allows full comments."""
        # Using a simple float that should have a compact representation
        c = fits.Card("TEST", 0.009125, "This is a long comment that should fit")

        card_str = str(c)
        assert "0.009125" in card_str
        # Comment should not be truncated
        assert "This is a long comment that should fit" in card_str

    def test_various_compact_floats(self):
        """Test various float values that should have compact representations."""
        test_cases = [
            (0.009125, "0.009125"),
            (0.1, "0.1"),
            (0.5, "0.5"),
            (1.5, "1.5"),
            (123.456, "123.456"),
            (0.0001, "0.0001"),
        ]

        for value, expected_str in test_cases:
            c = fits.Card("TEST", value)
            card_str = str(c)
            # Check that the expected compact form appears in the card
            assert expected_str in card_str, f"Expected {expected_str} in {card_str}"

    def test_exponential_notation_normalization(self):
        """Test that exponential notation is properly normalized."""
        # Very large or very small numbers may use exponential notation
        test_cases = [
            1.23e-10,
            1.23e20,
            5.0e5,
        ]

        for value in test_cases:
            c = fits.Card("TEST", value)
            card_str = str(c)
            # Should use uppercase E
            assert "E" in card_str or "." in card_str
            # Should not use lowercase e
            assert "e" not in card_str.split("/")[0]  # Check only value part

    def test_float_requiring_full_precision(self):
        """Test that floats requiring full precision still work correctly."""
        # Some values might need the full .16G precision
        value = 1.2345678901234567890
        c = fits.Card("TEST", value)

        # The important thing is that the value round-trips correctly
        assert c.value == value

    def test_edge_case_20_char_limit(self):
        """Test floats that might be near the 20 character limit."""
        # A value that when formatted with .16G would exceed 20 chars
        value = 1.234567890123456789
        c = fits.Card("TEST", value)
        card_str = str(c)

        # Extract the value portion (between = and /)
        value_part = card_str.split("=")[1].split("/")[0].strip()
        # Should be 20 characters or less
        assert len(value_part) <= 20

    def test_special_float_values(self):
        """Test special float values like very small numbers."""
        # Test a value that has a compact representation
        value = 0.009125
        c = fits.Card("KEYWORD", value)

        # Should use compact form
        assert "0.009125" in str(c)

        # Verify value round-trips correctly
        assert c.value == value

    def test_compatibility_with_existing_files(self):
        """
        Test that we can recreate cards from existing FITS files.

        This simulates reading a card from a file and creating a new card
        with the same content, which was the original problem.
        """
        # Simulate a card read from a file
        original_keyword = "HIERARCH ESO IFM CL RADIUS"
        original_value = 0.009125
        original_comment = "[m] radius arround actuator to avoid"

        # Create a new card with these values (simulating recreation)
        new_card = fits.Card(original_keyword, original_value, original_comment)

        # Should not produce warnings and should contain the full comment
        card_str = str(new_card)
        assert "0.009125" in card_str
        assert "[m] radius arround actuator to avoid" in card_str

    def test_integer_like_floats(self):
        """Test floats that look like integers (e.g., 1.0, 2.0)."""
        # These should include .0 to indicate they're floats per FITS standard
        test_cases = [
            (1.0, "1.0"),
            (2.0, "2.0"),
            (100.0, "100.0"),
        ]

        for value, expected in test_cases:
            c = fits.Card("TEST", value)
            card_str = str(c)
            # Should contain decimal point
            assert "." in card_str.split("/")[0]  # Check value part only

    def test_negative_floats(self):
        """Test negative float values."""
        test_cases = [
            (-0.009125, "-0.009125"),
            (-1.5, "-1.5"),
            (-123.456, "-123.456"),
        ]

        for value, expected_str in test_cases:
            c = fits.Card("TEST", value)
            card_str = str(c)
            assert expected_str in card_str

    def test_zero_float(self):
        """Test zero as a float."""
        c = fits.Card("TEST", 0.0)
        card_str = str(c)
        # Should be represented with decimal point
        assert "0.0" in card_str or "0." in card_str


class TestFormatFloatFunction:
    """Direct tests for the _format_float function."""

    def test_format_float_compact(self):
        """Test _format_float returns compact representation when possible."""
        from astropy.io.fits.card import _format_float

        # Test the specific case from the bug report
        result = _format_float(0.009125)
        assert result == "0.009125"
        assert len(result) <= 20

    def test_format_float_various_values(self):
        """Test _format_float with various values."""
        from astropy.io.fits.card import _format_float

        test_cases = [
            (0.009125, "0.009125"),
            (0.1, "0.1"),
            (1.0, "1.0"),
            (123.456, "123.456"),
        ]

        for value, expected in test_cases:
            result = _format_float(value)
            assert result == expected, f"Expected {expected}, got {result}"
            assert len(result) <= 20

    def test_format_float_exponential(self):
        """Test _format_float with exponential notation."""
        from astropy.io.fits.card import _format_float

        # Very small number
        result = _format_float(1.23e-10)
        assert "E" in result
        assert len(result) <= 20

        # Very large number
        result = _format_float(1.23e20)
        assert "E" in result
        assert len(result) <= 20

    def test_format_float_max_length(self):
        """Test that _format_float never exceeds 20 characters."""
        from astropy.io.fits.card import _format_float

        import numpy as np

        # Test a variety of float values
        test_values = [
            0.009125,
            1.234567890123456789,
            1.23e-100,
            1.23e100,
            np.pi,
            np.e,
            0.333333333333333333,
        ]

        for value in test_values:
            result = _format_float(value)
            assert (
                len(result) <= 20
            ), f"_format_float({value}) returned {result} with length {len(result)}"

    def test_format_float_roundtrip(self):
        """Test that formatted floats can round-trip through float()."""
        from astropy.io.fits.card import _format_float

        test_values = [0.009125, 0.1, 1.5, 123.456, 1.23e-10, 1.23e20]

        for value in test_values:
            formatted = _format_float(value)
            parsed = float(formatted)
            # Should be equal (within floating-point precision)
            assert (
                parsed == value
            ), f"Value {value} formatted as {formatted} parsed back as {parsed}"

    def test_format_float_has_decimal(self):
        """Test that _format_float always includes decimal point or E."""
        from astropy.io.fits.card import _format_float

        test_values = [1.0, 2.0, 100.0, 0.5, 123.456]

        for value in test_values:
            result = _format_float(value)
            # FITS requires decimal point or exponential notation
            assert "." in result or "E" in result, f"_format_float({value}) = {result}"
