Fixed issue where ``NDDataRef`` mask propagation with ``handle_mask=np.bitwise_or``
(or other bitwise operations) would fail with a ``TypeError`` when one operand had
a mask and the other operand did not have a mask. The mask from the operand that
has one is now correctly propagated to the result.
