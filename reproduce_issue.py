#!/usr/bin/env python3
"""
Reproduce the original issue to verify the fix works.
This script can be run once astropy is properly built.
"""

def test_original_issue():
    """
    Test the exact cases from the original issue report.
    All should pass with the fix.
    """
    from astropy.io import fits

    print("Test 1: Strings ending with '' (from original issue)")
    print("=" * 70)

    failures = []
    for n in range(60, 70):
        card1 = fits.Card('CONFIG', "x" * n + "''")
        card2 = fits.Card.fromstring(str(card1))
        match = card1.value == card2.value

        print(f"{n} {match}")
        if not match:
            print(f"  Expected: {card1.value}")
            print(f"  Got:      {card2.value}")
            failures.append(n)

    print("\nTest 2: Strings with '' in middle (from original issue)")
    print("=" * 70)

    for n in range(50, 70):
        card1 = fits.Card('CONFIG', "x" * n + "''" + "x" * 10)
        card2 = fits.Card.fromstring(str(card1))
        match = card1.value == card2.value
        print(f"{n} {len(card1.value)} {match}")
        if not match:
            failures.append(n)

    if failures:
        print(f"\n✗ FAILED for n={failures}")
        return 1
    else:
        print("\n✓ ALL TESTS PASSED!")
        return 0


if __name__ == "__main__":
    import sys
    try:
        sys.exit(test_original_issue())
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
