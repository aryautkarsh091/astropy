Structured numpy arrays are now automatically converted to ``NdarrayMixin`` with
a ``FutureWarning``. In the future (astropy 5.2 or later), they will be added
as ``Column`` objects instead. To avoid this warning, explicitly wrap structured
arrays in a ``Column`` object (``Table([Column(array)])``) or use
``NdarrayMixin`` explicitly (``Table([array.view(NdarrayMixin)])``).
