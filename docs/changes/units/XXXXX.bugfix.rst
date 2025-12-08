``Quantity.__array_ufunc__()`` now returns ``NotImplemented`` instead of
raising ``ValueError`` or ``TypeError`` when the converter cannot handle
an input. This allows duck-typed array classes to implement their own
``__array_ufunc__`` behavior and enables reflected operations to work
correctly when the left operand is a ``Quantity`` with different (but
convertible) units than a duck array on the right.
