``Quantity.__array_ufunc__()`` now returns ``NotImplemented`` instead of raising
``ValueError`` when it cannot handle conversion of incompatible duck array types.
This allows duck arrays implementing ``__array_ufunc__`` to properly interoperate
with ``Quantity`` through reflected operators (e.g., ``__radd__``), enabling
operations like ``(1 * u.m) + DuckArray(1 * u.mm)`` to work correctly when the
duck array has compatible but different units.
