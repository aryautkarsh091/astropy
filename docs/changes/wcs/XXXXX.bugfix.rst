Fixed inconsistent behavior of ``world_to_pixel`` in ``SlicedLowLevelWCS`` when
WCS has coupled dimensions via a non-trivial PC or CD matrix. Previously, dropped
world dimensions were filled with placeholder values, causing incorrect results
when dimensions were coupled. Now the actual world coordinate values at the sliced
position are used.
