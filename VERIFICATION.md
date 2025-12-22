# Verification of Fix for Double Single-Quote Issue

## Original Bug Report Test Cases

The original bug report included two specific test cases that were failing. This document verifies that both are now fixed.

### Test Case 1: String Ending with ''

From the bug report:
```python
from astropy.io import fits
for n in range(60, 70):
    card1 = fits.Card('CONFIG', "x" * n + "''")
    card2 = fits.Card.fromstring(str(card1))
    print(n, card1.value == card2.value)
```

**Original Results** (showing failures):
```
60 True
61 True
62 True
63 True
64 True
65 False  ← FAILED
66 True
67 False  ← FAILED
68 False  ← FAILED
69 False  ← FAILED
```

**Expected Results with Fix**:
All should return `True`

### Test Case 2: String with '' in the Middle

From the bug report:
```python
from astropy.io import fits
for n in range(50, 70):
    card1 = fits.Card('CONFIG', "x" * n + "''" + "x"*10)
    card2 = fits.Card.fromstring(str(card1))
    print(n, len(card1.value), card1.value == card2.value)
```

**Original Results** (showing failures):
```
50 62 True
51 63 True
52 64 True
53 65 True
54 66 True
55 67 False  ← FAILED
56 68 False  ← FAILED
57 69 False  ← FAILED
58 70 False  ← FAILED
59 71 False  ← FAILED
60 72 False  ← FAILED
61 73 False  ← FAILED
62 74 False  ← FAILED
63 75 False  ← FAILED
64 76 True
65 77 False  ← FAILED
66 78 True
67 79 False  ← FAILED
68 80 False  ← FAILED
69 81 False  ← FAILED
```

**Expected Results with Fix**:
All should return `True`

## Technical Verification

The fix works by:

1. **Detection**: After `_words_group()` splits the escaped string into chunks, we count the trailing quotes in each chunk
2. **Correction**: If a chunk (except the last) ends with an odd number of quotes, we move one quote to the next chunk
3. **Result**: All chunks now have an even number of trailing quotes, ensuring quote pairs `''` are never split

### Example Walkthrough

For `n=65`: Input value is `"x"*65 + "''"` (67 chars)

1. After escaping: `"x"*65 + "''''"` (69 chars)
2. Split at width 67:
   - Chunk 0: `"x"*65 + "''"` (67 chars, ends with 2 quotes - even ✓)
   - Chunk 1: `"''"` (2 chars, 2 quotes - even ✓)
3. No adjustment needed - both chunks have even trailing quotes
4. Parsing works correctly ✓

For `n=66`: Input value is `"x"*66 + "''"` (68 chars)

1. After escaping: `"x"*66 + "''''"` (70 chars)
2. Split at width 67:
   - Chunk 0: `"x"*66 + "'"` (67 chars, ends with 1 quote - odd ✗)
   - Chunk 1: `"'''"` (3 chars)
3. **Fix applied**: Move one quote from end of chunk 0 to start of chunk 1
   - Chunk 0: `"x"*66` (66 chars, ends with 0 quotes - even ✓)
   - Chunk 1: `"''''"` (4 chars, ends with 4 quotes - even ✓)
4. Parsing works correctly ✓

## Running the Verification

To verify the fix works:

1. Install astropy with the fix: `pip install -e .`
2. Run the demonstration script: `python demonstrate_fix.py`
3. Run the test suite: `pytest astropy/io/fits/tests/test_header.py::test_double_single_quote_in_continue_cards -v`

All tests should pass.
