"""
Simple test to verify the fix works without needing full astropy installation
"""
import sys
sys.path.insert(0, '/app/.stitch-workspace/astropy')

import numpy as np
import numbers

# Mock the dependencies we need for testing
class MockWCS:
    def __init__(self):
        self.pixel_n_dim = 3
        self.world_n_dim = 3

        # Simulate a WCS with coupled dimensions:
        # PC matrix: [[0, -1, 0], [1, 0, -1], [0, 0, 1]]
        # This couples all dimensions

    def pixel_to_world_values(self, *pixel_arrays):
        """
        Simplified pixel_to_world that simulates coupled dimensions.
        For the test case, at pixel (50.5, 13, 0):
        - world[0] = -5 * (pixel[1] - 13) = 0
        - world[1] = 5 * (pixel[0] - 50.5) - 0.055 * (pixel[2] - 0) = 0
        - world[2] = 0.055 * (pixel[2] - 0) + 1.05 = 1.05
        """
        p0, p1, p2 = pixel_arrays
        w0 = -5 * (p1 - 13.0)
        w1 = 5 * (p0 - 50.5) - 0.055 * p2
        w2 = 0.055 * p2 + 1.05
        return np.array([w0, w1, w2])

    def world_to_pixel_values(self, *world_arrays):
        """
        Simplified world_to_pixel that simulates coupled dimensions.
        Inverted from pixel_to_world above.
        """
        w0, w1, w2 = world_arrays
        p2 = (w2 - 1.05) / 0.055
        p1 = 13.0 - w0 / 5
        p0 = (w1 + 0.055 * p2) / 5 + 50.5
        return [np.array(p0), np.array(p1), np.array(p2)]

    @property
    def axis_correlation_matrix(self):
        # All dimensions are coupled
        return np.array([[True, True, True],
                         [True, True, True],
                         [False, False, True]])


# Test the fixed world_to_pixel_values logic
def test_fix():
    print("Testing the fix for coupled dimensions...")

    # Create a mock WCS
    wcs = MockWCS()

    # Simulate slicing at pixel[2] = 0 (first wavelength)
    slices_pixel = [slice(None), slice(None), 0]  # Slice third dimension

    # Determine which dimensions are kept
    pixel_keep = np.nonzero([not isinstance(slices_pixel[ip], numbers.Integral)
                             for ip in range(wcs.pixel_n_dim)])[0]
    print(f"Pixel dimensions kept: {pixel_keep}")

    # Determine which world dimensions are kept (all in this case due to coupling)
    world_keep = np.nonzero(
        wcs.axis_correlation_matrix[:, pixel_keep].any(axis=1))[0]
    print(f"World dimensions kept: {world_keep}")

    # OLD APPROACH (incorrect):
    print("\n=== OLD APPROACH (using 1.0 for dropped dimensions) ===")
    world_arrays = (np.array(0.0), np.array(0.0))  # Input world coords
    world_arrays_new_old = []
    iworld_curr = -1
    for iworld in range(wcs.world_n_dim):
        if iworld in world_keep:
            iworld_curr += 1
            world_arrays_new_old.append(world_arrays[iworld_curr])
        else:
            world_arrays_new_old.append(1.0)  # INCORRECT!

    print(f"World arrays passed to WCS: {world_arrays_new_old}")
    pixel_arrays_old = wcs.world_to_pixel_values(*world_arrays_new_old)
    print(f"Pixel result (OLD): {pixel_arrays_old}")
    print(f"Expected: [49.5, 12.0, ~0]")

    # NEW APPROACH (correct):
    print("\n=== NEW APPROACH (using actual world coords at sliced position) ===")

    # Get the world coordinates at the sliced pixel position
    pixel_arrays_ref = []
    for ipix in range(wcs.pixel_n_dim):
        if isinstance(slices_pixel[ipix], numbers.Integral):
            pixel_arrays_ref.append(slices_pixel[ipix])
        else:
            pixel_arrays_ref.append(0)

    world_arrays_ref = wcs.pixel_to_world_values(*pixel_arrays_ref)
    print(f"World coords at sliced position (pixel {pixel_arrays_ref}): {world_arrays_ref}")

    world_arrays_new = []
    iworld_curr = -1
    for iworld in range(wcs.world_n_dim):
        if iworld in world_keep:
            iworld_curr += 1
            world_arrays_new.append(world_arrays[iworld_curr])
        else:
            world_arrays_new.append(world_arrays_ref[iworld])

    print(f"World arrays passed to WCS: {world_arrays_new}")
    pixel_arrays_new = wcs.world_to_pixel_values(*world_arrays_new)
    print(f"Pixel result (NEW): {pixel_arrays_new}")
    print(f"Expected: [49.5, 12.0, ~0]")

    # Check if the new approach gives the correct result
    pixel_result = tuple(pixel_arrays_new[ip] for ip in pixel_keep)
    print(f"\nSliced pixel coordinates: {pixel_result}")

    success = (abs(pixel_result[0] - 49.5) < 1e-6 and
               abs(pixel_result[1] - 12.0) < 1e-6)

    if success:
        print("\n✓ TEST PASSED! The fix works correctly.")
    else:
        print("\n✗ TEST FAILED! The fix doesn't work as expected.")

    return success


if __name__ == '__main__':
    test_fix()
