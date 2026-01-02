Fixed ``Card._format_float()`` to use more compact float representations when
possible. Previously, float values like ``0.009125`` would be formatted as
``0.009124999999999999``, causing unnecessary comment truncation in FITS cards.
Now, Python's default string representation is used when it is shorter and
accurately represents the value, allowing valid FITS cards that were previously
impossible to create via ``io.fits.Card``.
