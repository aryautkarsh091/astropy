#!/usr/bin/env python3
"""
Demonstration script showing that Header.fromstring and Card.fromstring
now accept both bytes and str types in Python 3.

This addresses the issue where these methods did not accept Python 3 bytes,
even though the documentation mentioned "byte string" and the counterpart
method Header.fromfile worked with files opened in binary mode.
"""

# Note: This is a demo script showing what the API should look like.
# It requires astropy to be properly built and installed.

def demo_card_fromstring():
    """Demonstrate Card.fromstring with bytes and str"""
    print("=" * 70)
    print("Card.fromstring() - Bytes and String Support")
    print("=" * 70)
    print()

    from astropy.io.fits import Card

    # Example 1: Create a Card from bytes
    print("1. Creating Card from bytes:")
    card_bytes = b'SIMPLE  =                    T / file does conform to FITS standard             '
    card = Card.fromstring(card_bytes)
    print(f"   Input:   {repr(card_bytes[:30])}...")
    print(f"   Keyword: {card.keyword}")
    print(f"   Value:   {card.value}")
    print(f"   Comment: {card.comment}")
    print()

    # Example 2: Create a Card from str (existing functionality)
    print("2. Creating Card from str (existing functionality):")
    card_str = 'BITPIX  =                   16 / number of bits per data pixel                  '
    card = Card.fromstring(card_str)
    print(f"   Input:   {repr(card_str[:30])}...")
    print(f"   Keyword: {card.keyword}")
    print(f"   Value:   {card.value}")
    print(f"   Comment: {card.comment}")
    print()

    # Example 3: Verify equivalence
    print("3. Verifying bytes and str produce same results:")
    test_str = 'NAXIS   =                    2 / number of data axes                            '
    test_bytes = test_str.encode('ascii')

    card_from_str = Card.fromstring(test_str)
    card_from_bytes = Card.fromstring(test_bytes)

    print(f"   From str:   keyword={card_from_str.keyword}, value={card_from_str.value}")
    print(f"   From bytes: keyword={card_from_bytes.keyword}, value={card_from_bytes.value}")
    print(f"   Equal: {card_from_str.keyword == card_from_bytes.keyword and card_from_str.value == card_from_bytes.value}")
    print()


def demo_header_fromstring():
    """Demonstrate Header.fromstring with bytes and str"""
    print("=" * 70)
    print("Header.fromstring() - Bytes and String Support")
    print("=" * 70)
    print()

    from astropy.io.fits import Header

    # Example 1: Create a Header from bytes
    print("1. Creating Header from bytes:")
    header_bytes = b'SIMPLE  =                    T / file does conform to FITS standard             '
    header_bytes += b'BITPIX  =                   16 / number of bits per data pixel                  '
    header_bytes += b'NAXIS   =                    2 / number of data axes                            '
    header_bytes += b'END' + b' ' * 77

    header = Header.fromstring(header_bytes)
    print(f"   Input: {len(header_bytes)} bytes")
    print(f"   Cards: {len(header)}")
    for key in header:
        print(f"   {key:8} = {header[key]}")
    print()

    # Example 2: Create a Header from str (existing functionality)
    print("2. Creating Header from str (existing functionality):")
    header_str = 'SIMPLE  =                    T / file does conform to FITS standard             '
    header_str += 'BITPIX  =                   16 / number of bits per data pixel                  '
    header_str += 'NAXIS   =                    2 / number of data axes                            '
    header_str += 'END' + ' ' * 77

    header = Header.fromstring(header_str)
    print(f"   Input: {len(header_str)} characters")
    print(f"   Cards: {len(header)}")
    for key in header:
        print(f"   {key:8} = {header[key]}")
    print()

    # Example 3: Real-world usage with binary files
    print("3. Real-world usage - reading from binary file-like object:")
    from io import BytesIO

    # Simulate reading from a binary file
    fits_data = BytesIO(header_bytes)
    data = fits_data.read()
    header = Header.fromstring(data)

    print(f"   Read {len(data)} bytes from BytesIO")
    print(f"   Parsed {len(header)} cards")
    print(f"   SIMPLE = {header['SIMPLE']}")
    print(f"   BITPIX = {header['BITPIX']}")
    print(f"   NAXIS  = {header['NAXIS']}")
    print()


def main():
    print()
    print("╔" + "═" * 68 + "╗")
    print("║" + " " * 15 + "ASTROPY FITS - BYTES SUPPORT DEMO" + " " * 20 + "║")
    print("╚" + "═" * 68 + "╝")
    print()
    print("This demo shows that Header.fromstring() and Card.fromstring()")
    print("now accept both Python 3 bytes and str types.")
    print()

    try:
        demo_card_fromstring()
        demo_header_fromstring()

        print("=" * 70)
        print("✓ All demos completed successfully!")
        print()
        print("Key improvements:")
        print("  • Card.fromstring() now accepts bytes in addition to str")
        print("  • Header.fromstring() now accepts bytes in addition to str")
        print("  • Backward compatible - existing str usage still works")
        print("  • Consistent with Header.fromfile() which accepts binary files")
        print("=" * 70)
        print()

    except ImportError as e:
        print()
        print("=" * 70)
        print("Note: This demo requires astropy to be built and installed.")
        print(f"Error: {e}")
        print()
        print("To see the actual implementation, check:")
        print("  • astropy/io/fits/header.py - Header.fromstring()")
        print("  • astropy/io/fits/card.py - Card.fromstring()")
        print("  • astropy/io/fits/tests/test_header.py - test cases")
        print("=" * 70)
        print()


if __name__ == '__main__':
    main()
