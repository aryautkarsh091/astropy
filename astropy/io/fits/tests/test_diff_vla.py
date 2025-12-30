# Licensed under a 3-clause BSD style license - see LICENSE.rst
"""
Regression test for VLA (Variable Length Array) comparison bug.

This tests the fix for the issue where FITSDiff would incorrectly report
differences between identical FITS files containing VLA columns.
"""
import numpy as np
import pytest

from astropy.io.fits import BinTableHDU, Column, FITSDiff, TableDataDiff


class TestVLADiff:
    """Test FITSDiff with Variable Length Arrays (VLA columns)."""

    def test_identical_vla_columns_q_format(self, tmp_path):
        """
        Test that comparing a file with Q-format VLA columns to itself
        reports no differences.

        Regression test for issue where FITSDiff incorrectly reported
        differences for identical VLA columns due to:
        1. Not checking for 'Q' format (only checked 'P')
        2. np.allclose broadcasting causing false matches for different shapes
        """
        # Create a VLA column with Q format (64-bit descriptors)
        col = Column('a', format='QD', array=[[0], [0, 0]])
        hdu = BinTableHDU.from_columns([col])

        # Write to file
        filepath = tmp_path / 'test_vla_q.fits'
        hdu.writeto(filepath, overwrite=True)

        # Compare file to itself - should be identical
        diff = FITSDiff(filepath, filepath)
        assert diff.identical, "File should be identical to itself"

    def test_identical_vla_columns_p_format(self, tmp_path):
        """
        Test that comparing a file with P-format VLA columns to itself
        reports no differences.
        """
        # Create a VLA column with P format (32-bit descriptors)
        col = Column('a', format='PI', array=[[1, 2], [3, 4, 5]])
        hdu = BinTableHDU.from_columns([col])

        # Write to file
        filepath = tmp_path / 'test_vla_p.fits'
        hdu.writeto(filepath, overwrite=True)

        # Compare file to itself - should be identical
        diff = FITSDiff(filepath, filepath)
        assert diff.identical, "File should be identical to itself"

    def test_different_vla_columns_different_shapes(self):
        """
        Test that VLA columns with different element shapes are correctly
        identified as different.
        """
        # Create two VLA columns with different data
        col_a = Column('a', format='QD', array=[[0], [0, 0]])
        col_b = Column('a', format='QD', array=[[0, 0], [0]])

        hdu_a = BinTableHDU.from_columns([col_a])
        hdu_b = BinTableHDU.from_columns([col_b])

        # Compare - should be different
        diff = TableDataDiff(hdu_a.data, hdu_b.data)
        assert not diff.identical, "Different VLA shapes should not be identical"
        assert diff.diff_total == 2, "Both rows should be different"

    def test_different_vla_columns_different_values(self):
        """
        Test that VLA columns with different values are correctly
        identified as different.
        """
        # Create two VLA columns with different values
        col_a = Column('a', format='QJ', array=[[1, 2], [3, 4]])
        col_b = Column('a', format='QJ', array=[[1, 2], [3, 5]])

        hdu_a = BinTableHDU.from_columns([col_a])
        hdu_b = BinTableHDU.from_columns([col_b])

        # Compare - should be different
        diff = TableDataDiff(hdu_a.data, hdu_b.data)
        assert not diff.identical, "Different VLA values should not be identical"
        assert diff.diff_total == 1, "One row should be different"

    def test_vla_columns_with_tolerance(self):
        """
        Test that VLA columns respect rtol/atol parameters for floating point
        comparisons.
        """
        # Create two VLA columns with slightly different floating point values
        col_a = Column('a', format='QD', array=[[1.0, 2.0], [3.0, 4.0]])
        col_b = Column('a', format='QD', array=[[1.0, 2.00001], [3.0, 4.0]])

        hdu_a = BinTableHDU.from_columns([col_a])
        hdu_b = BinTableHDU.from_columns([col_b])

        # Without tolerance - should be different
        diff = TableDataDiff(hdu_a.data, hdu_b.data, rtol=0, atol=0)
        assert not diff.identical, "Should detect small differences with zero tolerance"

        # With tolerance - should be identical
        diff = TableDataDiff(hdu_a.data, hdu_b.data, rtol=1e-4, atol=0)
        assert diff.identical, "Should ignore small differences within tolerance"

    def test_mixed_vla_and_regular_columns(self, tmp_path):
        """
        Test that files with both VLA and regular columns are compared correctly.
        """
        # Create columns with mix of VLA and regular
        col_vla = Column('vla', format='QD', array=[[0], [0, 0]])
        col_reg = Column('reg', format='J', array=[1, 2])

        hdu = BinTableHDU.from_columns([col_vla, col_reg])

        # Write to file
        filepath = tmp_path / 'test_mixed.fits'
        hdu.writeto(filepath, overwrite=True)

        # Compare file to itself - should be identical
        diff = FITSDiff(filepath, filepath)
        assert diff.identical, "File with mixed column types should be identical to itself"
