``Quantity.__array_ufunc__`` now returns ``NotImplemented`` instead of raising
``ValueError`` when it encounters duck-typed arrays that cannot be converted to
standard numeric types. This allows operations between ``Quantity`` objects and
duck-typed arrays with compatible but different units to properly fall back to
the reflected operation (e.g., ``__radd__``, ``__rmul__``) on the duck array,
enabling better interoperability with third-party array-like types.
