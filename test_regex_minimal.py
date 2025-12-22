#!/usr/bin/env python
"""Minimal test script to verify QDP regex patterns"""
import re

# Current regex (case-sensitive)
_command_re_old = r"READ [TS]ERR(\s+[0-9]+)+"

# Proposed regex (case-insensitive)
_command_re_new = r"(?i)READ [TS]ERR(\s+[0-9]+)+"

test_cases = [
    "READ SERR 1 2",
    "read serr 1 2",
    "Read Serr 1 2",
    "READ TERR 1",
    "read terr 1",
    "ReAd TeRr 1 2 3",
]

print("Current regex (case-sensitive):")
print(f"Pattern: {_command_re_old}")
print("=" * 60)
for line in test_cases:
    match = re.search(_command_re_old, line)
    print(f"{'✓ MATCH' if match else '✗ NO MATCH'}: '{line}'")
print()

print("Proposed regex (case-insensitive):")
print(f"Pattern: {_command_re_new}")
print("=" * 60)
for line in test_cases:
    match = re.search(_command_re_new, line)
    print(f"{'✓ MATCH' if match else '✗ NO MATCH'}: '{line}'")
