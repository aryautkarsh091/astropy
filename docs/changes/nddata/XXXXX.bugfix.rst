Fixed ``NDDataRef`` mask propagation when one operand lacks a mask and
``handle_mask`` is set to a bitwise operation like ``np.bitwise_or``. Previously,
arithmetic operations would raise a ``TypeError`` when attempting to apply
bitwise operations between a mask array and ``None``.