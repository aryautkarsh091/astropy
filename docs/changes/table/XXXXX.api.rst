Automatic conversion of structured numpy arrays to ``NdarrayMixin`` when adding
to a table is deprecated. In astropy 5.2, structured arrays will be added as
``Column`` instead. To avoid the deprecation warning, explicitly wrap structured
arrays in ``Column`` when adding them to a table.
