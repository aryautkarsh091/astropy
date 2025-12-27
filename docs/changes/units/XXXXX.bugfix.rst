``Quantity.__array_ufunc__`` now returns ``NotImplemented`` instead of
raising ``ValueError`` when it cannot convert inputs, allowing duck-typed
array classes to handle operations via reflected operators.