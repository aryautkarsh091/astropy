# Licensed under a 3-clause BSD style license - see LICENSE.rst
"""
Test for nested CompoundModel separability bug.

This test verifies that the separability_matrix function correctly computes
separability for nested CompoundModels.
"""

import numpy as np
import pytest
from numpy.testing import assert_array_equal

from astropy.modeling import models
from astropy.modeling.separable import separability_matrix


def test_nested_compound_separability():
    """
    Test that nested compound models have the same separability as
    non-nested equivalents.

    This is a regression test for a bug where:
        m.Pix2Sky_TAN() & (m.Linear1D(10) & m.Linear1D(5))
    produced incorrect separability compared to:
        m.Pix2Sky_TAN() & m.Linear1D(10) & m.Linear1D(5)
    """
    # Create a simple nested compound model
    cm = models.Linear1D(10) & models.Linear1D(5)

    # Verify the nested compound is diagonal/separable
    expected_cm = np.array([[True, False],
                            [False, True]])
    assert_array_equal(separability_matrix(cm), expected_cm)

    # Create a non-nested version
    model_non_nested = models.Pix2Sky_TAN() & models.Linear1D(10) & models.Linear1D(5)

    # Create a nested version (this was buggy)
    model_nested = models.Pix2Sky_TAN() & cm

    # Both should produce the same separability matrix
    expected = np.array([[True,  True, False, False],
                        [True,  True, False, False],
                        [False, False, True, False],
                        [False, False, False, True]])

    result_non_nested = separability_matrix(model_non_nested)
    result_nested = separability_matrix(model_nested)

    assert_array_equal(result_non_nested, expected,
                      err_msg="Non-nested model has incorrect separability")
    assert_array_equal(result_nested, expected,
                      err_msg="Nested model has incorrect separability")


def test_nested_compound_left_side():
    """
    Test nested compound on the left side of the & operator.
    """
    cm = models.Linear1D(10) & models.Linear1D(5)
    model = cm & models.Pix2Sky_TAN()

    expected = np.array([[True, False, False, False],
                        [False, True, False, False],
                        [False, False, True,  True],
                        [False, False, True,  True]])

    result = separability_matrix(model)
    assert_array_equal(result, expected)


def test_doubly_nested_compound():
    """
    Test compound models nested on both sides.
    """
    cm1 = models.Linear1D(1) & models.Linear1D(2)
    cm2 = models.Linear1D(3) & models.Linear1D(4)
    model = cm1 & cm2

    # Should be a 4x4 diagonal matrix
    expected = np.array([[True, False, False, False],
                        [False, True, False, False],
                        [False, False, True, False],
                        [False, False, False, True]])

    result = separability_matrix(model)
    assert_array_equal(result, expected)


def test_deeply_nested_compound():
    """
    Test deeply nested compound models.
    """
    cm1 = models.Linear1D(1) & models.Linear1D(2)
    cm2 = cm1 & models.Linear1D(3)
    cm3 = models.Linear1D(0) & cm2

    # Should be a 4x4 diagonal matrix
    expected = np.array([[True, False, False, False],
                        [False, True, False, False],
                        [False, False, True, False],
                        [False, False, False, True]])

    result = separability_matrix(cm3)
    assert_array_equal(result, expected)


def test_nested_non_separable():
    """
    Test that nested non-separable models work correctly.
    """
    # Rotation2D is not separable (couples both inputs)
    cm = models.Rotation2D(45) & models.Linear1D(1)

    expected = np.array([[True,  True, False],
                        [True,  True, False],
                        [False, False, True]])

    result = separability_matrix(cm)
    assert_array_equal(result, expected)

    # Now nest it
    model = models.Linear1D(0) & cm

    expected_nested = np.array([[True, False, False, False],
                               [False, True,  True, False],
                               [False, True,  True, False],
                               [False, False, False, True]])

    result_nested = separability_matrix(model)
    assert_array_equal(result_nested, expected_nested)
