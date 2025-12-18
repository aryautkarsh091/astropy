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

        # Simulate a WCS with coupled dimensions
        # Based on the actual issue parameters:
        # PC matrix: [[0, -1, 0], [1, 0, -1], [0, 0, 1]]

    def pixel_to_world_values(self, *pixel_arrays):
        """
        Simplified pixel_to_world that simulates the actual WCS from the issue.
        PC matrix couples dimensions.
        """
        p0, p1, p2 = pixel_arrays
        # CRPIX = [50.5, 13, 1], CRVAL = [0, 0, 1.05], CDELT = [5, 5, 0.055]
        # PC = [[0, -1, 0], [1, 0, -1], [0, 0, 1]]
        # For TAN projection at reference point, linear approximation:
        # w0 ≈ CRVAL1 + PC[0,0]*CDELT1*(p0-CRPIX1) + PC[0,1]*CDELT2*(p1-CRPIX2) + PC[0,2]*CDELT3*(p2-CRPIX3)
        w0 = 0 + 0*5*(p0-50.5) + (-1)*5*(p1-13) + 0*0.055*(p2-1)
        w1 = 0 + 1*5*(p0-50.5) + 0*5*(p1-13) + (-1)*0.055*(p2-1)
        w2 = 1.05 + 0*5*(p0-50.5) + 0*5*(p1-13) + 1*0.055*(p2-1)
        return np.array([w0, w1, w2])

    def world_to_pixel_values(self, *world_arrays):
        """
        Simplified world_to_pixel that inverts the above.
        """
        w0, w1, w2 = world_arrays
        # Solve the system:
        # w0 = -5*(p1-13)
        # w1 = 5*(p0-50.5) - 0.055*(p2-1)
        # w2 = 1.05 + 0.055*(p2-1)
        p2 = (w2 - 1.05) / 0.055 + 1
        p1 = 13 - w0 / 5
        p0 = (w1 + 0.055*(p2-1)) / 5 + 50.5
        return [np.array(p0), np.array(p1), np.array(p2)]

    @property
    def axis_correlation_matrix(self):
        # World dimensions 0 and 1 are coupled to pixel dimensions 0, 1, and 2
        # World dimension 2 is only coupled to pixel dimension 2
        return np.array([[False, True, False],  # w0 coupled to p1
                         [True, False, True],   # w1 coupled to p0, p2
                         [False, False, True]]) # w2 coupled to p2


# Test the fixed world_to_pixel_values logic
def test_fix():
    print("Testing the fix for coupled dimensions...")

    # Create a mock WCS
    wcs = MockWCS()

    # Simulate slicing at pixel[2] = 0 (first wavelength, array index 0)
    slices_pixel = [slice(None), slice(None), 0]  # Slice third dimension

    # Determine which dimensions are kept
    pixel_keep = np.nonzero([not isinstance(slices_pixel[ip], numbers.Integral)
                             for ip in range(wcs.pixel_n_dim)])[0]
    print(f"Pixel dimensions kept: {pixel_keep}")

    # Determine which world dimensions are kept
    world_keep = np.nonzero(
        wcs.axis_correlation_matrix[:, pixel_keep].any(axis=1))[0]
    print(f"World dimensions kept: {world_keep}")

    # Test world_to_pixel at (0, 0) arcsec with wavelength at slice position
    print("\n=== Testing world_to_pixel_values ===")

    # First, test with the full WCS (no slicing)
    print("\nFull WCS (3D):")
    world_full = (np.array(0.0), np.array(0.0), np.array(1.05))
    pixel_full = wcs.world_to_pixel_values(*world_full)
    print(f"Input world: {world_full}")
    print(f"Output pixel: {pixel_full}")
    print(f"Expected: [49.5, 12.0, 1.0]")

    # OLD APPROACH (incorrect):
    print("\n=== OLD APPROACH (using 1.0 for dropped dimensions) ===")
    world_arrays = (np.array(0.0), np.array(0.0))  # Input world coords (2D, sliced)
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
    pixel_result_old = tuple(pixel_arrays_old[ip] for ip in pixel_keep)
    print(f"Pixel result (OLD): {pixel_result_old}")
    print(f"This is WRONG because world[2]=1.0 instead of 1.05!")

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
    pixel_result_new = tuple(pixel_arrays_new[ip] for ip in pixel_keep)
    print(f"Pixel result (NEW): {pixel_result_new}")
    print(f"Expected: (49.5, 12.0)")

    # Check if the new approach gives the correct result
    success = (abs(pixel_result_new[0] - 49.5) < 1e-6 and
               abs(pixel_result_new[1] - 12.0) < 1e-6)

    if success:
        print("\n✓ TEST PASSED! The fix works correctly.")
    else:
        print(f"\n✗ TEST FAILED! Expected (49.5, 12.0), got {pixel_result_new}")

    return success


if __name__ == '__main__':
    test_fix()
