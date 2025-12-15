#!/usr/bin/env python
"""Test script to reproduce the double single-quote issue."""

from astropy.io import fits

print("Testing double single-quote handling in FITS cards...")
print("=" * 80)

# Test 1: Trailing '' issue
print("\nTest 1: Trailing '' at various string lengths")
print("-" * 80)
for n in range(60, 70):
    card1 = fits.Card('CONFIG', "x" * n + "''")
    card2 = fits.Card.fromstring(str(card1))
    match = card1.value == card2.value
    print(f"n={n:2d}, len={len(card1.value):2d}, match={match}")
    if not match:
        print(f"  Original: {repr(card1.value)}")
        print(f"  Parsed:   {repr(card2.value)}")
        print(f"  Card str: {repr(str(card1))}")

# Test 2: '' in the middle of a string
print("\n\nTest 2: '' in the middle of a string")
print("-" * 80)
for n in range(50, 70):
    card1 = fits.Card('CONFIG', "x" * n + "''" + "x"*10)
    card2 = fits.Card.fromstring(str(card1))
    match = card1.value == card2.value
    print(f"n={n:2d}, len={len(card1.value):2d}, match={match}")
    if not match:
        print(f"  Original: {repr(card1.value)}")
        print(f"  Parsed:   {repr(card2.value)}")

print("\n" + "=" * 80)
