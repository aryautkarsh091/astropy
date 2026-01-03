``FITSDiff`` now correctly handles Q format variable-length arrays (VLAs) when
comparing identical FITS files. Previously, Q format VLAs were incorrectly
compared using object identity rather than array equality, causing false
difference reports.
