Fixed ``SlicedLowLevelWCS.world_to_pixel_values`` to correctly handle WCS with
coupled dimensions through PC matrix. Previously, dropped world dimensions were
filled with a constant value of 1.0, causing incorrect results when dimensions
were coupled. Now uses the actual world coordinate value corresponding to the
sliced pixel position.
