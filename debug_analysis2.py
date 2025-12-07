"""
Deeper analysis of the card formatting issue.
"""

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

def format_card_value(keyword, value):
    """Simulate _format_long_image for a long string value"""
    KEYWORD_LENGTH = 8
    value_length = 67
    output = []

    # Escape quotes
    escaped_value = value.replace("'", "''")
    words = _words_group(escaped_value, value_length)

    for idx, word in enumerate(words):
        if idx == 0:
            headstr = "{:{len}}= ".format(keyword, len=KEYWORD_LENGTH)
        else:
            headstr = "CONTINUE  "

        # If this is the final CONTINUE remove the '&'
        if idx == len(words) - 1:
            value_format = "'{}'"
        else:
            value_format = "'{}&'"

        formatted = value_format.format(word)
        line = f"{headstr + formatted:80}"
        output.append(line)

    return "".join(output), words

# Test the problematic cases
for n in [65, 67, 68]:
    value = "x" * n + "''"
    card_image, words = format_card_value('CONFIG', value)

    print(f"\n{'='*70}")
    print(f"n={n}, Original value: {'x'*min(n,10)}...'' (length {len(value)})")
    print(f"After escaping: length = {len(value.replace(chr(39), chr(39)*2))}")
    print(f"Number of chunks: {len(words)}")

    # Show each card line
    lines = [card_image[i:i+80] for i in range(0, len(card_image), 80)]
    for i, line in enumerate(lines):
        print(f"Card {i}: {repr(line)}")

    # Simulate parsing - extract string values from each card
    print("\nParsing simulation:")
    parsed_parts = []
    for i, line in enumerate(lines):
        if i == 0:
            # First card: CONFIG  = 'value...'
            start = line.find("'")
            end = line.rfind("'")
            if start >= 0 and end > start:
                string_part = line[start+1:end]
                print(f"  Card {i}: extracted '{string_part[-10:]}'")
                parsed_parts.append(string_part)
        else:
            # CONTINUE card: CONTINUE  'value...'
            start = line.find("'")
            end = line.rfind("'")
            if start >= 0 and end > start:
                string_part = line[start+1:end]
                print(f"  Card {i}: extracted '{string_part}'")
                parsed_parts.append(string_part)

    # Join and unescape
    joined = '&'.join(parsed_parts).replace('&', '')
    unescaped = joined.replace("''", "'")
    print(f"Joined: {joined[-20:]}")
    print(f"Unescaped: {unescaped[-20:]}")
    print(f"Original:  {value[-20:]}")
    print(f"Match: {unescaped == value}")
