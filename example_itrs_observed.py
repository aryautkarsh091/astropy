#!/usr/bin/env python
"""
Example script demonstrating the direct ITRS to Observed transformations.

This script shows how to use the new direct ITRS<->AltAz and ITRS<->HADec
transformations for observing nearby objects like satellites.
"""

# This is a demonstration script showing the intended usage.
# It won't run without a proper astropy installation, but documents the API.

def example_satellite_tracking():
    """
    Example: Track a satellite using direct ITRS->AltAz transformation.
    """
    from astropy.coordinates import EarthLocation, ITRS, AltAz, HADec
    from astropy.time import Time
    from astropy import units as u
    from astropy.coordinates.representation import CartesianRepresentation

    # Observer location
    observer = EarthLocation(lat=40*u.deg, lon=-74*u.deg, height=10*u.m)
    observation_time = Time('2020-01-01T12:00:00')

    # Satellite position in ITRS (e.g., from TLE propagation)
    # This is a position 400 km above the observer
    observer_itrs = observer.get_itrs(observation_time)
    satellite_offset = CartesianRepresentation([0, 0, 400]*u.km)
    satellite_itrs = ITRS(
        observer_itrs.cartesian + satellite_offset,
        obstime=observation_time
    )

    # Direct transformation to AltAz (no aberration corrections)
    satellite_altaz = satellite_itrs.transform_to(
        AltAz(obstime=observation_time, location=observer)
    )

    print(f"Satellite AltAz:")
    print(f"  Altitude: {satellite_altaz.alt:.2f}")
    print(f"  Azimuth: {satellite_altaz.az:.2f}")
    print(f"  Distance: {satellite_altaz.distance:.2f}")

    # Also transform to HADec
    satellite_hadec = satellite_itrs.transform_to(
        HADec(obstime=observation_time, location=observer)
    )

    print(f"\nSatellite HADec:")
    print(f"  Hour Angle: {satellite_hadec.ha:.4f}")
    print(f"  Declination: {satellite_hadec.dec:.2f}")
    print(f"  Distance: {satellite_hadec.distance:.2f}")

    # Round-trip test
    satellite_itrs_back = satellite_altaz.transform_to(
        ITRS(obstime=observation_time)
    )

    print(f"\nRound-trip accuracy:")
    print(f"  Position error: {(satellite_itrs.cartesian - satellite_itrs_back.cartesian).norm():.6f}")


def example_straight_overhead():
    """
    Example: Observe an object directly overhead.

    This demonstrates the key advantage of the direct ITRS transformation:
    it gives the correct topocentric coordinates without the complications
    of geocentric vs topocentric aberration.
    """
    from astropy.coordinates import EarthLocation, ITRS, AltAz, HADec
    from astropy.time import Time
    from astropy import units as u

    # Object location (10 km above observer)
    object_loc = EarthLocation(lat=52*u.deg, lon=-1*u.deg, height=10*u.km)
    observer_loc = EarthLocation(lat=52*u.deg, lon=-1*u.deg, height=0*u.km)
    time = Time('J2010')

    # Get ITRS position of the object
    object_itrs = object_loc.get_itrs(time)

    # Transform to AltAz
    object_altaz = object_itrs.transform_to(
        AltAz(obstime=time, location=observer_loc)
    )

    print(f"Object directly overhead:")
    print(f"  Altitude: {object_altaz.alt:.6f} (should be 90 deg)")
    print(f"  Distance: {object_altaz.distance:.2f} (should be 10 km)")

    # Transform to HADec
    object_hadec = object_itrs.transform_to(
        HADec(obstime=time, location=observer_loc)
    )

    print(f"  Hour Angle: {object_hadec.ha:.6f} (should be 0)")
    print(f"  Declination: {object_hadec.dec:.6f} (should be 52 deg)")


def example_comparison_with_cirs():
    """
    Example: Compare direct ITRS transformation with CIRS-based transformation.

    For distant objects, both should give similar results.
    For nearby objects, the direct ITRS transformation is more appropriate.
    """
    from astropy.coordinates import EarthLocation, ITRS, CIRS, AltAz
    from astropy.time import Time
    from astropy import units as u

    observer = EarthLocation(lat=30*u.deg, lon=60*u.deg, height=0*u.m)
    time = Time('2020-06-15T20:00:00')

    # Create a CIRS coordinate for a distant object
    distant_cirs = CIRS(
        ra=100*u.deg, dec=45*u.deg, distance=10*u.au,
        obstime=time, location=observer
    )
    distant_itrs = distant_cirs.transform_to(ITRS(obstime=time))

    # Transform to AltAz via direct ITRS path
    altaz_direct = distant_itrs.transform_to(
        AltAz(obstime=time, location=observer)
    )

    # Transform to AltAz via CIRS path
    altaz_via_cirs = distant_itrs.transform_to(
        CIRS(obstime=time, location=observer)
    ).transform_to(
        AltAz(obstime=time, location=observer)
    )

    print(f"Distant object (10 AU):")
    print(f"  Direct ITRS->AltAz: alt={altaz_direct.alt:.4f}, az={altaz_direct.az:.4f}")
    print(f"  Via CIRS:           alt={altaz_via_cirs.alt:.4f}, az={altaz_via_cirs.az:.4f}")
    print(f"  Difference:         alt={abs(altaz_direct.alt - altaz_via_cirs.alt):.4f}, "
          f"az={abs(altaz_direct.az - altaz_via_cirs.az):.4f}")


if __name__ == '__main__':
    print("=" * 70)
    print("ITRS to Observed Transformations - Examples")
    print("=" * 70)
    print("\nThese examples demonstrate the new direct ITRS<->AltAz/HADec")
    print("transformations, which are particularly useful for nearby objects")
    print("like satellites, aircraft, and ground-based features.")
    print("\nNote: This script requires a proper astropy installation to run.")
    print("=" * 70)
