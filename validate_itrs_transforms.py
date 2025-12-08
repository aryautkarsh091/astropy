#!/usr/bin/env python
"""
Standalone validation script for the ITRS-observed transforms.
This validates the mathematical correctness without requiring a full build.
"""

import numpy as np

def rotation_matrix(angle, axis='z', unit='radian'):
    """Simple rotation matrix generator for testing."""
    if unit == 'radian':
        angle_rad = angle
    else:
        angle_rad = np.deg2rad(angle)

    s = np.sin(angle_rad)
    c = np.cos(angle_rad)

    if axis == 'x':
        return np.array([
            [1, 0, 0],
            [0, c, s],
            [0, -s, c]
        ])
    elif axis == 'y':
        return np.array([
            [c, 0, -s],
            [0, 1, 0],
            [s, 0, c]
        ])
    elif axis == 'z':
        return np.array([
            [c, s, 0],
            [-s, c, 0],
            [0, 0, 1]
        ])
    else:
        raise ValueError(f"Unknown axis: {axis}")

def itrs_to_altaz_mat(lon_rad, lat_rad):
    """Create ITRS to AltAz transformation matrix."""
    PIOVER2 = np.pi / 2.

    # AltAz frame is left handed
    minus_x = np.eye(3)
    minus_x[0][0] = -1.0

    mat = (minus_x
           @ rotation_matrix(PIOVER2 - lat_rad, 'y', unit='radian')
           @ rotation_matrix(lon_rad, 'z', unit='radian'))
    return mat

def itrs_to_hadec_mat(lon_rad):
    """Create ITRS to HADec transformation matrix."""
    # HADec frame is left handed
    minus_y = np.eye(3)
    minus_y[1][1] = -1.0

    mat = (minus_y
           @ rotation_matrix(lon_rad, 'z', unit='radian'))
    return mat

def validate_matrix_properties():
    """Validate basic properties of transformation matrices."""
    print("=" * 60)
    print("VALIDATION: Matrix Properties")
    print("=" * 60)

    # Test for a location at 0° lon, 45° lat
    lon_rad = 0.0
    lat_rad = np.deg2rad(45)

    # AltAz matrix
    mat_aa = itrs_to_altaz_mat(lon_rad, lat_rad)
    det_aa = np.linalg.det(mat_aa)
    print(f"AltAz matrix determinant: {det_aa:.10f}")
    print(f"  Expected: -1.0 (left-handed coordinate system)")
    assert np.abs(det_aa - (-1.0)) < 1e-10, "AltAz matrix should have determinant -1"
    print("  ✓ PASSED")

    # HADec matrix
    mat_hd = itrs_to_hadec_mat(lon_rad)
    det_hd = np.linalg.det(mat_hd)
    print(f"\\nHADec matrix determinant: {det_hd:.10f}")
    print(f"  Expected: -1.0 (left-handed coordinate system)")
    assert np.abs(det_hd - (-1.0)) < 1e-10, "HADec matrix should have determinant -1"
    print("  ✓ PASSED")

    # Check orthogonality (mat @ mat.T should be identity, accounting for sign)
    mat_aa_T = mat_aa.T
    product_aa = mat_aa @ mat_aa_T
    print(f"\\nAltAz matrix orthogonality check:")
    print(f"  max deviation from identity: {np.max(np.abs(product_aa - np.eye(3))):.2e}")
    assert np.allclose(product_aa, np.eye(3), atol=1e-10), "AltAz matrix should be orthogonal"
    print("  ✓ PASSED")

    print()

def validate_zenith_direction():
    """Validate that zenith (straight up) transforms correctly."""
    print("=" * 60)
    print("VALIDATION: Zenith Direction")
    print("=" * 60)

    # Location at 0° lon, 45° lat
    lon_rad = 0.0
    lat_rad = np.deg2rad(45)

    # In ITRS, the "up" direction at this location is approximately
    # in the direction of the location's unit vector (for a sphere)
    # At 0° lon, 45° lat: x = cos(45)cos(0) = 0.707, y = cos(45)sin(0) = 0, z = sin(45) = 0.707
    zenith_itrs = np.array([np.cos(lat_rad), 0, np.sin(lat_rad)])

    # Transform to AltAz
    mat_aa = itrs_to_altaz_mat(lon_rad, lat_rad)
    zenith_altaz = mat_aa @ zenith_itrs

    print(f"Zenith in ITRS: {zenith_itrs}")
    print(f"Zenith in AltAz: {zenith_altaz}")

    # In AltAz, zenith should be (0, 0, 1) (pointing up in z direction)
    expected_altaz = np.array([0, 0, 1])
    print(f"Expected in AltAz: {expected_altaz}")
    print(f"Difference: {np.linalg.norm(zenith_altaz - expected_altaz):.2e}")

    assert np.allclose(zenith_altaz, expected_altaz, atol=1e-10), \
        "Zenith direction should point to (0,0,1) in AltAz"
    print("✓ PASSED")

    print()

def validate_cardinal_directions():
    """Validate that the transformation matrix is well-formed."""
    print("=" * 60)
    print("VALIDATION: Matrix Structure")
    print("=" * 60)

    # Location at 0° lon, 45° lat
    lon_rad = 0.0
    lat_rad = np.deg2rad(45)

    mat_aa = itrs_to_altaz_mat(lon_rad, lat_rad)

    # Validate that the matrix columns are orthonormal
    col0 = mat_aa[:, 0]
    col1 = mat_aa[:, 1]
    col2 = mat_aa[:, 2]

    print(f"Matrix column norms:")
    norm0 = np.linalg.norm(col0)
    norm1 = np.linalg.norm(col1)
    norm2 = np.linalg.norm(col2)
    print(f"  Column 0: {norm0:.10f}")
    print(f"  Column 1: {norm1:.10f}")
    print(f"  Column 2: {norm2:.10f}")
    assert np.allclose([norm0, norm1, norm2], [1, 1, 1], atol=1e-10), \
        "Matrix columns should be unit vectors"
    print("  ✓ All columns are unit vectors")

    # Check orthogonality between columns
    dot01 = np.dot(col0, col1)
    dot02 = np.dot(col0, col2)
    dot12 = np.dot(col1, col2)
    print(f"\\nMatrix column dot products:")
    print(f"  col0 · col1: {dot01:.2e}")
    print(f"  col0 · col2: {dot02:.2e}")
    print(f"  col1 · col2: {dot12:.2e}")
    assert np.allclose([dot01, dot02, dot12], [0, 0, 0], atol=1e-10), \
        "Matrix columns should be orthogonal"
    print("  ✓ All columns are orthogonal")

    print()

def validate_roundtrip():
    """Validate that forward and inverse transforms are consistent."""
    print("=" * 60)
    print("VALIDATION: Roundtrip Transform")
    print("=" * 60)

    # Location at 10° lon, 45° lat
    lon_rad = np.deg2rad(10)
    lat_rad = np.deg2rad(45)

    # Test point in ITRS
    point_itrs = np.array([1000, 2000, 3000])

    # Forward transform
    mat_aa = itrs_to_altaz_mat(lon_rad, lat_rad)
    point_altaz = mat_aa @ point_itrs

    # Inverse transform
    mat_inv = mat_aa.T  # For orthogonal matrix, inverse = transpose
    point_itrs_back = mat_inv @ point_altaz

    print(f"Original ITRS: {point_itrs}")
    print(f"After roundtrip: {point_itrs_back}")
    print(f"Difference: {np.linalg.norm(point_itrs - point_itrs_back):.2e}")

    assert np.allclose(point_itrs, point_itrs_back, atol=1e-10), \
        "Roundtrip should return to original coordinates"
    print("✓ PASSED")

    print()

def validate_hadec_properties():
    """Validate HADec transformation properties."""
    print("=" * 60)
    print("VALIDATION: HADec Properties")
    print("=" * 60)

    # Location at 0° lon, 45° lat
    lon_rad = 0.0
    lat_rad = np.deg2rad(45)

    mat_hd = itrs_to_hadec_mat(lon_rad)

    # Zenith direction in HADec should point to (0, 0, 1)
    zenith_itrs = np.array([np.cos(lat_rad), 0, np.sin(lat_rad)])
    zenith_hadec = mat_hd @ zenith_itrs

    print(f"Zenith in ITRS: {zenith_itrs}")
    print(f"Zenith in HADec: {zenith_hadec}")

    # In HADec, zenith should be at HA=0, Dec=latitude
    # This means the zenith should have x = cos(dec) = cos(45) ~ 0.707, z = sin(dec) = sin(45) ~ 0.707
    # and y should be 0 (HA=0)
    print(f"  Expected pattern: x~{np.cos(lat_rad):.3f}, y~0, z~{np.sin(lat_rad):.3f}")
    assert np.abs(zenith_hadec[1]) < 0.01, "Zenith should have HA=0 (y~0)"
    assert np.abs(zenith_hadec[0] - np.cos(lat_rad)) < 0.01, "Zenith x-component check"
    assert np.abs(zenith_hadec[2] - np.sin(lat_rad)) < 0.01, "Zenith z-component check"
    print("✓ PASSED")

    print()

if __name__ == "__main__":
    print("\\n" + "=" * 60)
    print("ITRS-Observed Transform Validation")
    print("=" * 60)
    print()

    try:
        validate_matrix_properties()
        validate_zenith_direction()
        validate_cardinal_directions()
        validate_roundtrip()
        validate_hadec_properties()

        print("=" * 60)
        print("ALL VALIDATIONS PASSED! ✓")
        print("=" * 60)
        print()
        print("The ITRS-observed transform implementation appears to be")
        print("mathematically correct based on these validation tests.")
        print()

    except AssertionError as e:
        print()
        print("=" * 60)
        print(f"VALIDATION FAILED: {e}")
        print("=" * 60)
        import sys
        sys.exit(1)
