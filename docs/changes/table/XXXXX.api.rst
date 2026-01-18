Adding a structured ``numpy`` array directly to a ``Table`` now emits a
``FutureWarning``. Previously, structured arrays were automatically converted
to ``NdarrayMixin``. In version 5.2 and later, they will be stored as regular
``Column`` objects instead. To avoid this warning, explicitly wrap the
structured array in a ``Column``: ``Column(array, name=name)``.
