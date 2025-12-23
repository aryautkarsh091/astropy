``Quantity.__array_ufunc__()`` now returns ``NotImplemented`` instead of raising
``ValueError`` when it encounters incompatible duck-typed arrays during unit
conversion. This allows the duck-typed array's reflected operators (e.g.,
``__radd__``) to handle the operation, enabling better interoperability with
custom array-like objects.
