from astropy.io import fits

print("Test 1: Double single-quote at end")
print("=" * 50)
for n in range(60, 70):
    card1 = fits.Card('CONFIG', "x" * n + "''")
    card2 = fits.Card.fromstring(str(card1))
    print(f"n={n}, len={len(card1.value)}, equal={card1.value == card2.value}")
    if card1.value != card2.value:
        print(f"  card1.value: {repr(card1.value)}")
        print(f"  card2.value: {repr(card2.value)}")
        print(f"  card1 image: {repr(str(card1))}")
        print(f"  card2 image: {repr(str(card2))}")

print("\nTest 2: Double single-quote in middle")
print("=" * 50)
for n in range(50, 70):
    card1 = fits.Card('CONFIG', "x" * n + "''" + "x"*10)
    card2 = fits.Card.fromstring(str(card1))
    print(f"n={n}, len={len(card1.value)}, equal={card1.value == card2.value}")
    if card1.value != card2.value:
        print(f"  card1.value: {repr(card1.value)}")
        print(f"  card2.value: {repr(card2.value)}")
        print(f"  card1 image: {repr(str(card1))}")
