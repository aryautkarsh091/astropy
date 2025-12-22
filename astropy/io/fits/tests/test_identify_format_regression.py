"""
Regression test for IndexError in identify_format with empty args.

Related to GitHub issue where is_fits() was trying to access args[0]
without checking if args is empty, causing IndexError: tuple index out of range.

This was introduced by commit 2a0c5c6f5b982a76615c544854cd6e7d35c67c7f
which simplified the return statement but removed the check for empty args.
"""

import pytest

from astropy.io.fits import BinTableHDU, GroupsHDU, HDUList, TableHDU
from astropy.io.fits.connect import is_fits


class TestIsFitsWithEmptyArgs:
    """Test is_fits handles empty args without IndexError"""

    def test_is_fits_with_empty_args_and_non_fits_extension(self):
        """Test that is_fits returns False for non-FITS file with empty args"""
        # This was causing IndexError before the fix
        result = is_fits("write", "bububu.ecsv", None)
        assert result is False

    def test_is_fits_with_empty_args_and_fits_extension(self):
        """Test that is_fits returns True for FITS file extension"""
        result = is_fits("write", "test.fits", None)
        assert result is True

        result = is_fits("write", "test.fit", None)
        assert result is True

        result = is_fits("write", "test.fts", None)
        assert result is True

    def test_is_fits_with_empty_args_and_gzipped_fits(self):
        """Test that is_fits returns True for gzipped FITS file extension"""
        result = is_fits("write", "test.fits.gz", None)
        assert result is True

        result = is_fits("write", "test.fit.gz", None)
        assert result is True

    def test_is_fits_with_hdu_object_in_args(self):
        """Test that is_fits returns True when args contains HDU object"""
        hdulist = HDUList()
        result = is_fits("write", None, None, hdulist)
        assert result is True

        # Test with other HDU types
        bintable = BinTableHDU()
        result = is_fits("write", None, None, bintable)
        assert result is True

    def test_is_fits_with_non_hdu_in_args(self):
        """Test that is_fits returns False when args contains non-HDU object"""
        result = is_fits("write", None, None, "not an HDU")
        assert result is False

        result = is_fits("write", None, None, 123)
        assert result is False

    def test_is_fits_with_empty_args_and_no_filepath(self):
        """Test that is_fits returns False when both filepath and args are empty"""
        result = is_fits("write", None, None)
        assert result is False
