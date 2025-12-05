``Quantity.__array_ufunc__`` now returns ``NotImplemented`` instead of raising
``ValueError`` when it cannot handle incompatible duck-typed array inputs. This
allows the other operand's reflected operators to be tried, enabling proper
interoperability with duck-typed arrays that implement the NumPy array protocol.
