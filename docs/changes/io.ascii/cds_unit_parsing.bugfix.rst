Fixed incorrect unit parsing for MRT (CDS format) files with composite units
containing multiple division operators. Units like ``10+3J/m/s/kpc2`` are now
correctly parsed with left-associative division as required by the CDS standard,
resulting in ``1000 J / m / s / kpc^2`` instead of the incorrect
``1000 J s / (m kpc^2)``.
