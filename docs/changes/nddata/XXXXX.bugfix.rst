Fixed ``NDDataRef`` mask propagation when one operand does not have a mask
and ``handle_mask`` is set to ``np.bitwise_or`` or other bitwise operations.
Previously this would raise a ``TypeError`` when trying to apply bitwise
operations between an integer and ``None``.
