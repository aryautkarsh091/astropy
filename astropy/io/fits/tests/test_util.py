# Licensed under a 3-clause BSD style license - see LICENSE.rst

import gzip
import os
import signal
import sys

import numpy as np
import pytest
from numpy.testing import assert_equal

from astropy.io.fits import util
from astropy.io.fits.util import _rstrip_inplace, ignore_sigint
from astropy.utils.compat.optional_deps import HAS_PIL

if HAS_PIL:
    from PIL import Image

from .conftest import FitsTestCase


class TestUtils(FitsTestCase):
    @pytest.mark.skipif(sys.platform.startswith("win"), reason="Cannot test on Windows")
    def test_ignore_sigint(self):
        @ignore_sigint
        def test():
            with pytest.warns(UserWarning) as w:
                pid = os.getpid()
                os.kill(pid, signal.SIGINT)
                # One more time, for good measure
                os.kill(pid, signal.SIGINT)
            assert len(w) == 2
            assert (
                str(w[0].message) == "KeyboardInterrupt ignored until test is complete!"
            )

        pytest.raises(KeyboardInterrupt, test)

    def test_realign_dtype(self):
        """
        Tests a few corner-cases for numpy dtype creation.

        These originally were the reason for having a realign_dtype hack.
        """

        dt = np.dtype([("a", np.int32), ("b", np.int16)])
        names = dt.names
        formats = [dt.fields[name][0] for name in names]
        dt2 = np.dtype({"names": names, "formats": formats, "offsets": [0, 0]})
        assert dt2.itemsize == 4

        dt2 = np.dtype({"names": names, "formats": formats, "offsets": [0, 1]})
        assert dt2.itemsize == 4

        dt2 = np.dtype({"names": names, "formats": formats, "offsets": [1, 0]})
        assert dt2.itemsize == 5

        dt = np.dtype([("a", np.float64), ("b", np.int8), ("c", np.int8)])
        names = dt.names
        formats = [dt.fields[name][0] for name in names]
        dt2 = np.dtype({"names": names, "formats": formats, "offsets": [0, 0, 0]})
        assert dt2.itemsize == 8
        dt2 = np.dtype({"names": names, "formats": formats, "offsets": [0, 0, 1]})
        assert dt2.itemsize == 8
        dt2 = np.dtype({"names": names, "formats": formats, "offsets": [0, 0, 27]})
        assert dt2.itemsize == 28


class TestUtilMode(FitsTestCase):
    """
    The high-level tests are partially covered by
    test_core.TestConvenienceFunctions.test_fileobj_mode_guessing
    but added some low-level tests as well.
    """

    def test_mode_strings(self):
        # A string signals that the file should be opened so the function
        # should return None, because it's simply not opened yet.
        assert util.fileobj_mode("tmp1.fits") is None

    @pytest.mark.skipif(not HAS_PIL, reason="requires pil")
    def test_mode_pil_image(self):
        img = np.random.randint(0, 255, (5, 5, 3)).astype(np.uint8)
        result = Image.fromarray(img)

        result.save(self.temp("test_simple.jpg"))
        # PIL doesn't support append mode. So it will always use binary read.
        with Image.open(self.temp("test_simple.jpg")) as fileobj:
            assert util.fileobj_mode(fileobj) == "rb"

    def test_mode_gzip(self):
        # Open a gzip in every possible (gzip is binary or "touch" only) way
        # and check if the mode was correctly identified.

        # The lists consist of tuples: filenumber, given mode, identified mode
        # The filenumber must be given because read expects the file to exist
        # and x expects it to NOT exist.
        num_mode_resmode = [
            (0, "a", "ab"),
            (0, "ab", "ab"),
            (0, "w", "wb"),
            (0, "wb", "wb"),
            (1, "x", "xb"),
            (1, "r", "rb"),
            (1, "rb", "rb"),
        ]

        for num, mode, res in num_mode_resmode:
            filename = self.temp(f"test{num}.gz")
            with gzip.GzipFile(filename, mode) as fileobj:
                assert util.fileobj_mode(fileobj) == res

    def test_mode_normal_buffering(self):
        # Use the python IO with buffering parameter. Binary mode only:

        # see "test_mode_gzip" for explanation of tuple meanings.
        num_mode_resmode = [
            (0, "ab", "ab"),
            (0, "wb", "wb"),
            (1, "xb", "xb"),
            (1, "rb", "rb"),
        ]
        for num, mode, res in num_mode_resmode:
            filename = self.temp(f"test1{num}.dat")
            with open(filename, mode, buffering=0) as fileobj:
                assert util.fileobj_mode(fileobj) == res

    def test_mode_normal_no_buffering(self):
        # Python IO without buffering

        # see "test_mode_gzip" for explanation of tuple meanings.
        num_mode_resmode = [
            (0, "a", "a"),
            (0, "ab", "ab"),
            (0, "w", "w"),
            (0, "wb", "wb"),
            (1, "x", "x"),
            (1, "r", "r"),
            (1, "rb", "rb"),
        ]
        for num, mode, res in num_mode_resmode:
            filename = self.temp(f"test2{num}.dat")
            with open(filename, mode) as fileobj:
                assert util.fileobj_mode(fileobj) == res

    def test_mode_normalization(self):
        # Use the normal python IO in append mode with all possible permutation
        # of the "mode" letters.

        # Tuple gives a file name suffix, the given mode and the functions
        # return. The filenumber is only for consistency with the other
        # test functions. Append can deal with existing and not existing files.
        for num, mode, res in [
            (0, "a", "a"),
            (0, "a+", "a+"),
            (0, "ab", "ab"),
            (0, "a+b", "ab+"),
            (0, "ab+", "ab+"),
        ]:
            filename = self.temp(f"test3{num}.dat")
            with open(filename, mode) as fileobj:
                assert util.fileobj_mode(fileobj) == res


def test_words_group_no_split_in_quote_escape():
    """
    Test that _words_group does not split in the middle of escaped quotes.

    This is a regression test for a bug where strings with escaped single quotes
    (represented as '') could be split incorrectly when the string was long enough
    to require multiple CONTINUE cards. The bug occurred when the split happened
    to fall between the two quotes of an escape sequence, causing them to be
    interpreted as two separate escape sequences during parsing.

    See: https://github.com/astropy/astropy/issues/<issue_number>
    """
    from astropy.io.fits.util import _words_group

    # Test case 1: String ending with '''' (two escaped quotes)
    # When split at width 67, the algorithm should not split between any pair
    # of quotes
    test_string = "x" * 65 + "''''"  # len=69
    words = _words_group(test_string, 67)

    # The string should be split, but not in the middle of a quote pair
    # Verify reconstruction works
    assert "".join(words) == test_string

    # Check that no word ends with an odd number of consecutive quotes
    # (unless it's the last word and the original string ended with odd quotes)
    for i, word in enumerate(words[:-1]):  # Check all but last word
        quote_count = 0
        for j in range(len(word) - 1, -1, -1):
            if word[j] == "'":
                quote_count += 1
            else:
                break
        # If a word ends with quotes, it should be an even number
        if quote_count > 0:
            assert quote_count % 2 == 0, (
                f"Word {i} ends with {quote_count} quotes (odd number), "
                f"indicating a split in the middle of an escape sequence"
            )

    # Test case 2: Various lengths that trigger the bug
    for n in [65, 67, 68]:
        test_string = "x" * n + "''''"
        words = _words_group(test_string, 67)
        assert "".join(words) == test_string

    # Test case 3: Quotes in the middle
    test_string = "x" * 30 + "''''" + "x" * 30
    words = _words_group(test_string, 67)
    assert "".join(words) == test_string


def test_rstrip_inplace():
    # Incorrect type
    s = np.array([1, 2, 3])
    with pytest.raises(TypeError) as exc:
        _rstrip_inplace(s)
    assert exc.value.args[0] == "This function can only be used on string arrays"

    # Bytes array
    s = np.array(["a ", " b", " c c   "], dtype="S6")
    _rstrip_inplace(s)
    assert_equal(s, np.array(["a", " b", " c c"], dtype="S6"))

    # Unicode array
    s = np.array(["a ", " b", " c c   "], dtype="U6")
    _rstrip_inplace(s)
    assert_equal(s, np.array(["a", " b", " c c"], dtype="U6"))

    # 2-dimensional array
    s = np.array([["a ", " b"], [" c c   ", " a "]], dtype="S6")
    _rstrip_inplace(s)
    assert_equal(s, np.array([["a", " b"], [" c c", " a"]], dtype="S6"))

    # 3-dimensional array
    s = np.repeat(" a a ", 24).reshape((2, 3, 4))
    _rstrip_inplace(s)
    assert_equal(s, " a a")

    # 3-dimensional non-contiguous array
    s = np.repeat(" a a ", 1000).reshape((10, 10, 10))[:2, :3, :4]
    _rstrip_inplace(s)
    assert_equal(s, " a a")
