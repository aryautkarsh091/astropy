``Quantity.__array_ufunc__`` now returns ``NotImplemented`` instead of raising
``ValueError`` when it encounters incompatible duck array types during unit
conversion. This allows duck array implementations to handle operations via
their reflected operators (e.g., ``__radd__``, ``__rmul__``) when the left
operand is a ``Quantity`` with different but compatible units.
