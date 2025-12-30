``Quantity.__array_ufunc__`` now returns ``NotImplemented`` instead of raising
``ValueError`` when it cannot handle input types during unit conversion. This
allows duck array types to properly handle operations via their own
``__array_ufunc__`` or reflected arithmetic operators, enabling better
interoperability with external array-like libraries.
