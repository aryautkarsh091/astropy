Fixed mask propagation in NDData arithmetic operations when one operand
lacks a mask. Previously, operations with integer masks and handle_mask
set to np.bitwise_or would raise a TypeError. Now the mask from the
operand that has one is correctly copied to the result.
