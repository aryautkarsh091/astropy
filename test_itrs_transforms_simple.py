#!/usr/bin/env python
"""
Simple test script to verify the ITRS transformation logic without running pytest.
"""

import numpy as np

def rotation_matrix(angle, axis='z'):
    """
    Generate a rotation matrix.
    """
    angle_rad = np.radians(angle)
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


def itrs_to_altaz_mat(lon_deg, lat_deg):
    """
    Create transformation matrix from ITRS to AltAz.
    """
    # AltAz frame is left handed
    minus_x = np.eye(3)
    minus_x[0][0] = -1.0

    mat = (minus_x
           @ rotation_matrix(90 - lat_deg, 'y')
           @ rotation_matrix(lon_deg, 'z'))
    return mat


def itrs_to_hadec_mat(lon_deg):
    """
    Create transformation matrix from ITRS to HADec.
    """
    # HADec frame is left handed
    minus_y = np.eye(3)
    minus_y[1][1] = -1.0

    mat = (minus_y
           @ rotation_matrix(lon_deg, 'z'))
    return mat


def test_straight_up_altaz():
    """
    Test that a position straight up from observer has Alt=90 in AltAz.
    """
    # Observer at lon=0, lat=45
    lon = 0.0
    lat = 45.0

    # Observer ITRS position (simplified - on unit sphere)
    lat_rad = np.radians(lat)
    lon_rad = np.radians(lon)
    observer_itrs = np.array([
        np.cos(lat_rad) * np.cos(lon_rad),
        np.cos(lat_rad) * np.sin(lon_rad),
        np.sin(lat_rad)
    ])

    # Object straight up (1 unit above observer)
    object_itrs = observer_itrs * 2.0

    # Topocentric position
    topo_itrs = object_itrs - observer_itrs

    # Transform to AltAz
    mat = itrs_to_altaz_mat(lon, lat)
    topo_altaz = mat @ topo_itrs

    # In AltAz: x=East, y=North, z=Up
    # For something straight up: should be mostly z
    print(f"Topocentric ITRS: {topo_itrs}")
    print(f"Topocentric AltAz: {topo_altaz}")

    # Calculate altitude (angle from horizon)
    # Alt = arctan(z / sqrt(x^2 + y^2))
    horiz_dist = np.sqrt(topo_altaz[0]**2 + topo_altaz[1]**2)
    alt_rad = np.arctan2(topo_altaz[2], horiz_dist)
    alt_deg = np.degrees(alt_rad)

    print(f"Altitude: {alt_deg:.6f} degrees")
    print(f"Expected: 90 degrees")
    print(f"Difference: {abs(alt_deg - 90.0):.10f} degrees")

    assert abs(alt_deg - 90.0) < 0.01, f"Altitude should be ~90 degrees, got {alt_deg}"
    print("✓ Test passed!")


def test_straight_up_hadec():
    """
    Test that a position straight up from observer has HA=0 and Dec=lat in HADec.
    """
    # Observer at lon=0, lat=45
    lon = 0.0
    lat = 45.0

    # Observer ITRS position (simplified - on unit sphere)
    lat_rad = np.radians(lat)
    lon_rad = np.radians(lon)
    observer_itrs = np.array([
        np.cos(lat_rad) * np.cos(lon_rad),
        np.cos(lat_rad) * np.sin(lon_rad),
        np.sin(lat_rad)
    ])

    # Object straight up (1 unit above observer)
    object_itrs = observer_itrs * 2.0

    # Topocentric position
    topo_itrs = object_itrs - observer_itrs

    # Transform to HADec
    mat = itrs_to_hadec_mat(lon)
    topo_hadec = mat @ topo_itrs

    print(f"\nTopocentric ITRS: {topo_itrs}")
    print(f"Topocentric HADec: {topo_hadec}")

    # In HADec: x=West, y=-North, z=celestial pole direction
    # Calculate HA and Dec
    # Dec = arcsin(z / r)
    r = np.linalg.norm(topo_hadec)
    dec_rad = np.arcsin(topo_hadec[2] / r)
    dec_deg = np.degrees(dec_rad)

    # HA = arctan2(x, -y) (West from meridian)
    ha_rad = np.arctan2(topo_hadec[0], -topo_hadec[1])
    ha_deg = np.degrees(ha_rad)

    print(f"HA: {ha_deg:.6f} degrees (expected ~0)")
    print(f"Dec: {dec_deg:.6f} degrees (expected ~{lat})")
    print(f"HA difference: {abs(ha_deg):.10f} degrees")
    print(f"Dec difference: {abs(dec_deg - lat):.10f} degrees")

    assert abs(ha_deg) < 0.01, f"HA should be ~0 degrees, got {ha_deg}"
    assert abs(dec_deg - lat) < 0.01, f"Dec should be ~{lat} degrees, got {dec_deg}"
    print("✓ Test passed!")


def test_roundtrip_altaz():
    """
    Test that ITRS->AltAz->ITRS round-trips correctly.
    """
    lon = 10.0
    lat = 45.0

    # Observer position
    lat_rad = np.radians(lat)
    lon_rad = np.radians(lon)
    observer_itrs = np.array([
        np.cos(lat_rad) * np.cos(lon_rad),
        np.cos(lat_rad) * np.sin(lon_rad),
        np.sin(lat_rad)
    ])

    # Object position (arbitrary)
    object_itrs = observer_itrs + np.array([0.1, 0.2, 0.3])

    # Transform to AltAz
    topo_itrs = object_itrs - observer_itrs
    mat = itrs_to_altaz_mat(lon, lat)
    topo_altaz = mat @ topo_itrs

    # Transform back to ITRS
    mat_inv = mat.T  # Rotation matrices: inverse = transpose
    topo_itrs_back = mat_inv @ topo_altaz
    object_itrs_back = topo_itrs_back + observer_itrs

    print(f"\nOriginal ITRS: {object_itrs}")
    print(f"Round-trip ITRS: {object_itrs_back}")
    print(f"Difference: {np.linalg.norm(object_itrs - object_itrs_back):.15f}")

    assert np.allclose(object_itrs, object_itrs_back, atol=1e-10), "Round-trip failed"
    print("✓ Test passed!")


if __name__ == '__main__':
    print("=" * 60)
    print("Testing ITRS transformation logic")
    print("=" * 60)

    print("\n1. Testing straight-up position in AltAz:")
    print("-" * 60)
    test_straight_up_altaz()

    print("\n2. Testing straight-up position in HADec:")
    print("-" * 60)
    test_straight_up_hadec()

    print("\n3. Testing round-trip through AltAz:")
    print("-" * 60)
    test_roundtrip_altaz()

    print("\n" + "=" * 60)
    print("All tests passed! ✓")
    print("=" * 60)
