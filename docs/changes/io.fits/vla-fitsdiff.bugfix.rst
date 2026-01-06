Fixed ``io.fits.FITSDiff`` incorrectly reporting differences between identical
files when comparing FITS tables containing Variable Length Array (VLA) columns
with Q format (64-bit descriptors). The comparison now correctly handles both P
and Q format VLA columns.
