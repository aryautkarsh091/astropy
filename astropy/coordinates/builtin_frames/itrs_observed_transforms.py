# Licensed under a 3-clause BSD style license - see LICENSE.rst
"""
Contains direct transformation functions between ITRS and Observed frames (AltAz, HADec).

This module implements a more intuitive approach to transforming between ITRS
and observed frames by staying entirely within the ITRS (Earth-fixed) coordinate
system and performing only geometric rotations based on the observer's location.

This approach is particularly useful for nearby objects like satellites, aircraft,
or terrestrial features where:
1. The distinction between geocentric and topocentric aberration is important
2. ITRS coordinates should remain fixed to the Earth rather than being referenced
   to the Solar System Barycenter (SSB)

The transformations treat ITRS coordinates as time-invariant, which avoids the
problematic behavior where ITRS->ITRS transforms at different obstimes would
move coordinates millions of kilometers due to Earth's orbit around the SSB.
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
    Create rotation matrix to transform from ITRS to an observed frame (AltAz or HADec).

    This matrix converts geocentric ITRS Cartesian coordinates to either AltAz or HADec
    coordinates. The transformation is purely geometric, based on the observer's location.

    Parameters
    ----------
    observed_frame : AltAz or HADec
        The target observed frame, which must have a valid location attribute.

    Returns
    -------
    mat : ndarray
        3x3 rotation matrix for transforming ITRS to observed coordinates.

    Notes
    -----
    For AltAz:
        - The frame is left-handed (azimuth increases clockwise from North)
        - The transformation accounts for both longitude rotation and latitude tilt

    For HADec:
        - The frame is left-handed (hour angle is positive westward)
        - The transformation accounts for longitude rotation only
    """
    lon, lat, height = observed_frame.location.to_geodetic('WGS84')
    elong = lon.to_value(u.radian)

    if isinstance(observed_frame, AltAz):
        # Form ITRS to AltAz matrix
        elat = lat.to_value(u.radian)
        # AltAz frame is left handed
        minus_x = np.eye(3)
        minus_x[0][0] = -1.0
        mat = (minus_x
               @ rotation_matrix(PIOVER2 - elat, 'y', unit=u.radian)
               @ rotation_matrix(elong, 'z', unit=u.radian))

    else:
        # Form ITRS to HADec matrix
        # HADec frame is left handed
        minus_y = np.eye(3)
        minus_y[1][1] = -1.0
        mat = (minus_y
               @ rotation_matrix(elong, 'z', unit=u.radian))

    return mat


@frame_transform_graph.transform(FunctionTransformWithFiniteDifference, ITRS, AltAz)
@frame_transform_graph.transform(FunctionTransformWithFiniteDifference, ITRS, HADec)
def itrs_to_observed(itrs_coo, observed_frame):
    """
    Transform ITRS coordinates to observed coordinates (AltAz or HADec).

    This transformation stays entirely within the ITRS (Earth-fixed) reference frame
    and performs only the geometric rotations needed to convert to topocentric
    observed coordinates.

    Parameters
    ----------
    itrs_coo : ITRS
        Input ITRS coordinate.
    observed_frame : AltAz or HADec
        Target observed frame with location (and optionally obstime) defined.

    Returns
    -------
    observed_coo : AltAz or HADec
        Coordinate in the requested observed frame.

    Notes
    -----
    This transformation treats ITRS coordinates as time-invariant. Trying to
    synchronize obstimes makes no sense because an ITRS->ITRS transform at
    different obstimes would reference ITRS coordinates (which should be tied
    to the Earth) to the Solar System Barycenter (SSB), potentially moving them
    millions of kilometers.

    The output frame adopts the obstime of the input observed_frame, even if
    it is None (the default for AltAz and HADec frames). This is appropriate
    because the geometric relationship is defined by the location, not the time.
    """
    # Form the topocentric ITRS position
    # Subtract the observer's location from the object's position
    topocentric_itrs_repr = (itrs_coo.cartesian
                             - observed_frame.location.get_itrs().cartesian)

    # Apply the rotation matrix to convert to observed frame
    rep = topocentric_itrs_repr.transform(itrs_to_observed_mat(observed_frame))

    return observed_frame.realize_frame(rep)


@frame_transform_graph.transform(FunctionTransformWithFiniteDifference, AltAz, ITRS)
@frame_transform_graph.transform(FunctionTransformWithFiniteDifference, HADec, ITRS)
def observed_to_itrs(observed_coo, itrs_frame):
    """
    Transform observed coordinates (AltAz or HADec) to ITRS coordinates.

    This transformation stays entirely within the ITRS (Earth-fixed) reference frame
    and performs only the geometric rotations needed to convert from topocentric
    observed coordinates back to geocentric ITRS.

    Parameters
    ----------
    observed_coo : AltAz or HADec
        Input observed coordinate.
    itrs_frame : ITRS
        Target ITRS frame (obstime is typically ignored, see Notes).

    Returns
    -------
    itrs_coo : ITRS
        Coordinate in ITRS frame.

    Notes
    -----
    This transformation treats ITRS coordinates as time-invariant. The obstime
    of the input observed frame is used for any time-dependent calculations related
    to the observer's position, but the resulting ITRS coordinates are considered
    fixed to the Earth.

    The output ITRS frame's obstime is adopted from itrs_frame if specified,
    but this does not affect the coordinate values themselves.
    """
    # Form the topocentric ITRS position by applying the inverse rotation
    topocentric_itrs_repr = observed_coo.cartesian.transform(
        matrix_transpose(itrs_to_observed_mat(observed_coo)))

    # Form the geocentric ITRS position by adding the observer's location
    rep = topocentric_itrs_repr + observed_coo.location.get_itrs().cartesian

    return itrs_frame.realize_frame(rep)
