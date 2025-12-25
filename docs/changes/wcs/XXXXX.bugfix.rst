Fixed ``SlicedLowLevelWCS.world_to_pixel`` to correctly handle WCS with coupled
dimensions via non-trivial PCij transformation matrices. Previously, slicing such
a WCS would cause incorrect pixel coordinate results due to using an arbitrary
placeholder value (1.0) for dropped world dimensions instead of the actual world
coordinate at the sliced position.
