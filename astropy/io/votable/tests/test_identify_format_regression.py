"""
Regression test for IndexError in identify_format with empty args for VOTable.

Related to GitHub issue where is_votable() was trying to access args[0]
without checking if args is empty, causing IndexError: tuple index out of range.

This was introduced by commit 2a0c5c6f5b982a76615c544854cd6e7d35c67c7f
which simplified the return statement but removed the check for empty args.
"""

import pytest

from astropy.io.votable.connect import is_votable
from astropy.io.votable.tree import Table as VOTable
from astropy.io.votable.tree import VOTableFile


class TestIsVotableWithEmptyArgs:
    """Test is_votable handles empty args without IndexError"""

    def test_is_votable_with_write_origin(self):
        """Test that is_votable returns False for write origin"""
        # write origin should always return False
        result = is_votable("write", "test.xml", None)
        assert result is False

        result = is_votable("write", None, None)
        assert result is False

    def test_is_votable_with_read_origin_and_empty_args(self):
        """Test that is_votable returns False for read with empty args"""
        # This was causing IndexError before the fix
        result = is_votable("read", None, None)
        assert result is False

    def test_is_votable_with_votable_object_in_args(self):
        """Test that is_votable returns True when args contains VOTable object"""
        votable_file = VOTableFile()
        result = is_votable("read", None, None, votable_file)
        assert result is True

    def test_is_votable_with_non_votable_in_args(self):
        """Test that is_votable returns False when args contains non-VOTable object"""
        result = is_votable("read", None, None, "not a votable")
        assert result is False

        result = is_votable("read", None, None, 123)
        assert result is False
