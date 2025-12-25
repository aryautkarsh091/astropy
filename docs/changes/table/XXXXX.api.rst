A ``FutureWarning`` is now emitted when structured ``numpy`` arrays are
automatically converted to ``NdarrayMixin`` when added to a table. In a
future version, structured arrays will be added as regular ``Column``
objects instead. To maintain the current behavior without warnings,
explicitly wrap the array with ``NdarrayMixin(array)``. To prepare for
the future behavior, wrap the array with ``Column(array)``.
