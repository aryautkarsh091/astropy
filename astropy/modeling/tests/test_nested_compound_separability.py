# Licensed under a 3-clause BSD style license - see LICENSE.rst
"""
Test for nested compound model separability bug.
"""

import numpy as np
from numpy.testing import assert_array_equal

from astropy.modeling import models
from astropy.modeling.separable import separability_matrix


def test_nested_compound_separability():
    """
    Test that nested compound models compute separability correctly.

    Regression test for issue where separability_matrix did not handle
    nested CompoundModels correctly.
    """
    # Create a simple compound model
    cm = models.Linear1D(10) & models.Linear1D(5)

    # The separability matrix should be diagonal
    expected_cm = np.array([[True, False],
                            [False, True]])
    assert_array_equal(separability_matrix(cm), expected_cm)

    # Create a non-nested version
    non_nested = models.Pix2Sky_TAN() & models.Linear1D(10) & models.Linear1D(5)
    expected_non_nested = np.array([[True, True, False, False],
                                     [True, True, False, False],
                                     [False, False, True, False],
                                     [False, False, False, True]])
    assert_array_equal(separability_matrix(non_nested), expected_non_nested)

    # Create a nested version - should give the same result as non-nested
    nested = models.Pix2Sky_TAN() & cm
    # This should match the non-nested version, but previously had a bug
    # where the last two rows were [False, False, True, True] for both rows
    assert_array_equal(separability_matrix(nested), expected_non_nested)


def test_more_complex_nested_separability():
    """Test more complex nesting scenarios."""
    # Test with different nesting combinations
    cm1 = models.Shift(1) & models.Shift(2)
    cm2 = models.Scale(1) & models.Scale(2)

    # Nested composition
    nested = cm1 | cm2

    # Non-nested equivalent
    non_nested = (models.Shift(1) & models.Shift(2)) | (models.Scale(1) & models.Scale(2))

    # Both should give the same separability matrix (diagonal)
    expected = np.array([[True, False],
                         [False, True]])
    assert_array_equal(separability_matrix(nested), expected)
    assert_array_equal(separability_matrix(non_nested), expected)


def test_deeply_nested_separability():
    """Test deeply nested compound models."""
    # Create a deeply nested structure
    cm1 = models.Shift(1) & models.Shift(2)
    cm2 = cm1 & models.Shift(3)
    cm3 = cm2 & models.Shift(4)

    # All should be separable (diagonal matrix)
    expected = np.array([[True, False, False, False],
                         [False, True, False, False],
                         [False, False, True, False],
                         [False, False, False, True]])
    assert_array_equal(separability_matrix(cm3), expected)
