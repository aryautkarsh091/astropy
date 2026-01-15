``Quantity.__array_ufunc__()`` now returns ``NotImplemented`` instead of raising
``ValueError`` when it cannot handle the operation with incompatible duck-typed
arrays. This allows duck-typed arrays to properly implement reflected operators
when ``Quantity`` is the left operand, following NumPy's ``__array_ufunc__``
protocol specification.
