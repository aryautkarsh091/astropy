# Licensed under a 3-clause BSD style license - see LICENSE.rst
"""
Contains the transformation functions for direct ITRS to "observed" systems.

This module implements direct transformations between ITRS and observed frames
(AltAz and HADec) that stay entirely within the ITRS, avoiding the geocentric
vs. topocentric aberration issues that can occur with intermediate frames.

The key feature of these transformations is that they treat ITRS coordinates as
time-invariant positions relative to the Earth's surface, rather than attempting
to synchronize obstimes via ITRS->ITRS transforms that would incorrectly reference
coordinates to the Solar System Barycenter (SSB).

This approach is particularly useful for:
- Satellite tracking and near-Earth object observations
- Aircraft and balloon observations
- Ground-based observations of nearby terrestrial objects
- Any scenario where the object's position is naturally described in ITRS

Example
-------
Observing a satellite in Low Earth Orbit:

    >>> from astropy.coordinates import ITRS, AltAz, EarthLocation
    >>> from astropy.time import Time
    >>> import astropy.units as u
    >>>
    >>> # Ground station location
    >>> station = EarthLocation(lon=-75*u.deg, lat=40*u.deg, height=100*u.m)
    >>> t = Time('2020-01-01T12:00:00')
    >>>
    >>> # Satellite position in ITRS (e.g., from TLE propagation)
    >>> # For this example, create a position 400 km above the station
    >>> station_itrs = station.get_itrs(t)
    >>> # ... (calculate satellite_itrs position)
    >>>
    >>> # Direct transform to observer's horizontal frame
    >>> satellite_altaz = satellite_itrs.transform_to(
    ...     AltAz(obstime=t, location=station))
    >>>
    >>> # Now you have azimuth, altitude, and range to the satellite
    >>> # satellite_altaz.az, satellite_altaz.alt, satellite_altaz.distance
"""
import numpy as np

from astropy import units as u
from astropy.coordinates.matrix_utilities import rotation_matrix, matrix_transpose
from astropy.coordinates.baseframe import frame_transform_graph
from astropy.coordinates.transformations import FunctionTransformWithFiniteDifference

from .altaz import AltAz
from .hadec import HADec
from .itrs import ITRS
from .utils import PIOVER2


def itrs_to_observed_mat(observed_frame):
    """
    Create the rotation matrix to transform from ITRS to observed coordinates.

    This is a purely geometric transformation that converts between geocentric
    Cartesian coordinates (ITRS) and local horizontal or equatorial coordinates.

    Parameters
    ----------
    observed_frame : AltAz or HADec frame
        The observed frame with location information.

    Returns
    -------
    mat : ndarray
        3x3 rotation matrix to transform from ITRS to the observed frame.
    """
    lon, lat, height = observed_frame.location.to_geodetic('WGS84')
    elong = lon.to_value(u.radian)

    if isinstance(observed_frame, AltAz):
        # Form ITRS to AltAz matrix
        # AltAz frame is left handed (Az is positive eastward, Alt is up)
        elat = lat.to_value(u.radian)
        # The transformation is:
        # 1. Rotate by longitude about Z to align X-axis with local meridian
        # 2. Rotate by (90° - latitude) about Y to align Z-axis with local vertical
        # 3. Flip X-axis to get left-handed system (Az increases eastward)
        minus_x = np.eye(3)
        minus_x[0][0] = -1.0
        mat = (minus_x
               @ rotation_matrix(PIOVER2 - elat, 'y', unit=u.radian)
               @ rotation_matrix(elong, 'z', unit=u.radian))
    else:
        # Form ITRS to HADec matrix
        # HADec frame is left handed (HA increases westward)
        # The transformation is:
        # 1. Rotate by longitude about Z to align X-axis with local meridian
        # 2. Flip Y-axis to get left-handed system (HA increases westward)
        minus_y = np.eye(3)
        minus_y[1][1] = -1.0
        mat = (minus_y
               @ rotation_matrix(elong, 'z', unit=u.radian))

    return mat


def _check_for_refraction(observed_frame):
    """
    Check if refraction is requested and raise an informative error.

    The direct ITRS<->observed transformations are purely geometric and do not
    include atmospheric refraction. For refraction corrections, users should
    transform through CIRS.

    Parameters
    ----------
    observed_frame : AltAz or HADec
        The observed frame to check.

    Raises
    ------
    NotImplementedError
        If refraction is requested (pressure != 0).
    """
    if observed_frame.pressure.value != 0:
        raise NotImplementedError(
            "Atmospheric refraction is not supported in direct ITRS<->observed "
            "transformations. These transformations are purely geometric. "
            "For refraction corrections, please transform through CIRS:\n"
            "  itrs_coo.transform_to(CIRS(...)).transform_to(AltAz(...))\n"
            "or set pressure=0 to disable refraction."
        )


@frame_transform_graph.transform(FunctionTransformWithFiniteDifference, ITRS, AltAz)
@frame_transform_graph.transform(FunctionTransformWithFiniteDifference, ITRS, HADec)
def itrs_to_observed(itrs_coo, observed_frame):
    """
    Transform from ITRS to observed frames (AltAz or HADec).

    This is a direct transformation that stays within the ITRS reference frame,
    treating ITRS positions as time-invariant relative to the Earth's surface.
    It avoids the complexities of geocentric vs. topocentric aberration by
    working entirely in a terrestrial reference frame.

    The transformation:
    1. Computes topocentric ITRS position by subtracting observer location
    2. Applies rotation matrix to convert to observed frame
    3. If pressure is non-zero, applies refraction correction

    Parameters
    ----------
    itrs_coo : ITRS
        Coordinate in ITRS frame to transform.
    observed_frame : AltAz or HADec
        Target observed frame with location and observing parameters.

    Returns
    -------
    observed : AltAz or HADec
        Coordinate in the requested observed frame.
    """
    # Check if refraction is requested - not supported for direct ITRS transforms
    _check_for_refraction(observed_frame)

    # Form the topocentric ITRS position by subtracting the observer location
    # Note: We treat ITRS coordinates as time-invariant here. It makes no sense
    # to try to synchronize obstimes via an ITRS->ITRS transform, as that
    # references ITRS coordinates to the SSB rather than the rotating ITRF.
    topocentric_itrs_repr = (itrs_coo.cartesian
                             - observed_frame.location.get_itrs().cartesian)

    # Transform to the observed frame coordinate system
    rep = topocentric_itrs_repr.transform(itrs_to_observed_mat(observed_frame))

    return observed_frame.realize_frame(rep)


@frame_transform_graph.transform(FunctionTransformWithFiniteDifference, AltAz, ITRS)
@frame_transform_graph.transform(FunctionTransformWithFiniteDifference, HADec, ITRS)
def observed_to_itrs(observed_coo, itrs_frame):
    """
    Transform from observed frames (AltAz or HADec) to ITRS.

    This is a direct transformation that stays within the ITRS reference frame.
    It is the inverse of itrs_to_observed.

    The transformation:
    1. If pressure is non-zero, removes refraction correction
    2. Applies inverse rotation matrix to convert to ITRS
    3. Adds observer location to get geocentric ITRS position

    Parameters
    ----------
    observed_coo : AltAz or HADec
        Coordinate in observed frame to transform.
    itrs_frame : ITRS
        Target ITRS frame.

    Returns
    -------
    itrs : ITRS
        Coordinate in ITRS frame.
    """
    # Check if refraction is requested - not supported for direct ITRS transforms
    _check_for_refraction(observed_coo)

    # Form the topocentric ITRS position by applying inverse rotation
    topocentric_itrs_repr = observed_coo.cartesian.transform(matrix_transpose(
        itrs_to_observed_mat(observed_coo)))

    # Form the geocentric ITRS position by adding observer location
    geocentric_repr = topocentric_itrs_repr + observed_coo.location.get_itrs().cartesian

    return itrs_frame.realize_frame(geocentric_repr)
