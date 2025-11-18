Fixed a bug in ``NDDataRef`` mask propagation where arithmetic operations
would fail with a ``TypeError`` when one operand had a mask and the other
did not, and a callable mask handler like ``numpy.bitwise_or`` was used.
