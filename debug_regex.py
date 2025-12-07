"""
Test the regex matching more carefully
"""
import re

# The problematic regex
_strg = r"\'(?P<strg>([ -~]+?|\'\'|) *?)\'(?=$|/| )"

# Test various strings
test_strings = [
    "''''",  # Should match '' (two escaped quotes)
    "'x''''",  # Should match x'' (x + two escaped quotes)
    "'xx''''",  # Should match xx''
    "''''''",  # Should match '''' (four escaped quotes = two quotes)
    "'x'''",  # Should match x' (x + one escaped quote)?
]

pattern = re.compile(_strg)

for test in test_strings:
    match = pattern.match(test)
    if match:
        strg = match.group("strg")
        print(f"Input: {repr(test):20} -> Matched strg: {repr(strg)}")
        print(f"  After replace('', '): {repr(strg.replace(chr(39)*2, chr(39)))}")
    else:
        print(f"Input: {repr(test):20} -> NO MATCH")
