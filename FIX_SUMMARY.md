# Fix Summary: IndexError in identify_format

## Problem

The issue was introduced in commit 2a0c5c6f5b982a76615c544854cd6e7d35c67c7f which simplified the `is_fits`, `is_votable`, and `is_hdf5` identifier functions by replacing:

```python
elif isinstance(args[0], (HDUList, TableHDU, BinTableHDU, GroupsHDU)):
    return True
else:
    return False
```

with:

```python
return isinstance(args[0], (HDUList, TableHDU, BinTableHDU, GroupsHDU))
```

This caused an `IndexError: tuple index out of range` when `args` was an empty tuple, which happens when calling `identify_format` with empty arguments like:

```python
identify_format("write", Table, "bububu.ecsv", None, [], {})
```

## Solution

The fix checks if `args` is non-empty before accessing `args[0]`:

### File 1: `astropy/io/fits/connect.py`

**Before (lines 62-72):**
```python
if fileobj is not None:
    pos = fileobj.tell()
    sig = fileobj.read(30)
    fileobj.seek(pos)
    return sig == FITS_SIGNATURE
elif filepath is not None:
    if filepath.lower().endswith(
        (".fits", ".fits.gz", ".fit", ".fit.gz", ".fts", ".fts.gz")
    ):
        return True
return isinstance(args[0], (HDUList, TableHDU, BinTableHDU, GroupsHDU))
```

**After (lines 62-74):**
```python
if fileobj is not None:
    pos = fileobj.tell()
    sig = fileobj.read(30)
    fileobj.seek(pos)
    return sig == FITS_SIGNATURE
elif filepath is not None:
    if filepath.lower().endswith(
        (".fits", ".fits.gz", ".fit", ".fit.gz", ".fts", ".fts.gz")
    ):
        return True
if args:
    return isinstance(args[0], (HDUList, TableHDU, BinTableHDU, GroupsHDU))
return False
```

### File 2: `astropy/io/misc/hdf5.py`

**Before (lines 44-60):**
```python
def is_hdf5(origin, filepath, fileobj, *args, **kwargs):
    if fileobj is not None:
        loc = fileobj.tell()
        try:
            signature = fileobj.read(8)
        finally:
            fileobj.seek(loc)
        return signature == HDF5_SIGNATURE
    elif filepath is not None:
        return filepath.endswith((".hdf5", ".h5"))

    try:
        import h5py
    except ImportError:
        return False
    else:
        return isinstance(args[0], (h5py.File, h5py.Group, h5py.Dataset))
```

**After (lines 44-62):**
```python
def is_hdf5(origin, filepath, fileobj, *args, **kwargs):
    if fileobj is not None:
        loc = fileobj.tell()
        try:
            signature = fileobj.read(8)
        finally:
            fileobj.seek(loc)
        return signature == HDF5_SIGNATURE
    elif filepath is not None:
        return filepath.endswith((".hdf5", ".h5"))

    if args:
        try:
            import h5py
        except ImportError:
            return False
        else:
            return isinstance(args[0], (h5py.File, h5py.Group, h5py.Dataset))
    return False
```

### File 3: `astropy/io/votable/connect.py`

**Before (lines 33-42):**
```python
if origin == "read":
    if fileobj is not None:
        try:
            result = is_votable(fileobj)
        finally:
            fileobj.seek(0)
        return result
    elif filepath is not None:
        return is_votable(filepath)
    return isinstance(args[0], (VOTableFile, VOTable))
```

**After (lines 33-44):**
```python
if origin == "read":
    if fileobj is not None:
        try:
            result = is_votable(fileobj)
        finally:
            fileobj.seek(0)
        return result
    elif filepath is not None:
        return is_votable(filepath)
    if args:
        return isinstance(args[0], (VOTableFile, VOTable))
    return False
```

## Tests Added

### Test 1: `astropy/io/fits/tests/test_connect.py`

Added `test_identify_format_with_empty_args()` function to test that:
1. `identify_format` with empty args doesn't raise IndexError
2. Non-FITS files are correctly identified as not FITS
3. FITS files are correctly identified by extension

### Test 2: `astropy/io/misc/tests/test_hdf5.py`

Added `test_identify_hdf5_with_empty_args()` function to test that:
1. `identify_format` with empty args doesn't raise IndexError for HDF5
2. Non-HDF5 files are correctly identified as not HDF5
3. HDF5 files are correctly identified by extension (.hdf5, .h5)

### Test 3: `astropy/io/votable/tests/table_test.py`

Added `test_identify_votable_with_empty_args()` function to test that:
1. `identify_format` with empty args doesn't raise IndexError for votable
2. Non-votable files are correctly identified as not votable

## Verification

The fixes ensure that:
1. `args` is checked for emptiness before accessing `args[0]`
2. `False` is returned when `args` is empty
3. No `IndexError` will be raised when `args` is an empty tuple
4. The original functionality is preserved when `args` contains HDU/VOTable/HDF5 objects

## Related Issue

This fix addresses the issue reported in the HENDRICS repository where cron tests started failing with:
```
IndexError: tuple index out of range
  File ".../astropy/io/fits/connect.py", line 72, in is_fits
    return isinstance(args[0], (HDUList, TableHDU, BinTableHDU, GroupsHDU))
```

The issue occurred when using `identify_format("write", Table, fname, None, [], {})` with an empty args list.
