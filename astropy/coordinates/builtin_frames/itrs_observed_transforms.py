# Licensed under a 3-clause BSD style license - see LICENSE.rst
"""
Contains the transformation functions for direct ITRS to Observed frame conversions.

This module provides direct transformations between ITRS and observed frames (AltAz, HADec)
that stay entirely within the ITRS frame without going through CIRS or ICRS. This approach
treats ITRS coordinates as time-invariant and avoids the confusing behavior of ITRS->ITRS
transforms that reference coordinates to the SSB rather than the rotating Earth.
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
    Compute the transformation matrix from ITRS to an observed frame (AltAz or HADec).

    This transformation is purely geometric, converting from the geocentric ITRS frame
    to a topocentric horizontal or equatorial frame. The transformation accounts for
    the observer's geodetic location on the WGS84 ellipsoid.

    Parameters
    ----------
    observed_frame : AltAz or HADec
        The target observed frame, which must have a valid location attribute.

    Returns
    -------
    mat : ndarray
        The 3x3 rotation matrix for transforming ITRS Cartesian coordinates to
        the observed frame's Cartesian coordinates.

    Notes
    -----
    - For AltAz: The frame is left-handed with azimuth measured East of North
      and altitude measured up from the horizon.
    - For HADec: The frame is left-handed with hour angle measured positive
      to the West and declination measured from the equator.
    """
    lon, lat, height = observed_frame.location.to_geodetic('WGS84')
    elong = lon.to_value(u.radian)

    if isinstance(observed_frame, AltAz):
        # form ITRS to AltAz matrix
        elat = lat.to_value(u.radian)
        # AltAz frame is left handed
        minus_x = np.eye(3)
        minus_x[0][0] = -1.0
        mat = (minus_x
               @ rotation_matrix(PIOVER2 - elat, 'y', unit=u.radian)
               @ rotation_matrix(elong, 'z', unit=u.radian))

    else:
        # form ITRS to HADec matrix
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
    Transform ITRS coordinates to an observed frame (AltAz or HADec).

    This transformation stays entirely within the ITRS frame and treats ITRS coordinates
    as time-invariant. It performs a purely geometric transformation from geocentric ITRS
    to topocentric observed coordinates.

    Parameters
    ----------
    itrs_coo : ITRS
        The input ITRS coordinates.
    observed_frame : AltAz or HADec
        The target observed frame with location and obstime.

    Returns
    -------
    observed : AltAz or HADec
        The coordinates in the observed frame.

    Notes
    -----
    Synchronizing obstimes between ITRS frames makes no sense and is problematic.
    ITRS->ITRS transforms reference coordinates to the SSB instead of keeping them
    tied to the rotating Earth. Therefore, we treat ITRS coordinates as time-invariant
    and simply adopt the obstime of the output observed frame.

    This approach is particularly useful for observing nearby objects like satellites,
    where the distinction between geocentric and topocentric positions is important
    but aberration corrections are more straightforward.
    """
    # form the Topocentric ITRS position
    topocentric_itrs_repr = (itrs_coo.cartesian
                             - observed_frame.location.get_itrs().cartesian)
    rep = topocentric_itrs_repr.transform(itrs_to_observed_mat(observed_frame))
    return observed_frame.realize_frame(rep)


@frame_transform_graph.transform(FunctionTransformWithFiniteDifference, AltAz, ITRS)
@frame_transform_graph.transform(FunctionTransformWithFiniteDifference, HADec, ITRS)
def observed_to_itrs(observed_coo, itrs_frame):
    """
    Transform observed frame coordinates (AltAz or HADec) to ITRS.

    This transformation stays entirely within the ITRS frame and performs a purely
    geometric conversion from topocentric observed coordinates to geocentric ITRS.

    Parameters
    ----------
    observed_coo : AltAz or HADec
        The input coordinates in an observed frame.
    itrs_frame : ITRS
        The target ITRS frame.

    Returns
    -------
    itrs : ITRS
        The coordinates in the ITRS frame.

    Notes
    -----
    The transformation converts from topocentric to geocentric by adding back the
    observer's location. The resulting ITRS coordinates maintain the obstime from
    the input ITRS frame, treating the coordinates as time-invariant within ITRS.
    """
    # form the Topocentric ITRS position
    topocentric_itrs_repr = observed_coo.cartesian.transform(
        matrix_transpose(itrs_to_observed_mat(observed_coo)))

    # form the Geocentric ITRS position
    rep = topocentric_itrs_repr + observed_coo.location.get_itrs().cartesian
    return itrs_frame.realize_frame(rep)
