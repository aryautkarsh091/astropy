# Licensed under a 3-clause BSD style license - see LICENSE.rst
"""
Test for improved error messages when required columns are missing.

This test addresses the issue where removing a required column from a TimeSeries
with multiple required columns produces a misleading error message.
"""

import pytest
from astropy.time import Time
from astropy.timeseries import TimeSeries


def test_required_column_removal_single():
    """Test error message when removing a single required column."""
    time = Time([50001, 50002, 50003], format='mjd')
    ts = TimeSeries(time=time, data={"flux": [99.9, 99.8, 99.7]})

    # Set additional required column
    ts._required_columns = ["time", "flux"]

    # Try to remove the required 'flux' column
    with pytest.raises(ValueError) as exc:
        ts.remove_column("flux")

    # Check that the error message correctly identifies the missing column
    error_msg = str(exc.value)
    assert "flux" in error_msg, "Error message should mention 'flux'"
    assert "missing" in error_msg, "Error message should mention 'missing'"
    # The error should NOT say "expected 'time' ... but found 'time'"
    assert not ("expected 'time'" in error_msg and "found 'time'" in error_msg), \
        "Error message should not say 'expected time but found time'"


def test_required_column_removal_multiple():
    """Test error message when removing multiple required columns."""
    time = Time([50001, 50002, 50003], format='mjd')
    ts = TimeSeries(time=time, data={"flux": [99.9, 99.8, 99.7], "mag": [1.0, 2.0, 3.0]})

    # Set multiple required columns
    ts._required_columns = ["time", "flux", "mag"]

    # Try to remove both required columns
    with pytest.raises(ValueError) as exc:
        ts.remove_columns(["flux", "mag"])

    # Check that the error message mentions the missing columns
    error_msg = str(exc.value)
    assert "flux" in error_msg, "Error message should mention 'flux'"
    assert "mag" in error_msg, "Error message should mention 'mag'"
    assert "missing" in error_msg, "Error message should mention 'missing'"


def test_required_column_wrong_order():
    """Test error message when columns are in wrong order."""
    time = Time([50001, 50002, 50003], format='mjd')
    ts = TimeSeries(time=time)

    # Try to add a column before 'time' (which should remain first)
    with pytest.raises(ValueError) as exc:
        ts.add_column([1, 2, 3], name='flux', index=0)

    # Check that error message identifies the column order issue
    error_msg = str(exc.value)
    assert "expected 'time'" in error_msg
    assert "found 'flux'" in error_msg


def test_keep_columns_without_required():
    """Test error message when using keep_columns without required columns."""
    time = Time([50001, 50002, 50003], format='mjd')
    ts = TimeSeries(time=time, data={"flux": [99.9, 99.8, 99.7], "mag": [1.0, 2.0, 3.0]})

    # Set additional required column
    ts._required_columns = ["time", "flux"]

    # Try to keep only columns that don't include a required column
    with pytest.raises(ValueError) as exc:
        ts.keep_columns(["time", "mag"])

    # Check that error message identifies the missing required column
    error_msg = str(exc.value)
    assert "flux" in error_msg, "Error message should mention the missing 'flux' column"
    assert "missing" in error_msg, "Error message should mention 'missing'"
