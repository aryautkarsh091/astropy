Fixed a bug where double single-quotes ('') in FITS card string values were
incorrectly converted to single quotes (') when the values were long enough to
require CONTINUE cards. This occurred when escaped quote pairs were split across
card boundaries during formatting.
