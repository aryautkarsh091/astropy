# Licensed under a 3-clause BSD style license - see LICENSE.rst
"""
Contains the transformation functions for getting to "observed" systems from ITRS.

This module provides direct ITRS<->AltAz and ITRS<->HADec transformations that stay
entirely within the ITRS frame. This approach treats ITRS coordinates as time-invariant,
which is appropriate for Earth-bound objects like satellites, buildings, and mountains.

The key insight is that ITRS coordinates should remain tied to the rotating Earth,
not be referenced to the SSB (Solar System Barycenter) as happens with the standard
ITRS->ITRS transform at different obstimes.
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
    Create the transformation matrix from ITRS to an observed frame (AltAz or HADec).

    This matrix depends only on the observer's location on Earth and converts from
    the ITRS Cartesian frame to the topocentric frame.

    Parameters
    ----------
    observed_frame : AltAz or HADec
        The observed frame, which must have a defined location attribute.

    Returns
    -------
    mat : ndarray
        The 3x3 rotation matrix for transforming from ITRS to the observed frame.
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
    Convert an ITRS coordinate to an observed frame (AltAz or HADec).

    This transformation stays entirely within the ITRS frame and simply converts
    between coordinate representations. ITRS coordinates are treated as time-invariant,
    meaning the obstime of the ITRS frame is ignored and the obstime of the output
    frame is adopted instead. This is appropriate for Earth-bound objects.

    The key steps are:
    1. Compute the topocentric ITRS position (geocentric ITRS - observer location)
    2. Apply the rotation matrix to convert to the observed frame

    Parameters
    ----------
    itrs_coo : ITRS
        The ITRS coordinate to transform.
    observed_frame : AltAz or HADec
        The target observed frame.

    Returns
    -------
    observed : AltAz or HADec
        The coordinate in the observed frame.

    Notes
    -----
    Trying to synchronize the obstimes here makes no sense. In fact, it's a real
    gotcha as doing an ITRS->ITRS transform references ITRS coordinates, which
    should be tied to the Earth, to the SSB. Instead, we treat ITRS coordinates
    as time invariant here.
    """
    # Form the Topocentric ITRS position
    topocentric_itrs_repr = (itrs_coo.cartesian
                             - observed_frame.location.get_itrs().cartesian)

    # Apply the rotation matrix to convert to observed frame
    rep = topocentric_itrs_repr.transform(itrs_to_observed_mat(observed_frame))

    return observed_frame.realize_frame(rep)


@frame_transform_graph.transform(FunctionTransformWithFiniteDifference, AltAz, ITRS)
@frame_transform_graph.transform(FunctionTransformWithFiniteDifference, HADec, ITRS)
def observed_to_itrs(observed_coo, itrs_frame):
    """
    Convert an observed coordinate (AltAz or HADec) to ITRS.

    This transformation stays entirely within the ITRS frame and simply converts
    between coordinate representations.

    The key steps are:
    1. Apply the inverse rotation matrix to convert from observed frame to ITRS
    2. Add the observer location to get the geocentric ITRS position

    Parameters
    ----------
    observed_coo : AltAz or HADec
        The observed coordinate to transform.
    itrs_frame : ITRS
        The target ITRS frame.

    Returns
    -------
    itrs : ITRS
        The coordinate in the ITRS frame.
    """
    # Form the Topocentric ITRS position by applying the inverse rotation
    topocentric_itrs_repr = observed_coo.cartesian.transform(
        matrix_transpose(itrs_to_observed_mat(observed_coo)))

    # Form the Geocentric ITRS position
    rep = topocentric_itrs_repr + observed_coo.location.get_itrs().cartesian

    return itrs_frame.realize_frame(rep)


# Create loopback transformations
# These allow AltAz<->AltAz and HADec<->HADec transformations via ITRS
frame_transform_graph._add_merged_transform(AltAz, ITRS, AltAz)
frame_transform_graph._add_merged_transform(HADec, ITRS, HADec)
