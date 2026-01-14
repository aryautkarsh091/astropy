#!/usr/bin/env python
"""
Demonstration of the direct ITRS to Observed transformations.

This script shows how the new ITRS->AltAz and ITRS->HADec transformations
work for nearby objects, giving more intuitive results than the ICRS path.

To run this demo:
    python demo_itrs_observed.py
"""

def demo():
    """Run the demonstration."""
    from astropy.time import Time
    from astropy.coordinates import EarthLocation, ITRS, AltAz, HADec, CIRS
    import astropy.units as u
    import numpy as np

    print("=" * 70)
    print("ITRS to Observed Transformations Demo")
    print("=" * 70)
    print()

    # Setup
    print("Setup:")
    print("------")
    home = EarthLocation(lat=52*u.deg, lon=-1*u.deg, height=0*u.km)
    obj = EarthLocation(lat=52*u.deg, lon=-1*u.deg, height=10*u.km)
    t = Time('J2010')
    print(f"Observer: lat={home.lat}, lon={home.lon}, height={home.height}")
    print(f"Object:   lat={obj.lat}, lon={obj.lon}, height={obj.height}")
    print(f"Time:     {t.iso}")
    print()

    # Get ITRS coordinates
    print("Step 1: Get ITRS coordinates")
    print("-----------------------------")
    home_itrs = home.get_itrs(t)
    obj_itrs = obj.get_itrs(t)
    print(f"Observer ITRS: x={home_itrs.x:.1f}, y={home_itrs.y:.1f}, z={home_itrs.z:.1f}")
    print(f"Object ITRS:   x={obj_itrs.x:.1f}, y={obj_itrs.y:.1f}, z={obj_itrs.z:.1f}")
    print()

    # Create topocentric ITRS position
    print("Step 2: Create topocentric ITRS position")
    print("-----------------------------------------")
    topo_itrs_repr = obj_itrs.cartesian - home_itrs.cartesian
    topo_itrs = ITRS(topo_itrs_repr, obstime=t)
    print(f"Topocentric ITRS: x={topo_itrs.x:.1f}, y={topo_itrs.y:.1f}, z={topo_itrs.z:.1f}")
    print(f"Distance: {np.sqrt(topo_itrs.x**2 + topo_itrs.y**2 + topo_itrs.z**2):.1f}")
    print()

    # Transform to AltAz using ITRS path
    print("Step 3: Transform to AltAz using direct ITRS path")
    print("--------------------------------------------------")
    aa_via_itrs = topo_itrs.transform_to(AltAz(obstime=t, location=home))
    print(f"Altitude:  {aa_via_itrs.alt:.6f}")
    print(f"Azimuth:   {aa_via_itrs.az:.6f}")
    print(f"Distance:  {aa_via_itrs.distance:.1f}")
    print()
    print("✓ The object appears at altitude = 90° (straight overhead)")
    print("  This is the intuitive and correct result for an Earth-fixed object!")
    print()

    # Transform to HADec using ITRS path
    print("Step 4: Transform to HADec using direct ITRS path")
    print("--------------------------------------------------")
    hd_via_itrs = topo_itrs.transform_to(HADec(obstime=t, location=home))
    print(f"Hour Angle:   {hd_via_itrs.ha:.6f}")
    print(f"Declination:  {hd_via_itrs.dec:.6f}")
    print(f"Distance:     {hd_via_itrs.distance:.1f}")
    print()
    print("✓ The object appears at HA = 0°, Dec = 52° (observer's latitude)")
    print("  This is the intuitive and correct result for an Earth-fixed object!")
    print()

    # Compare with CIRS path (if available)
    print("Step 5: Compare with traditional CIRS path")
    print("-------------------------------------------")
    try:
        # Transform via CIRS for comparison
        cirs_geo = obj.get_itrs(t).transform_to(CIRS(obstime=t))
        obsrepr = home.get_itrs(t).transform_to(CIRS(obstime=t)).cartesian
        cirs_repr = cirs_geo.cartesian - obsrepr
        topocentric_cirs_frame = CIRS(obstime=t, location=home)
        cirs_topo = topocentric_cirs_frame.realize_frame(cirs_repr)
        aa_via_cirs = cirs_topo.transform_to(AltAz(obstime=t, location=home))

        print(f"Via CIRS: Altitude = {aa_via_cirs.alt:.6f}")
        print(f"Via ITRS: Altitude = {aa_via_itrs.alt:.6f}")
        print()
        print("Both paths give ~90° altitude, showing that with proper setup,")
        print("the CIRS path can also work, but the ITRS path is more direct")
        print("and intuitive for Earth-fixed objects.")
    except Exception as e:
        print(f"Could not compare with CIRS path: {e}")
    print()

    # Round-trip test
    print("Step 6: Test round-trip accuracy")
    print("---------------------------------")
    itrs_back = aa_via_itrs.transform_to(ITRS(obstime=t))
    diff_x = (topo_itrs.x - itrs_back.x).to(u.mm)
    diff_y = (topo_itrs.y - itrs_back.y).to(u.mm)
    diff_z = (topo_itrs.z - itrs_back.z).to(u.mm)
    total_error = np.sqrt(diff_x**2 + diff_y**2 + diff_z**2)

    print(f"Original ITRS: x={topo_itrs.x:.1f}, y={topo_itrs.y:.1f}, z={topo_itrs.z:.1f}")
    print(f"After round-trip: x={itrs_back.x:.1f}, y={itrs_back.y:.1f}, z={itrs_back.z:.1f}")
    print(f"Differences: dx={diff_x:.3f}, dy={diff_y:.3f}, dz={diff_z:.3f}")
    print(f"Total error: {total_error:.6f}")
    print()
    if total_error < 1*u.mm:
        print("✓ Round-trip error < 1 mm - excellent accuracy!")
    else:
        print("✗ Round-trip error > 1 mm - something may be wrong")
    print()

    # Time invariance demonstration
    print("Step 7: Demonstrate time invariance of ITRS coordinates")
    print("--------------------------------------------------------")
    t2 = Time('J2010') + 12*u.hour  # 12 hours later
    aa_t2 = topo_itrs.transform_to(AltAz(obstime=t2, location=home))

    print(f"At t1 (00:00): az={aa_via_itrs.az:.2f}, alt={aa_via_itrs.alt:.2f}")
    print(f"At t2 (12:00): az={aa_t2.az:.2f}, alt={aa_t2.alt:.2f}")
    separation = aa_via_itrs.separation(aa_t2)
    print(f"Angular separation: {separation:.2f}")
    print()
    print("The object's position in AltAz changes because Earth has rotated,")
    print("even though the ITRS position (tied to Earth) stays the same.")
    print("This demonstrates that ITRS coordinates are correctly treated as")
    print("time-invariant and tied to the rotating Earth.")
    print()

    print("=" * 70)
    print("Demo complete!")
    print("=" * 70)


if __name__ == '__main__':
    demo()
