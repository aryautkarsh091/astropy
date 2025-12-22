``Quantity.__array_ufunc__()`` now returns ``NotImplemented`` instead of raising
``ValueError`` when it encounters duck-typed arrays that cannot be converted.
This allows duck-typed array classes to properly use reflected operators with
``Quantity`` objects, even when unit conversion is required, in accordance with
the numpy ``__array_ufunc__`` protocol.
