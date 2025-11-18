Fixed incorrect unit parsing when reading MRT (CDS format) files with
composite units containing multiple divisions. Units specified in the
Byte-by-byte Description section are now correctly parsed according to
the CDS standard, where division is left-associative.