Fixed incorrect unit parsing when reading MRT (CDS format) files with composite
units containing multiple consecutive divisions. Units like ``10+3J/m/s/kpc2``
are now correctly interpreted as ``1000 J / (m s kpc2)``.
