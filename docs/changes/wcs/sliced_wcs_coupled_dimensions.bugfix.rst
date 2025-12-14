Fixed ``SlicedLowLevelWCS.world_to_pixel_values`` to correctly handle dropped
world dimensions when WCS dimensions are coupled via PC/CD matrix. The method
now uses actual world coordinate values at the sliced position rather than a
placeholder constant, preventing incorrect pixel coordinate calculations.
