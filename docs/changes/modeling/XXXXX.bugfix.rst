Fixed a bug in ``separability_matrix`` where nested ``CompoundModel`` instances
would incorrectly compute separability, causing independent outputs to appear
dependent on each other.
