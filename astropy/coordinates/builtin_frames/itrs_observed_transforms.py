# Licensed under a 3-clause BSD style license - see LICENSE.rst
"""
Contains the transformation functions for getting to "observed" systems from ITRS.

This module implements a direct approach to ITRS<->AltAz and ITRS<->HADec transformations
that stays entirely within the ITRS frame and treats ITRS positions as time invariant.
This approach is more intuitive for observing nearby objects (satellites, aircraft, etc.)
where geocentric vs topocentric aberration issues can be confusing.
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
    Compute the transformation matrix from ITRS to the observed frame (AltAz or HADec).

    This transformation converts geocentric ITRS Cartesian coordinates to topocentric
    coordinates in the observed frame. It consists of:
    1. A rotation by the observer's longitude about the z-axis
    2. A rotation by (90° - latitude) about the y-axis (for AltAz)
    3. Flipping one axis to account for the left-handed coordinate system

    Parameters
    ----------
    observed_frame : AltAz or HADec frame
        The target observed frame containing location information

    Returns
    -------
    mat : ndarray
        3x3 rotation matrix for transforming ITRS to observed coordinates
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
    Transform ITRS coordinates to AltAz or HADec coordinates.

    This transformation treats ITRS coordinates as time invariant and simply converts
    between coordinate systems. It does not perform any time-dependent transformations.
    The obstime of the output frame is adopted directly from the observed_frame parameter.

    This approach is designed for observing nearby objects where the ITRS position should
    stay fixed to the Earth rather than being referenced to the SSB.

    Parameters
    ----------
    itrs_coo : ITRS
        Input ITRS coordinate
    observed_frame : AltAz or HADec
        Target observed frame

    Returns
    -------
    observed : AltAz or HADec
        Coordinate in the observed frame
    """
    # Trying to synchronize the obstimes here makes no sense. In fact,
    # it's a real gotcha as doing an ITRS->ITRS transform references
    # ITRS coordinates, which should be tied to the Earth, to the SSB.
    # Instead, we treat ITRS coordinates as time invariant here.

    # form the Topocentric ITRS position
    topocentric_itrs_repr = (itrs_coo.cartesian
                             - observed_frame.location.get_itrs().cartesian)
    rep = topocentric_itrs_repr.transform(itrs_to_observed_mat(observed_frame))
    return observed_frame.realize_frame(rep)


@frame_transform_graph.transform(FunctionTransformWithFiniteDifference, AltAz, ITRS)
@frame_transform_graph.transform(FunctionTransformWithFiniteDifference, HADec, ITRS)
def observed_to_itrs(observed_coo, itrs_frame):
    """
    Transform AltAz or HADec coordinates to ITRS coordinates.

    This transformation treats the observed coordinates as topocentric and converts
    them to geocentric ITRS coordinates by applying the inverse rotation and adding
    back the observer's location.

    Parameters
    ----------
    observed_coo : AltAz or HADec
        Input observed coordinate
    itrs_frame : ITRS
        Target ITRS frame

    Returns
    -------
    itrs : ITRS
        Coordinate in ITRS frame
    """
    # form the Topocentric ITRS position
    topocentric_itrs_repr = observed_coo.cartesian.transform(matrix_transpose(
                            itrs_to_observed_mat(observed_coo)))
    # form the Geocentric ITRS position
    rep = topocentric_itrs_repr + observed_coo.location.get_itrs().cartesian
    return itrs_frame.realize_frame(rep)
