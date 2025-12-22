#!/usr/bin/env python
"""Simple test without importing full astropy"""
import re
import sys

# Reproduce the _line_type function logic inline
def test_line_type(line, delimiter=None):
    """Test the line type detection"""
    _decimal_re = r"[+-]?(\d+(\.\d*)?|\.\d+)([eE][+-]?\d+)?"
    _command_re = r"READ [TS]ERR(\s+[0-9]+)+"

    sep = delimiter
    if delimiter is None:
        sep = r"\s+"
    _new_re = rf"NO({sep}NO)+"
    _data_re = rf"({_decimal_re}|NO|[-+]?nan)({sep}({_decimal_re}|NO|[-+]?nan))*)"
    _type_re = rf"^\s*((?P<command>{_command_re})|(?P<new>{_new_re})|(?P<data>{_data_re})?\s*(\!(?P<comment>.*))?\s*$"
    _line_type_re = re.compile(_type_re, re.IGNORECASE)  # Case-insensitive flag
    line = line.strip()
    if not line:
        return "comment"
    match = _line_type_re.match(line)

    if match is None:
        raise ValueError(f'Unrecognized QDP line: {line}')
    for type_, val in match.groupdict().items():
        if val is None:
            continue
        if type_ == "data":
            return f"data,{len(val.split(sep=delimiter))}"
        else:
            return type_

print("Testing case-insensitive QDP command parsing:")
print("=" * 60)

test_cases = [
    ("READ SERR 1 2", "command", "Uppercase READ SERR"),
    ("read serr 1 2", "command", "Lowercase read serr"),
    ("Read Serr 1 2", "command", "Mixed case Read Serr"),
    ("READ TERR 1", "command", "Uppercase READ TERR"),
    ("read terr 1", "command", "Lowercase read terr"),
    ("ReAd TeRr 1 2 3", "command", "Mixed case ReAd TeRr"),
    ("1 0.5 1 0.5", "data,4", "Data line"),
]

all_passed = True
for line, expected, description in test_cases:
    try:
        result = test_line_type(line)
        if result == expected:
            print(f"✓ PASS: {description}")
            print(f"  Input: '{line}' -> {result}")
        else:
            print(f"✗ FAIL: {description}")
            print(f"  Input: '{line}'")
            print(f"  Expected: {expected}, Got: {result}")
            all_passed = False
    except Exception as e:
        print(f"✗ ERROR: {description}")
        print(f"  Input: '{line}'")
        print(f"  Error: {e}")
        all_passed = False

print("\n" + "=" * 60)
if all_passed:
    print("✓ All tests passed!")
    sys.exit(0)
else:
    print("✗ Some tests failed")
    sys.exit(1)
