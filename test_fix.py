#!/usr/bin/env python
"""Test the fix for double single-quote handling in FITS cards."""

import sys
sys.path.insert(0, '/app/.stitch-workspace/astropy')

from astropy.io.fits.card import Card

def test_trailing_double_quotes():
    """Test handling of trailing '' in FITS card values."""
    print("Testing trailing '' at various string lengths...")
    print("=" * 80)

    failures = []
    for n in range(60, 70):
        card1 = Card('CONFIG', "x" * n + "''")
        card2 = Card.fromstring(str(card1))
        match = card1.value == card2.value

        status = "✓ PASS" if match else "✗ FAIL"
        print(f"n={n:2d}, len={len(card1.value):2d}, match={match:5} {status}")

        if not match:
            print(f"  Original: {repr(card1.value)}")
            print(f"  Parsed:   {repr(card2.value)}")
            print(f"  Card str: {repr(str(card1))}")
            failures.append(n)

    print("\n" + "=" * 80)
    if failures:
        print(f"FAILED for n={failures}")
        return False
    else:
        print("ALL TESTS PASSED!")
        return True

def test_middle_double_quotes():
    """Test handling of '' in the middle of FITS card values."""
    print("\n\nTesting '' in the middle of string...")
    print("=" * 80)

    failures = []
    for n in range(50, 70):
        card1 = Card('CONFIG', "x" * n + "''" + "x" * 10)
        card2 = Card.fromstring(str(card1))
        match = card1.value == card2.value

        status = "✓ PASS" if match else "✗ FAIL"
        print(f"n={n:2d}, len={len(card1.value):2d}, match={match:5} {status}")

        if not match:
            print(f"  Original: {repr(card1.value)}")
            print(f"  Parsed:   {repr(card2.value)}")
            failures.append(n)

    print("\n" + "=" * 80)
    if failures:
        print(f"FAILED for n={failures}")
        return False
    else:
        print("ALL TESTS PASSED!")
        return True

def test_multiple_double_quotes():
    """Test handling of multiple '' sequences."""
    print("\n\nTesting multiple '' sequences...")
    print("=" * 80)

    test_cases = [
        ("x" * 60 + "''" + "y" * 5, "60 x's + '' + 5 y's"),
        ("x" * 30 + "''" + "y" * 30 + "''", "30 x's + '' + 30 y's + ''"),
        ("''" + "x" * 65, "'' + 65 x's"),
        ("x" * 20 + "''" + "y" * 20 + "''" + "z" * 20, "20 each with 2 ''"),
    ]

    failures = []
    for value, description in test_cases:
        card1 = Card('CONFIG', value)
        card2 = Card.fromstring(str(card1))
        match = card1.value == card2.value

        status = "✓ PASS" if match else "✗ FAIL"
        print(f"{description:40} match={match:5} {status}")

        if not match:
            print(f"  Original: {repr(card1.value)}")
            print(f"  Parsed:   {repr(card2.value)}")
            failures.append(description)

    print("\n" + "=" * 80)
    if failures:
        print(f"FAILED: {failures}")
        return False
    else:
        print("ALL TESTS PASSED!")
        return True

if __name__ == "__main__":
    success = True
    success &= test_trailing_double_quotes()
    success &= test_middle_double_quotes()
    success &= test_multiple_double_quotes()

    print("\n" + "=" * 80)
    if success:
        print("ALL TEST SUITES PASSED!")
        sys.exit(0)
    else:
        print("SOME TESTS FAILED!")
        sys.exit(1)
