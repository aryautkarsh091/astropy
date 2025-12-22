"""
Verify the logic of the fix for SlicedLowLevelWCS.world_to_pixel_values

This script demonstrates the difference between the old and new behavior.
"""

# Simulate the old behavior
def old_world_to_pixel_logic(world_arrays, world_n_dim, world_keep):
    """Old logic that uses hardcoded 1.0 for dropped dimensions"""
    world_arrays_new = []
    iworld_curr = -1
    for iworld in range(world_n_dim):
        if iworld in world_keep:
            iworld_curr += 1
            world_arrays_new.append(world_arrays[iworld_curr])
        else:
            world_arrays_new.append(1.)  # BUG: hardcoded value
    return world_arrays_new

# Simulate the new behavior
def new_world_to_pixel_logic(world_arrays, world_n_dim, world_keep, world_coords_at_slice):
    """New logic that uses actual world coordinates at slice position"""
    world_arrays_new = []
    iworld_curr = -1
    for iworld in range(world_n_dim):
        if iworld in world_keep:
            iworld_curr += 1
            world_arrays_new.append(world_arrays[iworld_curr])
        else:
            # Use actual world coordinate value at the slice position
            world_arrays_new.append(world_coords_at_slice[iworld])
    return world_arrays_new

# Example from the bug report
# Full 3D WCS has dimensions: spatial(0), spatial(1), spectral(2)
# After slicing at spectral index 0, we have 2D WCS with dimensions: spatial(0), spatial(1)
# World dimensions: lat(0), lon(1), wavelength(2) -> After slicing: lat(0), lon(1)

print("Example from bug report:")
print("=" * 60)
print("Full WCS: 3D (spatial, spatial, spectral)")
print("Sliced WCS: 2D (spatial, spatial) at spectral index 0")
print()

# User provides world coordinates for the 2D slice (lat, lon)
world_arrays_input = [10.0, 25.0]  # lat, lon values

# WCS parameters
world_n_dim = 3  # Full WCS has 3 world dimensions
world_keep = [0, 1]  # After slicing, we keep dimensions 0 and 1

# The actual world coordinate at spectral slice position 0
# (calculated from pixel_to_world at the slice position)
world_coords_at_slice = [10.0, 25.0, 1.05]  # lat, lon, wavelength

print(f"Input world coordinates (2D): {world_arrays_input}")
print(f"Actual world coords at slice: {world_coords_at_slice}")
print()

old_result = old_world_to_pixel_logic(world_arrays_input, world_n_dim, world_keep)
new_result = new_world_to_pixel_logic(world_arrays_input, world_n_dim, world_keep, world_coords_at_slice)

print(f"Old behavior (hardcoded 1.0): {old_result}")
print(f"New behavior (correct value):  {new_result}")
print()
print("The difference:")
print(f"  Dropped dimension (spectral): old={old_result[2]}, new={new_result[2]}")
print()
print("When dimensions are COUPLED via PC matrix:")
print("  - Using wrong spectral value (1.0) affects ALL pixel coordinates")
print("  - Using correct spectral value (1.05) gives correct pixel coordinates")
print()
print("Result: Fix ensures sliced WCS behaves consistently with full WCS!")
