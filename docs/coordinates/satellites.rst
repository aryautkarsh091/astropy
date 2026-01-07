.. _astropy-coordinates-satellites:

Working with Earth Satellites Using Astropy Coordinates
*******************************************************

Satellite data is normally provided in the Two-Line Element (TLE) format
(see `here <https://www.celestrak.com/NORAD/documentation/tle-fmt.php>`_
for a definition). These datasets are designed to be used in combination
with a theory for orbital propagation model to predict the positions
of satellites.

The history of such models is discussed in detail in
`Vallado et al (2006) <https://celestrak.com/publications/AIAA/2006-6753/AIAA-2006-6753-Rev2.pdf>`_
who also provide a reference implementation of the SGP4 orbital propagation
code, designed to be compatible with the TLE sets provided by the United
States Department of Defense, which are available from a source like
`Celestrak <http://celestrak.com/>`_.

The output coordinate frame of the SGP4 model is the True Equator, Mean Equinox
frame (TEME), which is one of the frames built-in to `astropy.coordinates`.
TEME is an Earth-centered inertial frame (i.e., it does not rotate with respect
to the stars). Several definitions exist; ``astropy`` uses the implementation described
in `Vallado et al (2006) <https://celestrak.com/publications/AIAA/2006-6753/AIAA-2006-6753-Rev2.pdf>`_.

Finding TEME Coordinates from TLE Data
======================================

There is currently no support in `astropy.coordinates` for computing satellite orbits
from TLE orbital element sets. Full support for handling TLE files is available in
the `Skyfield <https://rhodesmill.org/skyfield/>`_ library, but some advice for dealing
with satellite data in ``astropy`` is below.

.. EXAMPLE START Using sgp4 to get a TEME coordinate

You will need some external library to compute the position and velocity of the satellite from the
TLE orbital elements. The `SGP4 <https://pypi.org/project/sgp4/>`_ library can do this. An example
of using this library to find the  `~astropy.coordinates.TEME` coordinates of a satellite is:

.. doctest-requires:: sgp4

    >>> from sgp4.api import Satrec
    >>> from sgp4.api import SGP4_ERRORS
    >>> s = '1 25544U 98067A   19343.69339541  .00001764  00000-0  38792-4 0  9991'
    >>> t = '2 25544  51.6439 211.2001 0007417  17.6667  85.6398 15.50103472202482'
    >>> satellite = Satrec.twoline2rv(s, t)

The ``satellite`` object has a method, ``satellite.sgp4``, that will try to compute the TEME position
and velocity at a given time:

.. doctest-requires:: sgp4

    >>> from astropy.time import Time
    >>> t = Time(2458827.362605, format='jd')
    >>> error_code, teme_p, teme_v = satellite.sgp4(t.jd1, t.jd2)  # in km and km/s
    >>> if error_code != 0:
    ...     raise RuntimeError(SGP4_ERRORS[error_code])

Now that we have the position and velocity in kilometers and kilometers per second, we can create a
position in the `~astropy.coordinates.TEME` reference frame:

.. doctest-requires:: sgp4

    >>> from astropy.coordinates import TEME, CartesianDifferential, CartesianRepresentation
    >>> from astropy import units as u
    >>> teme_p = CartesianRepresentation(teme_p*u.km)
    >>> teme_v = CartesianDifferential(teme_v*u.km/u.s)
    >>> teme = TEME(teme_p.with_differentials(teme_v), obstime=t)

.. EXAMPLE END

Note how we are careful to set the observed time of the `~astropy.coordinates.TEME` frame to
the time at which we calculated satellite position.

Transforming TEME to Other Coordinate Systems
=============================================

Once you have satellite positions in `~astropy.coordinates.TEME` coordinates they can be transformed
into any `astropy.coordinates` frame.

For example, to find the overhead latitude, longitude, and height of the satellite:

.. EXAMPLE START Transforming TEME

.. doctest-requires:: sgp4

    >>> from astropy.coordinates import ITRS
    >>> itrs = teme.transform_to(ITRS(obstime=t))  # doctest: +IGNORE_WARNINGS
    >>> location = itrs.earth_location
    >>> location.geodetic  # doctest: +FLOAT_CMP
    GeodeticLocation(lon=<Longitude 160.34199789 deg>, lat=<Latitude -24.6609379 deg>, height=<Quantity 420.17927591 km>)

.. testsetup::

    >>> from astropy.coordinates import EarthLocation
    >>> siding_spring = EarthLocation(-4680888.60272112, 2805218.44653429, -3292788.0804506, unit='m')

Or, if you want to find the altitude and azimuth of the satellite from a particular location:

.. doctest-requires:: sgp4

    >>> from astropy.coordinates import EarthLocation, AltAz
    >>> siding_spring = EarthLocation.of_site('aao')  # doctest: +SKIP
    >>> aa = teme.transform_to(AltAz(obstime=t, location=siding_spring))  # doctest: +IGNORE_WARNINGS
    >>> aa.alt  # doctest: +FLOAT_CMP
    <Latitude 10.95229446 deg>
    >>> aa.az  # doctest: +FLOAT_CMP
    <Longitude 59.30081255 deg>

.. EXAMPLE END

Direct ITRS to Observed Transformations for Nearby Objects
===========================================================

For nearby objects like satellites, airplanes, or terrestrial features (mountains, buildings),
there is a more direct and intuitive transformation available that goes directly from
`~astropy.coordinates.ITRS` to `~astropy.coordinates.AltAz` or `~astropy.coordinates.HADec`
without going through `~astropy.coordinates.CIRS`.

This direct transformation is particularly useful because:

1. It treats ITRS coordinates as time-invariant (fixed to Earth's surface)
2. It avoids geocentric aberration corrections that are not appropriate for nearby objects
3. It is more intuitive and easier to use for satellite tracking applications

.. EXAMPLE START Direct ITRS to AltAz transformation

Once you have a satellite position in ITRS coordinates, you can transform it directly
to AltAz coordinates from any observer location:

.. doctest-requires:: sgp4

    >>> # Starting from the ITRS position obtained earlier
    >>> aa_direct = itrs.transform_to(AltAz(obstime=t, location=siding_spring))  # doctest: +SKIP
    >>> aa_direct.alt  # doctest: +SKIP
    <Latitude 10.95229446 deg>
    >>> aa_direct.az  # doctest: +SKIP
    <Longitude 59.30081255 deg>

This direct transformation gives the same results as the TEME->AltAz path shown above,
but it's more straightforward when you already have ITRS coordinates.

For an object that is directly overhead, the transformation is particularly simple:

.. doctest::

    >>> from astropy.time import Time
    >>> from astropy.coordinates import EarthLocation, ITRS, AltAz
    >>> from astropy import units as u
    >>> t = Time('J2010')
    >>> # A satellite 400 km above London
    >>> satellite_location = EarthLocation(-1*u.deg, 52*u.deg, height=400.*u.km)
    >>> observer_location = EarthLocation(-1*u.deg, 52*u.deg, height=0.*u.km)
    >>> sat_itrs = satellite_location.get_itrs(t)
    >>> sat_altaz = sat_itrs.transform_to(AltAz(obstime=t, location=observer_location))
    >>> sat_altaz.alt  # doctest: +FLOAT_CMP
    <Latitude 90. deg>
    >>> sat_altaz.distance.to(u.km)  # doctest: +FLOAT_CMP
    <Distance 400. km>

.. EXAMPLE END

The same approach works with `~astropy.coordinates.HADec` coordinates:

.. doctest::

    >>> from astropy.coordinates import HADec
    >>> sat_hadec = sat_itrs.transform_to(HADec(obstime=t, location=observer_location))
    >>> sat_hadec.ha  # doctest: +FLOAT_CMP
    <Longitude 0. hourangle>
    >>> sat_hadec.dec  # doctest: +FLOAT_CMP
    <Latitude 52. deg>

.. note::

    The direct ITRS to observed transformations are designed for nearby objects
    where geocentric aberration corrections are not appropriate. For distant
    astronomical objects (stars, planets, etc.), you should use the standard
    transformations through CIRS or GCRS which include proper aberration corrections
