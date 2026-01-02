Fixed ``SlicedLowLevelWCS.world_to_pixel`` to correctly handle WCS transformations
with non-trivial PC matrices that couple dimensions. Previously, using an arbitrary
placeholder value for dropped dimensions caused incorrect results when dimensions
were coupled.
