Fixed incorrect ``world_to_pixel`` results in ``SlicedLowLevelWCS`` when WCS
has coupled dimensions via the PC matrix. Previously, dropped world dimensions
were assigned placeholder values, causing incorrect transformations when dimensions
were coupled. Now, the actual world coordinate values at the sliced position are
used for dropped dimensions.
