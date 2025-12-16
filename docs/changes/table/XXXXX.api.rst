Adding a structured numpy array to a Table now emits a FutureWarning indicating
that the array will be stored as a Column instead of being automatically
converted to NdarrayMixin in version 5.2. To suppress this warning, explicitly
wrap the array in Column().
