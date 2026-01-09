# Licensed under a 3-clause BSD style license - see LICENSE.rst
"""
Contains the direct transformation functions for ITRS<->observed coordinate transformations.

This module provides a direct approach to transformations between ITRS and "observed"
systems (AltAz and HADec) that stays entirely within the ITRS frame. This is particularly
useful for observing nearby objects (satellites, aircraft, terrestrial targets) where
the traditional path through CIRS can lead to confusion about geocentric vs topocentric
aberration.

The key feature of this approach is that it treats ITRS coordinates as time-invariant,
which is appropriate since ITRS positions are tied to the rotating Earth. The obstime
of the output frame is simply adopted from the observed frame.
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
    Compute the rotation matrix from ITRS to the observed frame (AltAz or HADec).

    Parameters
    ----------
    observed_frame : AltAz or HADec
        The observed frame with location information.

    Returns
    -------
    mat : ndarray
        The 3x3 rotation matrix to transform from ITRS to the observed frame.
    """
    lon, lat, height = observed_frame.location.to_geodetic('WGS84')
    elong = lon.to_value(u.radian)

    if isinstance(observed_frame, AltAz):
        # Form ITRS to AltAz matrix
        elat = lat.to_value(u.radian)
        # AltAz frame is left-handed
        minus_x = np.eye(3)
        minus_x[0][0] = -1.0
        mat = (minus_x
               @ rotation_matrix(PIOVER2 - elat, 'y', unit=u.radian)
               @ rotation_matrix(elong, 'z', unit=u.radian))
    else:
        # Form ITRS to HADec matrix
        # HADec frame is left-handed
        minus_y = np.eye(3)
        minus_y[1][1] = -1.0
        mat = (minus_y
               @ rotation_matrix(elong, 'z', unit=u.radian))

    return mat


@frame_transform_graph.transform(FunctionTransformWithFiniteDifference, ITRS, AltAz)
@frame_transform_graph.transform(FunctionTransformWithFiniteDifference, ITRS, HADec)
def itrs_to_observed(itrs_coo, observed_frame):
    """
    Transform from ITRS to an observed frame (AltAz or HADec).

    This transformation stays entirely within ITRS and merely converts between
    ITRS and the observed coordinate representation. It treats ITRS coordinates
    as time-invariant, which is appropriate since ITRS positions are tied to
    the rotating Earth.

    Parameters
    ----------
    itrs_coo : ITRS
        The input ITRS coordinate.
    observed_frame : AltAz or HADec
        The target observed frame.

    Returns
    -------
    observed_coo : AltAz or HADec
        The coordinate in the observed frame.

    Notes
    -----
    Synchronizing obstimes makes no sense here. In fact, doing an ITRS->ITRS
    transform for differing obstimes references ITRS coordinates to the SSB
    rather than to the rotating Earth, which is a real gotcha for nearby objects.
    Instead, we treat ITRS coordinates as time invariant and simply adopt the
    obstime of the output frame.
    """
    # Form the topocentric ITRS position
    topocentric_itrs_repr = (itrs_coo.cartesian
                             - observed_frame.location.get_itrs().cartesian)

    # Transform to the observed frame
    rep = topocentric_itrs_repr.transform(itrs_to_observed_mat(observed_frame))

    return observed_frame.realize_frame(rep)


@frame_transform_graph.transform(FunctionTransformWithFiniteDifference, AltAz, ITRS)
@frame_transform_graph.transform(FunctionTransformWithFiniteDifference, HADec, ITRS)
def observed_to_itrs(observed_coo, itrs_frame):
    """
    Transform from an observed frame (AltAz or HADec) to ITRS.

    This transformation stays entirely within ITRS and merely converts from
    the observed coordinate representation to ITRS.

    Parameters
    ----------
    observed_coo : AltAz or HADec
        The input observed coordinate.
    itrs_frame : ITRS
        The target ITRS frame.

    Returns
    -------
    itrs_coo : ITRS
        The coordinate in the ITRS frame.
    """
    # Form the topocentric ITRS position
    topocentric_itrs_repr = observed_coo.cartesian.transform(
        matrix_transpose(itrs_to_observed_mat(observed_coo)))

    # Form the geocentric ITRS position
    rep = topocentric_itrs_repr + observed_coo.location.get_itrs().cartesian

    return itrs_frame.realize_frame(rep)
