``Quantity.__array_ufunc__()`` now returns ``NotImplemented`` instead of raising
``ValueError`` or ``TypeError`` when it cannot handle the conversion of input
arguments. This allows duck array types to interoperate with ``Quantity`` by
ensuring that reflected operators (e.g., ``__radd__``) are called appropriately
when the left operand cannot handle the operation.
