Fixed incorrect parsing of composite units with multiple divisions in CDS
format. Units like ``10+3J/m/s/kpc2`` are now correctly parsed with
left-associative division, resulting in ``1000 * J / (m * s * kpc^2)``
instead of the incorrect ``1000 * J * s / (m * kpc^2)``.