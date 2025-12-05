#!/usr/bin/env python
"""Standalone test to verify the fix without importing astropy."""
import numpy as np

# Copy the fixed version of _cstack
def _cstack_fixed(left, right):
    """
    Fixed version of _cstack function.

    The bug was on line 245 where it set values to 1 instead of copying
    the right matrix values.
    """
    def _compute_n_outputs(left, right):
        lnout = left.shape[0]
        rnout = right.shape[0]
        return lnout + rnout

    noutp = _compute_n_outputs(left, right)

    # Process left (assuming it's already a matrix)
    cleft = np.zeros((noutp, left.shape[1]))
    cleft[: left.shape[0], : left.shape[1]] = left

    # Process right (assuming it's already a matrix)
    cright = np.zeros((noutp, right.shape[1]))
    cright[-right.shape[0]:, -right.shape[1]:] = right  # THIS IS THE FIX (was = 1)

    return np.hstack([cleft, cright])


# Copy the old buggy version for comparison
def _cstack_buggy(left, right):
    """
    Buggy version of _cstack function.
    """
    def _compute_n_outputs(left, right):
        lnout = left.shape[0]
        rnout = right.shape[0]
        return lnout + rnout

    noutp = _compute_n_outputs(left, right)

    # Process left (assuming it's already a matrix)
    cleft = np.zeros((noutp, left.shape[1]))
    cleft[: left.shape[0], : left.shape[1]] = left

    # Process right (assuming it's already a matrix)
    cright = np.zeros((noutp, right.shape[1]))
    cright[-right.shape[0]:, -right.shape[1]:] = 1  # BUG: Should be = right

    return np.hstack([cleft, cright])


# Test scenario: Pix2Sky_TAN() & (Linear1D & Linear1D)
# The nested compound (Linear1D & Linear1D) is represented as:
nested_compound = np.array([[1, 0],  # First Linear1D: input 0 -> output 0
                            [0, 1]]) # Second Linear1D: input 1 -> output 1

# Pix2Sky_TAN is non-separable (2 inputs, 2 outputs)
pix2sky = np.array([[1, 1],
                    [1, 1]])

print("=" * 60)
print("Testing the bug fix for nested compound models")
print("=" * 60)
print()

print("Left model (Pix2Sky_TAN): 2 inputs -> 2 outputs (non-separable)")
print(pix2sky)
print()

print("Right model (Linear1D & Linear1D): 2 inputs -> 2 outputs (separable)")
print(nested_compound)
print()

# Test the buggy version
print("-" * 60)
print("BUGGY version result:")
print("-" * 60)
buggy_result = _cstack_buggy(pix2sky, nested_compound)
print(buggy_result)
print()
print("Notice: Rows 2-3, columns 2-3 are all 1s - the separability is lost!")
print()

# Test the fixed version
print("-" * 60)
print("FIXED version result:")
print("-" * 60)
fixed_result = _cstack_fixed(pix2sky, nested_compound)
print(fixed_result)
print()

# Expected result
expected = np.array([[1, 1, 0, 0],
                     [1, 1, 0, 0],
                     [0, 0, 1, 0],
                     [0, 0, 0, 1]])

print("-" * 60)
print("Expected result:")
print("-" * 60)
print(expected)
print()

# Verify the fix
print("=" * 60)
if np.allclose(fixed_result, expected):
    print("✓ TEST PASSED: The fix correctly preserves separability!")
    print("  The nested compound model now has diagonal structure in rows 2-3")
else:
    print("✗ TEST FAILED: The result doesn't match expected")
    print("Difference:")
    print(fixed_result - expected)

print("=" * 60)
