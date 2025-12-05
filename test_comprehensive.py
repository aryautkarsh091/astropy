#!/usr/bin/env python
"""Comprehensive test for the separability fix without full astropy installation."""
import sys
import numpy as np
from numpy.testing import assert_allclose

# Import the fixed functions directly from the module file
sys.path.insert(0, '/app/.stitch-workspace/astropy')

# Read and execute the separable.py module
with open('/app/.stitch-workspace/astropy/astropy/modeling/separable.py', 'r') as f:
    separable_code = f.read()

# Create a minimal mock of the modeling module
class MockModel:
    def __init__(self, n_inputs, n_outputs, separable=True):
        self.n_inputs = n_inputs
        self.n_outputs = n_outputs
        self.separable = separable

    def _calculate_separability_matrix(self):
        return NotImplemented

class MockCompoundModel(MockModel):
    def __init__(self, left, right, op):
        self.left = left
        self.right = right
        self.op = op
        self.n_inputs = left.n_inputs + right.n_inputs
        self.n_outputs = left.n_outputs + right.n_outputs

class MockMapping(MockModel):
    def __init__(self, mapping):
        self.mapping = mapping
        self.n_inputs = max(mapping) + 1
        self.n_outputs = len(mapping)
        self.separable = True

# Create a namespace for executing the code
namespace = {
    'np': np,
    'Model': MockModel,
    'CompoundModel': MockCompoundModel,
    'Mapping': MockMapping,
    'ModelDefinitionError': Exception,
    '__all__': ["is_separable", "separability_matrix"]
}

# Execute the module code
exec(separable_code, namespace)

# Extract the functions we need
_cstack = namespace['_cstack']
_coord_matrix = namespace['_coord_matrix']

print("=" * 70)
print("COMPREHENSIVE TEST FOR NESTED COMPOUND MODEL SEPARABILITY FIX")
print("=" * 70)
print()

# Test 1: Basic _cstack with matrices
print("Test 1: Basic _cstack operation with matrices")
print("-" * 70)
left = np.array([[1, 0], [0, 1]])
right = np.array([[1, 0], [0, 1]])
result = _cstack(left, right)
expected = np.array([[1, 0, 0, 0],
                     [0, 1, 0, 0],
                     [0, 0, 1, 0],
                     [0, 0, 0, 1]])
try:
    assert_allclose(result, expected)
    print("✓ PASS: Basic stacking preserves diagonal structure")
except AssertionError:
    print("✗ FAIL: Basic stacking is incorrect")
    print("Expected:", expected)
    print("Got:", result)
print()

# Test 2: The bug scenario - non-separable & separable
print("Test 2: Non-separable model & separable nested compound")
print("-" * 70)
# Pix2Sky_TAN-like model (2x2, all ones - non-separable)
left = np.array([[1, 1],
                 [1, 1]])
# Nested compound (Linear1D & Linear1D) - 2x2 identity
right = np.array([[1, 0],
                  [0, 1]])
result = _cstack(left, right)
expected = np.array([[1, 1, 0, 0],
                     [1, 1, 0, 0],
                     [0, 0, 1, 0],
                     [0, 0, 0, 1]])
try:
    assert_allclose(result, expected)
    print("✓ PASS: Nested compound separability is preserved")
    print("  Top-left (2x2): Non-separable model with all 1s")
    print("  Bottom-right (2x2): Separable nested compound with diagonal structure")
except AssertionError:
    print("✗ FAIL: Nested compound separability is NOT preserved")
    print("Expected:")
    print(expected)
    print("Got:")
    print(result)
print()

# Test 3: Multiple levels of nesting
print("Test 3: More complex nesting scenario")
print("-" * 70)
# Three stacked 1-input models
model1 = np.array([[1]])
model2 = np.array([[1]])
# Stack model1 and model2
nested1 = _cstack(model1, model2)
print(f"  Step 1: model1 & model2 = \n{nested1}")

# Now stack with a third model
model3 = np.array([[1]])
result = _cstack(nested1, model3)
expected = np.array([[1, 0, 0],
                     [0, 1, 0],
                     [0, 0, 1]])
print(f"  Step 2: (model1 & model2) & model3 = \n{result}")
try:
    assert_allclose(result, expected)
    print("✓ PASS: Multiple levels of nesting work correctly")
except AssertionError:
    print("✗ FAIL: Multiple levels of nesting failed")
    print("Expected:", expected)
    print("Got:", result)
print()

# Test 4: Mixed models
print("Test 4: Mixed separable and non-separable models")
print("-" * 70)
# A 2x1 model (non-separable: 1 input affects 2 outputs)
left = np.array([[1],
                 [1]])
# A 2x2 identity (separable)
right = np.array([[1, 0],
                  [0, 1]])
result = _cstack(left, right)
expected = np.array([[1, 0, 0],
                     [1, 0, 0],
                     [0, 1, 0],
                     [0, 0, 1]])
print(f"Result:\n{result}")
try:
    assert_allclose(result, expected)
    print("✓ PASS: Mixed separable/non-separable models handled correctly")
except AssertionError:
    print("✗ FAIL: Mixed models not handled correctly")
    print("Expected:", expected)
    print("Got:", result)
print()

print("=" * 70)
print("ALL TESTS COMPLETED")
print("=" * 70)
