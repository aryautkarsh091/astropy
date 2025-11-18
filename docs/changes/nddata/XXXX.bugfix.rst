Fixed a bug in ``NDDataRef`` where mask propagation would fail with a ``TypeError``
when one operand had a mask and the other did not, and ``handle_mask`` was set to a
callable like ``numpy.bitwise_or``. The mask from the operand that has one is now
correctly propagated to the result.
