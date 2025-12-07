"""
Accurate simulation of the issue using actual regex patterns
"""

import re
import numpy as np

def _words_group(s, width):
    """Original _words_group function"""
    words = []
    slen = len(s)
    arr = np.frombuffer(s.encode("utf8") + b" ", dtype="S1")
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

        if offset <= xoffset:
            offset = min(xoffset + width, slen)

        words.append(s[xoffset:offset])
        if offset >= slen:
            break
        xoffset = offset

    return words

# Use the actual regex from card.py
_strg = r"\'(?P<strg>([ -~]+?|\'\'|) *?)\'(?=$|/| )"
_comm_field = r"(?P<comm_field>(?P<sepr>/ *)(?P<comm>(.|\n)*))"
_strg_comment_RE = re.compile(f"({_strg})? *{_comm_field}?")

def parse_continue_cards(card_image):
    """Simulate parsing CONTINUE cards"""
    CARD_LENGTH = 80
    ncards = len(card_image) // CARD_LENGTH

    values = []
    comments = []

    for idx in range(ncards):
        line = card_image[idx * CARD_LENGTH:(idx + 1) * CARD_LENGTH]

        # Extract valuecomment part (after keyword and '=')
        if idx == 0:
            # First card: "CONFIG  = 'value...'"
            eq_pos = line.find('=')
            if eq_pos >= 0:
                vc = line[eq_pos + 1:].strip()
        else:
            # CONTINUE card: "CONTINUE  'value...'"
            vc = line[10:].strip()  # After "CONTINUE  "

        print(f"  Card {idx} valuecomment: {repr(vc)}")

        # Match using regex
        m = _strg_comment_RE.match(vc)
        if m:
            value = m.group("strg") or ""
            print(f"    Matched strg: {repr(value)}")
            value = value.rstrip().replace("''", "'")
            print(f"    After rstrip and replace: {repr(value)}")
            if value and value[-1] == "&":
                value = value[:-1]
                print(f"    After removing &: {repr(value)}")
            values.append(value)

            comment = m.group("comm")
            if comment:
                comments.append(comment.rstrip())

    # Join values
    final_value = ''.join(values)
    print(f"  Final joined value: {repr(final_value)}")
    return final_value

# Test specific failing cases
test_cases = [65, 67, 68, 69]

for n in test_cases:
    print(f"\n{'='*70}")
    original_value = "x" * n + "''"
    print(f"n={n}, Original value has {n} x's + one quote (total length {len(original_value)})")

    # Format (simulate _format_long_image)
    KEYWORD_LENGTH = 8
    value_length = 67
    keyword = 'CONFIG'

    escaped_value = original_value.replace("'", "''")
    words = _words_group(escaped_value, value_length)

    print(f"After escaping: {len(escaped_value)} chars")
    print(f"Split into {len(words)} chunks:")
    for i, word in enumerate(words):
        print(f"  Chunk {i}: len={len(word)}, value={repr(word)}")

    # Build card image
    output = []
    for idx, word in enumerate(words):
        if idx == 0:
            headstr = "{:{len}}= ".format(keyword, len=KEYWORD_LENGTH)
        else:
            headstr = "CONTINUE  "

        if idx == len(words) - 1:
            value_format = "'{}'"
        else:
            value_format = "'{}&'"

        formatted = value_format.format(word)
        line = f"{headstr + formatted:80}"
        output.append(line)

    card_image = "".join(output)

    # Show cards
    print(f"\nFormatted cards:")
    for i in range(len(words)):
        print(f"  {repr(output[i])}")

    # Parse
    print(f"\nParsing:")
    parsed_value = parse_continue_cards(card_image)

    print(f"\nComparison:")
    print(f"  Original: {repr(original_value[-20:])}")
    print(f"  Parsed:   {repr(parsed_value[-20:])}")
    print(f"  Match: {parsed_value == original_value}")
