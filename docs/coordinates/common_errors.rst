.. _astropy-coordinates-common-errors:

Common mistakes
***************

The following are some common sources of difficulty when using `~astropy.coordinates`.

Object Separation
-----------------

When calculating the separation between objects, it is important to bear in mind that
:meth:`astropy.coordinates.SkyCoord.separation` gives a different answer depending
upon the order in which is used. For example::

    >>> import numpy as np
    >>> from astropy import units as u
    >>> from astropy.coordinates import SkyCoord, GCRS
    >>> from astropy.time import Time
    >>> t = Time("2010-05-22T00:00")
    >>> moon = SkyCoord(104.29*u.deg, 23.51*u.deg, 359367.3*u.km, frame=GCRS(obstime=t))
    >>> star = SkyCoord(101.4*u.deg, 23.02*u.deg, frame='icrs')
    >>> star.separation(moon) # doctest: +FLOAT_CMP
    <Angle 139.84211884 deg>
    >>> moon.separation(star) # doctest: +FLOAT_CMP
    <Angle 2.70390995 deg>

Why do these give such different answers?

The reason is that :meth:`astropy.coordinates.SkyCoord.separation` gives the separation as measured
in the frame of the |SkyCoord| object. So ``star.separation(moon)`` gives the angular separation
in the ICRS frame. This is the separation as it would appear from the Solar System Barycenter. For a
geocentric observer, ``moon.separation(star)`` gives the correct answer, since ``moon`` is in a
geocentric frame.

AltAz calculations for Earth-based objects
------------------------------------------

.. note::
   **As of Astropy X.X**, direct ITRS<->AltAz/HADec transformations have been added that
   correctly handle nearby objects without requiring the complex workaround described below.
   For nearby objects (satellites, aircraft, mountains, buildings, etc.) whose positions are
   naturally expressed in ITRS coordinates, you can now simply use::

       >>> obj_itrs = obj.get_itrs(t)
       >>> aa = obj_itrs.transform_to(AltAz(obstime=t, location=home))

   This will give the correct topocentric position directly. The transformation treats ITRS
   positions as Earth-fixed, which is appropriate for nearby objects.

Historical Context: Geocentric vs Topocentric Aberration
^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^^

Prior to Astropy X.X, one might expect that the following code snippet would produce an
altitude of exactly 90 degrees::

    >>> from astropy.coordinates import EarthLocation, AltAz
    >>> from astropy.time import Time
    >>> from astropy import units as u

    >>> t = Time('J2010')
    >>> obj = EarthLocation(-1*u.deg, 52*u.deg, height=10.*u.km)
    >>> home = EarthLocation(-1*u.deg, 52*u.deg, height=0.*u.km)
    >>> altaz_frame = AltAz(obstime=t, location=home)

However, when using the older transformation path through CIRS, this would give an incorrect result
due to the geocentric versus topocentric aberration issue. The problem arose because ITRS positions
were being transformed through frames that reference the Solar System Barycenter, which is inappropriate
for nearby Earth-fixed objects.

With the new direct ITRS<->observed transformations, this issue is resolved:

    >>> obj.get_itrs(t).transform_to(altaz_frame).alt # doctest: +FLOAT_CMP
    <Latitude 90. deg>

The new transformation correctly recognizes that for nearby objects, the ITRS position should be treated
as time-invariant and Earth-fixed, avoiding the aberration issues that arise when transforming through
CIRS or other space-based reference frames.

For Distant Objects
^^^^^^^^^^^^^^^^^^^

For distant objects (stars, planets, etc.), continue to use the traditional transformation paths
through CIRS or ICRS, as these properly account for aberration, precession, nutation, and other
effects relevant to celestial objects. The direct ITRS<->observed transformation is specifically
designed for nearby, Earth-fixed objects.

Legacy Workaround (Pre-X.X)
^^^^^^^^^^^^^^^^^^^^^^^^^^^^

If you need to use an older version of Astropy, the workaround for nearby objects is to manually
create a topocentric CIRS coordinate as follows::

    >>> from astropy.coordinates import EarthLocation, AltAz, ITRS, CIRS
    >>> from astropy.time import Time
    >>> from astropy import units as u

    >>> t = Time('J2010')
    >>> obj = EarthLocation(-1*u.deg, 52*u.deg, height=10.*u.km)
    >>> home = EarthLocation(-1*u.deg, 52*u.deg, height=0.*u.km)

    >>> # Make a ITRS vector of a straight overhead object
    >>> itrs_vec = obj.get_itrs(t).cartesian - home.get_itrs(t).cartesian

    >>> # Create a topocentric coordinate using CIRS
    >>> # Start by transforming the ITRS vector to CIRS
    >>> cirs_vec = ITRS(itrs_vec, obstime=t).transform_to(CIRS(obstime=t)).cartesian
    >>> # Make CIRS frame object with the correct data
    >>> cirs_topo = CIRS(cirs_vec, obstime=t, location=home)

    >>> # convert to AltAz
    >>> aa = cirs_topo.transform_to(AltAz(obstime=t, location=home))
    >>> aa.alt # doctest: +FLOAT_CMP
    <Latitude 90. deg>
