# Licensed under a 3-clause BSD style license - see LICENSE.rst
"""
Tests for direct ITRS<->Observed (AltAz/HADec) transformations.

These tests verify that the direct ITRS<->Observed transforms work correctly
for nearby objects like satellites, where the traditional ICRS<->Observed
transformations are not appropriate.
"""
import numpy as np
import pytest

from astropy import units as u
from astropy.tests.helper import assert_quantity_allclose as assert_allclose
from astropy.time import Time
from astropy.coordinates import (
    EarthLocation, ITRS, AltAz, HADec, SkyCoord,
    CartesianRepresentation, frame_transform_graph)
from astropy.coordinates.angle_utilities import golden_spiral_grid


def test_itrs_altaz_basic():
    """
    Test basic ITRS<->AltAz transformation for a point directly overhead.
    """
    # Define observer location
    observer = EarthLocation(lon=0*u.deg, lat=45*u.deg, height=0*u.m)
    obstime = Time('J2010')

    # Create an ITRS position directly above the observer at 1000 km altitude
    lon, lat, height = observer.to_geodetic('WGS84')

    # Get the ITRS position of the observer
    obs_itrs = observer.get_itrs(obstime)

    # Create a point 1000 km directly above in the radial direction
    radial_vec = obs_itrs.cartesian.xyz / np.linalg.norm(obs_itrs.cartesian.xyz.value)
    overhead_itrs = CartesianRepresentation(
        obs_itrs.cartesian.xyz + radial_vec * 1000 * u.km
    )
    itrs_coo = ITRS(overhead_itrs, obstime=obstime)

    # Transform to AltAz
    aa = itrs_coo.transform_to(AltAz(obstime=obstime, location=observer))

    # Should be very close to 90 degrees altitude (directly overhead)
    assert_allclose(aa.alt, 90*u.deg, atol=1*u.deg)

    # Distance should be approximately 1000 km
    assert_allclose(aa.distance, 1000*u.km, rtol=0.1)


def test_itrs_altaz_roundtrip():
    """
    Test that ITRS->AltAz->ITRS roundtrip preserves coordinates.
    """
    observer = EarthLocation(lon=10*u.deg, lat=45*u.deg, height=0*u.m)
    obstime = Time('J2010')

    # Create several test points in ITRS
    # Use nearby points that might represent satellites or aircraft
    obs_itrs = observer.get_itrs(obstime)

    # Create test points at various offsets from the observer
    offsets = [
        [100, 0, 0],      # 100 km East
        [0, 100, 0],      # 100 km North
        [0, 0, 100],      # 100 km Up
        [100, 100, 100],  # Diagonal
    ]

    for offset in offsets:
        offset_repr = CartesianRepresentation(offset, unit=u.km)
        itrs_pos = CartesianRepresentation(
            obs_itrs.cartesian.xyz + offset_repr.xyz
        )
        itrs_coo = ITRS(itrs_pos, obstime=obstime)

        # Transform to AltAz and back
        aa = itrs_coo.transform_to(AltAz(obstime=obstime, location=observer))
        itrs_roundtrip = aa.transform_to(ITRS(obstime=obstime))

        # Check roundtrip accuracy
        assert_allclose(itrs_roundtrip.cartesian.xyz, itrs_coo.cartesian.xyz,
                       atol=1*u.mm)


def test_itrs_hadec_basic():
    """
    Test basic ITRS<->HADec transformation.
    """
    observer = EarthLocation(lon=0*u.deg, lat=45*u.deg, height=0*u.m)
    obstime = Time('J2010')

    # Get the ITRS position of the observer
    obs_itrs = observer.get_itrs(obstime)

    # Create a point 1000 km directly above in the radial direction
    radial_vec = obs_itrs.cartesian.xyz / np.linalg.norm(obs_itrs.cartesian.xyz.value)
    overhead_itrs = CartesianRepresentation(
        obs_itrs.cartesian.xyz + radial_vec * 1000 * u.km
    )
    itrs_coo = ITRS(overhead_itrs, obstime=obstime)

    # Transform to HADec
    hd = itrs_coo.transform_to(HADec(obstime=obstime, location=observer))

    # Should be very close to 90 degrees declination (directly overhead)
    assert_allclose(hd.dec, 90*u.deg, atol=1*u.deg)

    # Distance should be approximately 1000 km
    assert_allclose(hd.distance, 1000*u.km, rtol=0.1)


def test_itrs_hadec_roundtrip():
    """
    Test that ITRS->HADec->ITRS roundtrip preserves coordinates.
    """
    observer = EarthLocation(lon=10*u.deg, lat=45*u.deg, height=0*u.m)
    obstime = Time('J2010')

    # Create several test points in ITRS
    obs_itrs = observer.get_itrs(obstime)

    # Create test points at various offsets from the observer
    offsets = [
        [100, 0, 0],      # 100 km East
        [0, 100, 0],      # 100 km North
        [0, 0, 100],      # 100 km Up
        [100, 100, 100],  # Diagonal
    ]

    for offset in offsets:
        offset_repr = CartesianRepresentation(offset, unit=u.km)
        itrs_pos = CartesianRepresentation(
            obs_itrs.cartesian.xyz + offset_repr.xyz
        )
        itrs_coo = ITRS(itrs_pos, obstime=obstime)

        # Transform to HADec and back
        hd = itrs_coo.transform_to(HADec(obstime=obstime, location=observer))
        itrs_roundtrip = hd.transform_to(ITRS(obstime=obstime))

        # Check roundtrip accuracy
        assert_allclose(itrs_roundtrip.cartesian.xyz, itrs_coo.cartesian.xyz,
                       atol=1*u.mm)


def test_itrs_altaz_multiple_points():
    """
    Test ITRS<->AltAz with multiple points using golden spiral grid.
    """
    observer = EarthLocation(lon=10*u.deg, lat=45*u.deg, height=0*u.m)
    obstime = Time('J2010')

    # Create a grid of points in topocentric spherical coordinates
    usph = golden_spiral_grid(50)
    dist = np.full(len(usph), 500) * u.km  # 500 km distance

    # Create AltAz coordinates
    aa = AltAz(az=usph.lon, alt=usph.lat, distance=dist,
               obstime=obstime, location=observer)

    # Transform to ITRS and back
    itrs = aa.transform_to(ITRS(obstime=obstime))
    aa_roundtrip = itrs.transform_to(AltAz(obstime=obstime, location=observer))

    # Check roundtrip accuracy
    assert_allclose(aa_roundtrip.az, aa.az, atol=1*u.arcsec)
    assert_allclose(aa_roundtrip.alt, aa.alt, atol=1*u.arcsec)
    assert_allclose(aa_roundtrip.distance, aa.distance, atol=1*u.mm)


def test_itrs_hadec_multiple_points():
    """
    Test ITRS<->HADec with multiple points using golden spiral grid.
    """
    observer = EarthLocation(lon=10*u.deg, lat=45*u.deg, height=0*u.m)
    obstime = Time('J2010')

    # Create a grid of points in topocentric spherical coordinates
    usph = golden_spiral_grid(50)
    dist = np.full(len(usph), 500) * u.km  # 500 km distance

    # Create HADec coordinates
    hd = HADec(ha=usph.lon, dec=usph.lat, distance=dist,
               obstime=obstime, location=observer)

    # Transform to ITRS and back
    itrs = hd.transform_to(ITRS(obstime=obstime))
    hd_roundtrip = itrs.transform_to(HADec(obstime=obstime, location=observer))

    # Check roundtrip accuracy
    assert_allclose(hd_roundtrip.ha, hd.ha, atol=1*u.arcsec)
    assert_allclose(hd_roundtrip.dec, hd.dec, atol=1*u.arcsec)
    assert_allclose(hd_roundtrip.distance, hd.distance, atol=1*u.mm)


def test_itrs_time_invariance():
    """
    Test that ITRS positions are treated as time-invariant in these transforms.

    This is a key feature: the transform should not apply any time-dependent
    corrections like aberration, which would be inappropriate for nearby objects.
    """
    observer = EarthLocation(lon=0*u.deg, lat=45*u.deg, height=0*u.m)
    time1 = Time('J2010')
    time2 = Time('J2015')

    # Create an ITRS position
    obs_itrs = observer.get_itrs(time1)
    radial_vec = obs_itrs.cartesian.xyz / np.linalg.norm(obs_itrs.cartesian.xyz.value)
    overhead_itrs = CartesianRepresentation(
        obs_itrs.cartesian.xyz + radial_vec * 1000 * u.km
    )
    itrs_coo = ITRS(overhead_itrs, obstime=time1)

    # Transform to AltAz at two different times
    # The obstime in the output frame should be adopted
    aa1 = itrs_coo.transform_to(AltAz(obstime=time1, location=observer))
    aa2 = itrs_coo.transform_to(AltAz(obstime=time2, location=observer))

    # The AltAz coordinates should be the same because ITRS is treated as
    # fixed to the Earth (time-invariant in this transform)
    assert_allclose(aa1.alt, aa2.alt, atol=1*u.arcsec)
    assert_allclose(aa1.az, aa2.az, atol=1*u.arcsec)


def test_direct_transform_exists():
    """
    Verify that the direct ITRS<->AltAz and ITRS<->HADec transforms exist.
    """
    # Check ITRS->AltAz transform is direct (single step)
    trans_to_altaz = frame_transform_graph.get_transform(ITRS, AltAz).transforms
    assert len(trans_to_altaz) == 1, "ITRS->AltAz should be a direct transform"

    # Check AltAz->ITRS transform is direct (single step)
    trans_from_altaz = frame_transform_graph.get_transform(AltAz, ITRS).transforms
    assert len(trans_from_altaz) == 1, "AltAz->ITRS should be a direct transform"

    # Check ITRS->HADec transform is direct (single step)
    trans_to_hadec = frame_transform_graph.get_transform(ITRS, HADec).transforms
    assert len(trans_to_hadec) == 1, "ITRS->HADec should be a direct transform"

    # Check HADec->ITRS transform is direct (single step)
    trans_from_hadec = frame_transform_graph.get_transform(HADec, ITRS).transforms
    assert len(trans_from_hadec) == 1, "HADec->ITRS should be a direct transform"


def test_satellite_observation():
    """
    Test a realistic satellite observation scenario.

    This simulates observing a satellite in low Earth orbit from a ground station.
    """
    # Ground station at Greenwich
    observer = EarthLocation(lon=0*u.deg, lat=51.5*u.deg, height=0*u.m)
    obstime = Time('2020-01-01T12:00:00')

    # Simulate a satellite position in ITRS (e.g., ISS-like orbit at ~400 km altitude)
    # For simplicity, place it at a specific ITRS position
    sat_itrs = ITRS(x=4000*u.km, y=3000*u.km, z=4500*u.km, obstime=obstime)

    # Transform to AltAz to see where to point the telescope
    sat_altaz = sat_itrs.transform_to(AltAz(obstime=obstime, location=observer))

    # Verify we get reasonable values
    assert 0*u.deg <= sat_altaz.az <= 360*u.deg
    assert -90*u.deg <= sat_altaz.alt <= 90*u.deg
    assert sat_altaz.distance > 0*u.km

    # Transform back and verify
    sat_itrs_roundtrip = sat_altaz.transform_to(ITRS(obstime=obstime))
    assert_allclose(sat_itrs_roundtrip.cartesian.xyz, sat_itrs.cartesian.xyz,
                   atol=1*u.cm)


def test_zenith_observation():
    """
    Test observing a point at zenith from different locations.
    """
    obstime = Time('2020-01-01T12:00:00')

    # Test from multiple locations
    locations = [
        EarthLocation(lon=0*u.deg, lat=0*u.deg, height=0*u.m),      # Equator
        EarthLocation(lon=0*u.deg, lat=45*u.deg, height=0*u.m),     # Mid-latitude
        EarthLocation(lon=0*u.deg, lat=89*u.deg, height=0*u.m),     # Near pole
    ]

    for observer in locations:
        # Create a point at zenith (directly overhead)
        obs_itrs = observer.get_itrs(obstime)
        radial_vec = obs_itrs.cartesian.xyz / np.linalg.norm(obs_itrs.cartesian.xyz.value)
        zenith_itrs = CartesianRepresentation(
            obs_itrs.cartesian.xyz + radial_vec * 100 * u.km
        )
        itrs_coo = ITRS(zenith_itrs, obstime=obstime)

        # Transform to AltAz
        aa = itrs_coo.transform_to(AltAz(obstime=obstime, location=observer))

        # Should be at 90 degrees altitude (zenith)
        assert_allclose(aa.alt, 90*u.deg, atol=0.1*u.deg)

        # Transform to HADec
        hd = itrs_coo.transform_to(HADec(obstime=obstime, location=observer))

        # Declination should equal the observer's latitude
        assert_allclose(hd.dec, observer.lat, atol=0.1*u.deg)
