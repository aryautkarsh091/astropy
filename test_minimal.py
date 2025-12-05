#!/usr/bin/env python
"""Minimal test to verify the fix."""
import sys
import numpy as np

# Add the current directory to the path
sys.path.insert(0, '/app/.stitch-workspace/astropy')

# Import only what we need
from astropy.modeling.separable import _cstack

# Simulate the bug scenario
# When we have: Pix2Sky_TAN() & (Linear1D & Linear1D)
# The right side is a nested compound model, represented as a matrix

# This is what the nested compound model (Linear1D & Linear1D) looks like:
right_matrix = np.array([[1, 0],
                         [0, 1]])  # 2x2 identity - two separable 1-input, 1-output models

# This is what Pix2Sky_TAN looks like (2 inputs, 2 outputs, non-separable)
left_matrix = np.array([[1, 1],
                        [1, 1]])

# Stack them with the & operation
result = _cstack(left_matrix, right_matrix)

print("Result of _cstack(left_matrix, right_matrix):")
print(result)
print()

# Expected result:
# The left part (2 outputs, 2 inputs) should be in the top-left
# The right part (2 outputs, 2 inputs) should be in the bottom-right, PRESERVING the identity structure
expected = np.array([[1, 1, 0, 0],
                     [1, 1, 0, 0],
                     [0, 0, 1, 0],
                     [0, 0, 0, 1]])

print("Expected:")
print(expected)
print()

if np.allclose(result, expected):
    print("✓ TEST PASSED: The fix works correctly!")
else:
    print("✗ TEST FAILED: The result doesn't match expected")
    print("Difference:")
    print(result - expected)
