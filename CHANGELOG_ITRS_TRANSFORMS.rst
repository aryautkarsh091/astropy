New Feature: Direct ITRS to Observed Frame Transformations
===========================================================

Added direct transformation functions between ITRS and observed frames (AltAz and HADec)
that stay entirely within the ITRS frame. This provides a more intuitive and straightforward
approach for observing nearby terrestrial objects such as satellites, aircraft, mountains,
and buildings.

Key Features
------------

* Direct ITRS↔AltAz and ITRS↔HADec transformations without going through ICRS/GCRS/CIRS
* Treats ITRS coordinates as time-invariant, avoiding issues with Earth's orbital motion
* Expects geocentric ITRS coordinates as input and automatically handles topocentric conversion
* Properly handles UnitSphericalRepresentation (directions without distances)
* Simple rotation matrices based on observer location

Benefits
--------

* More intuitive for satellite and nearby object observations
* Avoids confusing aberration effects for Earth-fixed objects
* Prevents ITRS positions from drifting in Earth's orbital wake
* Simpler mental model for terrestrial observations

Usage Example
-------------

.. code-block:: python

    from astropy.coordinates import ITRS, AltAz, EarthLocation, CartesianRepresentation
    from astropy.time import Time
    from astropy import units as u

    # Observer location
    observer = EarthLocation(lat=40*u.deg, lon=-74*u.deg)
    obs_time = Time('2020-01-01T00:00:00')

    # Satellite position in ITRS
    satellite_xyz = [6800, 0, 0] * u.km
    satellite_itrs = ITRS(CartesianRepresentation(satellite_xyz), obstime=obs_time)

    # Transform to AltAz
    satellite_altaz = satellite_itrs.transform_to(AltAz(location=observer, obstime=obs_time))

    print(f"Altitude: {satellite_altaz.alt}")
    print(f"Azimuth: {satellite_altaz.az}")

Implementation Details
----------------------

* New module: ``astropy.coordinates.builtin_frames.itrs_observed_transforms``
* Transformations registered in the frame transform graph
* Comprehensive test suite in ``test_itrs_observed_transformations.py``
* Example script demonstrating satellite observation use case

Motivation
----------

This feature addresses recurring issues where users attempting to observe satellites
and other nearby objects were confused by the traditional ICRS-based transformations,
which apply aberration corrections appropriate for distant celestial objects but
counterintuitive for Earth-fixed positions. The new direct transformations provide
a more natural approach for these use cases while maintaining the existing
transformations for astronomical observations.

References
----------

* Related issue: #13319
* See ``ITRS_OBSERVED_TRANSFORMS.md`` for detailed documentation
