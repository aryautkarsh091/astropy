Fixed incorrect unit parsing when reading CDS/MRT format tables with composite units
containing multiple consecutive divisions. Tables with units like ``10+3J/m/s/kpc2``
now correctly parse the units according to standard mathematical left-associativity.
