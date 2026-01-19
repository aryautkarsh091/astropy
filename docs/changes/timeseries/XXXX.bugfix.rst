Fixed misleading exception message in ``TimeSeries`` when required columns are
removed. The error now correctly identifies which required column(s) are missing
instead of showing confusing messages like "expected 'time' but found 'time'".
