``Quantity.__array_ufunc__`` now returns ``NotImplemented`` instead of raising
``ValueError`` or ``TypeError`` when it cannot convert an input value. This
allows duck-typed arrays to properly implement their reflected operators when
interacting with ``Quantity`` objects that have different but compatible units,
following the NumPy ``__array_ufunc__`` protocol.
