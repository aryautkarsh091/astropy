Fixed incorrect parsing of CDS format units with multiple consecutive divisions.
Units like ``10+3J/m/s/kpc2`` are now correctly parsed as ``1000 J / (m * s * kpc^2)``
instead of ``1000 J * s / (m * kpc^2)``. The division operator is now correctly
left-associative as per mathematical convention.
