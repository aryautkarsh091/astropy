``Quantity.__array_ufunc__`` now returns ``NotImplemented`` instead of raising
``ValueError`` when it encounters inputs it cannot convert, allowing duck-typed
arrays to handle operations via their reflected methods (e.g., ``__radd__``).
This improves compatibility with custom array-like types that implement the
NumPy array protocol.
