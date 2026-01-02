# Licensed under a 3-clause BSD style license - see LICENSE.rst

from astropy.utils.decorators import format_doc
from astropy.coordinates.representation import CartesianRepresentation, CartesianDifferential
from astropy.coordinates.baseframe import BaseCoordinateFrame, base_doc
from astropy.coordinates.attributes import TimeAttribute
from .utils import DEFAULT_OBSTIME

__all__ = ['ITRS']


@format_doc(base_doc, components="", footer="")
class ITRS(BaseCoordinateFrame):
    """
    A coordinate or frame in the International Terrestrial Reference System
    (ITRS).  This is approximately a geocentric system, although strictly it is
    defined by a series of reference locations near the surface of the Earth.
    For more background on the ITRS, see the references provided in the
    :ref:`astropy:astropy-coordinates-seealso` section of the documentation.

    Notes
    -----
    ITRS coordinates are particularly useful for representing Earth-fixed positions
    such as ground stations, satellites in Earth orbit, or other near-Earth objects.

    **Direct transformations to AltAz and HADec:**

    ITRS provides direct transformations to observed frames (AltAz and HADec) that
    stay entirely within the ITRS reference frame. These transformations treat ITRS
    coordinates as time-invariant (Earth-fixed), which is appropriate for terrestrial
    and near-Earth objects.

    This approach avoids the problematic behavior of ITRS->ITRS transforms at different
    obstimes, which reference coordinates to the Solar System Barycenter instead of
    keeping them Earth-fixed.

    Examples
    --------
    Observing a satellite from a ground station:

        >>> from astropy.coordinates import EarthLocation, ITRS, AltAz
        >>> from astropy.time import Time
        >>> from astropy import units as u
        >>> # Ground station location
        >>> location = EarthLocation(lon=-1*u.deg, lat=52*u.deg, height=0*u.km)
        >>> obstime = Time('2010-01-01T00:00:00')
        >>> # Satellite position in ITRS (Earth-fixed coordinates)
        >>> satellite = ITRS(x=6500*u.km, y=1000*u.km, z=2000*u.km, obstime=obstime)
        >>> # Transform to local horizontal coordinates
        >>> satellite_altaz = satellite.transform_to(AltAz(obstime=obstime, location=location))
        >>> # Now you can see the satellite's azimuth and altitude
        >>> print(satellite_altaz.az, satellite_altaz.alt)  # doctest: +SKIP

    For an object directly overhead in ITRS, the altitude will be exactly 90 degrees:

        >>> location = EarthLocation(lon=-1*u.deg, lat=52*u.deg, height=0*u.km)
        >>> obstime = Time('2010-01-01T00:00:00')
        >>> # Get the observer's ITRS position
        >>> observer_itrs = location.get_itrs(obstime)
        >>> # Create an object 10 km straight up (in the radial direction)
        >>> radial = observer_itrs.cartesian / observer_itrs.cartesian.norm()
        >>> overhead = ITRS(observer_itrs.cartesian + radial * 10*u.km, obstime=obstime)
        >>> # Transform to AltAz
        >>> overhead_altaz = overhead.transform_to(AltAz(obstime=obstime, location=location))
        >>> print(overhead_altaz.alt)  # doctest: +SKIP
        90d00m00s
    """

    default_representation = CartesianRepresentation
    default_differential = CartesianDifferential

    obstime = TimeAttribute(default=DEFAULT_OBSTIME)

    @property
    def earth_location(self):
        """
        The data in this frame as an `~astropy.coordinates.EarthLocation` class.
        """
        from astropy.coordinates.earth import EarthLocation

        cart = self.represent_as(CartesianRepresentation)
        return EarthLocation(x=cart.x, y=cart.y, z=cart.z)

# Self-transform is in intermediate_rotation_transforms.py with all the other
# ITRS transforms
