Fixed incorrect parsing of CDS format units with multiple consecutive divisions.
Units like ``10+3J/m/s/kpc2`` are now correctly parsed as ``1000 J / (m s kpc2)``
instead of the incorrect ``1000 J s / (kpc2 m)``. This affects reading MRT files
with composite units.
