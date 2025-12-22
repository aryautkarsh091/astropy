#!/usr/bin/env python
"""Test that NO is still case-sensitive (while commands are not)"""
import re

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
    _line_type_re = re.compile(_type_re, re.IGNORECASE)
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

print("Testing that NO handling:")
print("=" * 60)

test_cases = [
    ("NO NO NO NO NO", "new", "Uppercase NO NO NO"),
    ("no no no no no", "new", "Lowercase no no no (should match due to IGNORECASE)"),
    ("1 NO 3 NO", "data,4", "Data with NO values"),
]

for line, expected, description in test_cases:
    try:
        result = test_line_type(line)
        status = "✓" if result == expected else "✗"
        print(f"{status} {description}")
        print(f"  Input: '{line}' -> {result} (expected: {expected})")
    except Exception as e:
        print(f"✗ {description}")
        print(f"  Input: '{line}' -> ERROR: {e}")
