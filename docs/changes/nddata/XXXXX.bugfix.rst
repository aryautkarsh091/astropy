Fixed a bug in ``NDDataRef`` mask propagation where arithmetic operations with
``handle_mask=np.bitwise_or`` (or other callable mask handlers) would fail with a
``TypeError`` when one operand had a mask and the other did not. The mask from the
operand that has one is now correctly propagated to the result.
