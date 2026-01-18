``Quantity.__array_ufunc__()`` now returns ``NotImplemented`` instead of raising
``ValueError`` when it cannot convert input arguments to the required units. This
allows duck-typed array classes to properly use their reflected arithmetic operations
(e.g., ``__radd__``) when interacting with Quantity objects that have incompatible
but convertible units.
