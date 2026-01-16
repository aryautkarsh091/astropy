``Quantity.__array_ufunc__()`` now returns ``NotImplemented`` instead of raising
``ValueError`` when it cannot handle the inputs, allowing duck-typed array classes
to implement reflected operations (``__radd__``, ``__rsub__``, etc.) as specified
in NEP 13. This enables better interoperability with custom array types that wrap
or duck-type ``Quantity``.
