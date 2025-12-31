``Quantity.__array_ufunc__()`` now returns ``NotImplemented`` instead of raising
``ValueError`` or ``TypeError`` when it encounters duck-typed arrays that it cannot
convert. This allows the duck-typed array's reflected operators (``__radd__``,
``__rsub__``, etc.) to be called, enabling better interoperability with
duck-typed array implementations that follow NumPy's ``__array_ufunc__`` protocol.
