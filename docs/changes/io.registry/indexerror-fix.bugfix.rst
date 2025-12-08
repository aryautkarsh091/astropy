Fixed ``IndexError`` in ``identify_format`` when called with empty ``args`` tuple.
The format identifier functions ``is_fits`` and ``is_votable`` now properly check
if ``args`` is non-empty before attempting to access ``args[0]``.
