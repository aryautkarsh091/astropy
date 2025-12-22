#!/usr/bin/env python
"""Test that lowercase QDP commands work after the fix"""
import tempfile
import os

# Test the fixed function directly
from astropy.io.ascii.qdp import _line_type, _read_table_qdp
from astropy.table import Table

print("Testing _line_type function with case-insensitive commands:")
print("=" * 60)

test_cases = [
    ("READ SERR 1 2", "command"),
    ("read serr 1 2", "command"),
    ("Read Serr 1 2", "command"),
    ("READ TERR 1", "command"),
    ("read terr 1", "command"),
    ("ReAd TeRr 1 2 3", "command"),
]

for line, expected in test_cases:
    try:
        result = _line_type(line)
        if result == expected:
            print(f"✓ PASS: '{line}' -> {result}")
        else:
            print(f"✗ FAIL: '{line}' -> Expected: {expected}, Got: {result}")
    except Exception as e:
        print(f"✗ ERROR: '{line}' -> {e}")

print("\n" + "=" * 60)
print("Testing full QDP file parsing:")
print("=" * 60)

# Test with different case commands
test_files = [
    ("uppercase.qdp", "READ SERR 1 2\n1 0.5 1 0.5\n2 0.6 1.5 0.6\n"),
    ("lowercase.qdp", "read serr 1 2\n1 0.5 1 0.5\n2 0.6 1.5 0.6\n"),
    ("mixedcase.qdp", "ReAd SeRr 1 2\n1 0.5 1 0.5\n2 0.6 1.5 0.6\n"),
]

for filename, content in test_files:
    filepath = os.path.join(tempfile.gettempdir(), filename)
    with open(filepath, 'w') as f:
        f.write(content)

    try:
        table = Table.read(filepath, format='ascii.qdp')
        print(f"✓ PASS: {filename} parsed successfully")
        print(f"  Columns: {table.colnames}")
        print(f"  Shape: {table.shape}")
        print(f"  First row: {list(table[0])}")
    except Exception as e:
        print(f"✗ FAIL: {filename} - {e}")
    finally:
        os.remove(filepath)

print("\nAll tests completed!")
