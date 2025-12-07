"""
Debug analysis of the double single-quote issue.

The issue occurs when:
1. A string value ends with '' (which represents a single quote)
2. The string is long enough to require CONTINUE cards
3. The _words_group function splits the escaped string in a way that separates the ''

Let's trace through what happens:
- Input value: "x" * 65 + "''"  (65 x's + one single quote)
- After escaping in _format_long_image: "x" * 65 + "''''" (65 x's + four single quotes)
- This needs to be split into chunks of 67 characters
- If the split happens to separate the four quotes, we get issues

The problem is that _words_group doesn't understand that '' is a unit and shouldn't be split.
"""

import numpy as np

def _words_group(s, width):
    """
    Original _words_group function from util.py
    """
    words = []
    slen = len(s)

    # appending one blank at the end always ensures that the "last" blank
    # is beyond the end of the string
    arr = np.frombuffer(s.encode("utf8") + b" ", dtype="S1")

    # locations of the blanks
    blank_loc = np.nonzero(arr == b" ")[0]
    offset = 0
    xoffset = 0

    while True:
        try:
            loc = np.nonzero(blank_loc >= width + offset)[0][0]
        except IndexError:
            loc = len(blank_loc)

        if loc > 0:
            offset = blank_loc[loc - 1] + 1
        else:
            offset = -1

        # check for one word longer than strlen, break in the middle
        if offset <= xoffset:
            offset = min(xoffset + width, slen)

        # collect the pieces in a list
        words.append(s[xoffset:offset])
        if offset >= slen:
            break
        xoffset = offset

    return words

# Test cases that fail
test_cases = [
    ("x" * 65 + "''", 67),  # This should fail at n=65
    ("x" * 67 + "''", 67),  # This should fail at n=67
    ("x" * 68 + "''", 67),  # This should fail at n=68
]

for test_value, width in test_cases:
    # Simulate what happens in _format_long_image
    escaped_value = test_value.replace("'", "''")
    print(f"\nOriginal value length: {len(test_value)}")
    print(f"Escaped value length: {len(escaped_value)}")
    print(f"Escaped value ends with: {repr(escaped_value[-10:])}")

    # Split into words
    words = _words_group(escaped_value, width)
    print(f"Number of chunks: {len(words)}")
    for i, word in enumerate(words):
        print(f"  Chunk {i}: length={len(word)}, ends_with={repr(word[-5:] if len(word) >= 5 else word)}")

    # The problem occurs when a chunk ends with an odd number of quotes
    for i, word in enumerate(words):
        # Count trailing quotes
        trailing_quotes = 0
        for j in range(len(word) - 1, -1, -1):
            if word[j] == "'":
                trailing_quotes += 1
            else:
                break
        if trailing_quotes > 0 and trailing_quotes % 2 != 0:
            print(f"  ⚠ PROBLEM: Chunk {i} ends with {trailing_quotes} quotes (odd number!)")
