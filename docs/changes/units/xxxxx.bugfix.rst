``Quantity.__array_ufunc__()`` now returns ``NotImplemented`` instead of raising
``ValueError`` when it encounters duck-typed array-like objects that it cannot
convert. This allows such objects to handle operations via their reflected
methods (e.g., ``__radd__``), enabling better interoperability with external
libraries that implement Quantity-like classes.
