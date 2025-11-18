``Quantity.__array_ufunc__()`` now returns ``NotImplemented`` instead of raising
a ``ValueError`` when it cannot convert input types, allowing duck-typed arrays
to handle operations via their own ``__array_ufunc__`` or reflected methods such
as ``__radd__``, ``__rmul__``, etc.
