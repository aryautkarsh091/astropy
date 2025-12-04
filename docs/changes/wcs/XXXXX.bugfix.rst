Fixed ``world_to_pixel`` in ``SlicedLowLevelWCS`` to correctly handle cases where
world dimensions are coupled through the PC matrix. Previously, using a placeholder
value for dropped world dimensions caused incorrect pixel coordinates when dimensions
were coupled.
