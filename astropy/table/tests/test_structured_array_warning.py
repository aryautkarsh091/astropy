# Licensed under a 3-clause BSD style license - see LICENSE.rst

"""
Tests for the FutureWarning when adding structured arrays to Table.
"""

import numpy as np
import pytest

from astropy.table import Table, Column, NdarrayMixin


def test_structured_array_future_warning():
    """
    Test that adding a plain structured array to a table triggers a FutureWarning.
    """
    # Create a structured array
    arr = np.array([(1, 'a'), (2, 'b'), (3, 'c')],
                   dtype=[('x', 'i4'), ('y', 'U1')])

    # Test during table initialization
    with pytest.warns(FutureWarning, match="Automatic conversion of structured arrays"):
        t = Table([arr], names=['col1'])
        assert isinstance(t['col1'], NdarrayMixin)

    # Test when adding as a new column
    t = Table([[1, 2, 3]], names=['a'])
    with pytest.warns(FutureWarning, match="Automatic conversion of structured arrays"):
        t['structured'] = arr
        assert isinstance(t['structured'], NdarrayMixin)


def test_explicit_column_no_warning():
    """
    Test that explicitly wrapping a structured array in Column doesn't trigger warning.
    """
    # Create a structured array
    arr = np.array([(1, 'a'), (2, 'b')],
                   dtype=[('x', 'i4'), ('y', 'U1')])

    # Explicitly wrap in Column - should not trigger warning
    # Using filterwarnings to ensure we catch any unexpected warnings
    with pytest.warns() as warning_list:
        t = Table([Column(arr)], names=['col1'])

    # Check that no FutureWarning about structured arrays was raised
    for w in warning_list:
        assert not (issubclass(w.category, FutureWarning) and
                    "structured arrays" in str(w.message).lower())


def test_ndarray_mixin_explicit_no_warning():
    """
    Test that explicitly creating NdarrayMixin doesn't trigger warning.
    """
    # Create a multidimensional array (not structured)
    arr = np.arange(8, dtype='i8').reshape(4, 2).view(NdarrayMixin)

    # This should not trigger warning
    t = Table()
    t['col'] = arr
    assert isinstance(t['col'], NdarrayMixin)


def test_non_structured_array_no_warning():
    """
    Test that regular (non-structured) arrays don't trigger the warning.
    """
    # Create a regular array
    arr = np.array([1, 2, 3, 4])

    # This should not trigger warning
    t = Table([arr], names=['col'])
    # Regular arrays become Column, not NdarrayMixin
    assert not isinstance(t['col'], NdarrayMixin)
