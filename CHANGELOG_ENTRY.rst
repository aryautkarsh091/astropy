Changelog Entry for Double Single-Quote Fix
===========================================

This entry should be added to CHANGES.rst under the next version's "Bug Fixes" -> "astropy.io.fits" section:

astropy.io.fits
^^^^^^^^^^^^^^^

- Fixed an issue where FITS cards with string values containing double single-quotes
  (``''``, representing an escaped single quote) would be incorrectly parsed when the
  string was long enough to require CONTINUE cards. The bug occurred when the splitting
  logic broke escaped quote pairs across card boundaries. The fix ensures that quote
  pairs are never split. [#ISSUE_NUMBER]

Note: Replace [#ISSUE_NUMBER] with the actual GitHub issue number.
