Fixed misleading exception message when required columns are removed from
``TimeSeries`` or ``BinnedTimeSeries`` objects. The error message now clearly
indicates which required columns are missing instead of displaying a confusing
message like "expected 'time' as the first column but found 'time'".