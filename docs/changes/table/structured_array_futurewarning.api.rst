Adding a structured ``numpy`` array directly to a ``Table`` now raises a
``FutureWarning``. The structured array is automatically converted to
``NdarrayMixin``, which may not be fully supported by all table operations.
To avoid this warning and ensure full support, wrap the structured array in
a ``Column`` explicitly using ``Column(data)``. In a future version (5.2 or
later), structured arrays will be added as ``Column`` by default.
