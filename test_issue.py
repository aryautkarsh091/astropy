from astropy.io import fits

print("Test 1: Basic double single-quote issue")
for n in range(60, 70):
    card1 = fits.Card('CONFIG', "x" * n + "''")
    card2 = fits.Card.fromstring(str(card1))
    print(f"{n:2d} len={len(card1.value):2d} equal={card1.value == card2.value}")
    if card1.value != card2.value:
        print(f"  card1.value: {repr(card1.value)}")
        print(f"  card2.value: {repr(card2.value)}")
        print(f"  card1 str:   {repr(str(card1))}")

print("\nTest 2: Double single-quote in middle of string")
for n in range(50, 70):
    card1 = fits.Card('CONFIG', "x" * n + "''" + "x"*10)
    card2 = fits.Card.fromstring(str(card1))
    print(f"{n:2d} len={len(card1.value):2d} equal={card1.value == card2.value}")
    if card1.value != card2.value:
        print(f"  card1.value: {repr(card1.value)}")
        print(f"  card2.value: {repr(card2.value)}")
