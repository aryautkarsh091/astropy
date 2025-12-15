"""Test script to reproduce the float representation issue."""
from astropy.io import fits

# Test case from the issue
print("Testing the float representation issue:")
print("=" * 60)

# The value that should be represented as 0.009125
test_value = 0.009125
print(f"Original value: {test_value}")
print(f"str(value): {str(test_value)}")
print(f"repr(value): {repr(test_value)}")
print(f"{{:.16G}} format: {test_value:.16G}")
print()

# Try to create the card
keyword = "HIERARCH ESO IFM CL RADIUS"
comment = "[m] radius arround actuator to avoid"

print(f"Creating card with:")
print(f"  keyword: {keyword}")
print(f"  value: {test_value}")
print(f"  comment: {comment}")
print()

new_c = fits.Card(keyword, test_value, comment)
print(f"Created card:")
print(f"  repr: {repr(new_c)}")
print(f"  str: {str(new_c)}")
print()

# Check the length
card_str = str(new_c)
print(f"Card length: {len(card_str)}")
print(f"Expected: 80")

# Test with more values that might have the same issue
print()
print("Testing more values:")
print("=" * 60)
test_values = [
    0.009125,
    0.5,
    0.1,
    0.25,
    1.5,
    123.456,
    0.0001,
]

for val in test_values:
    str_repr = str(val)
    formatted_repr = f"{val:.16G}"
    print(f"Value: {val:15} | str(): {str_repr:20} | .16G: {formatted_repr:20}")
