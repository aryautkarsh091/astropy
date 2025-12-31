# Licensed under a 3-clause BSD style license - see LICENSE.rst
"""
Contains the transformation functions for direct ITRS to Observed (AltAz, HADec) transformations.

This module provides a direct approach to transforming between ITRS and observed
coordinate frames (AltAz and HADec) that stays entirely within the ITRS frame.
This avoids the issues with geocentric versus topocentric aberration that arise
when transforming through intermediate frames like CIRS.
"""

import numpy as np

from astropy import units as u
from astropy.coordinates.baseframe import frame_transform_graph
from astropy.coordinates.transformations import FunctionTransformWithFiniteDifference
from astropy.coordinates.matrix_utilities import rotation_matrix, matrix_transpose

from .altaz import AltAz
from .hadec import HADec
from .itrs import ITRS
from .utils import PIOVER2


def itrs_to_observed_mat(observed_frame):
    """
    Compute the transformation matrix from ITRS to an observed frame (AltAz or HADec).

    This transformation is purely geometric, rotating from the Earth-fixed ITRS
    frame to the topocentric observed frame at the observer's location.

    Parameters
    ----------
    observed_frame : AltAz or HADec
        The target observed frame, which must have a location attribute.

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
    Transform from ITRS to an observed frame (AltAz or HADec).

    This transformation treats ITRS coordinates as time invariant, which is
    appropriate since ITRS is Earth-fixed. The transformation is purely geometric,
    converting from geocentric ITRS to topocentric observed coordinates.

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
    This transformation stays entirely within the ITRS frame and does not
    synchronize obstimes. ITRS coordinates are treated as time invariant because
    they are tied to the Earth. Synchronizing obstimes would involve an ITRS->ITRS
    transform that inappropriately references coordinates to the SSB rather than
    the rotating Earth.
    """
    # Form the topocentric ITRS position by subtracting observer location
    topocentric_itrs_repr = (itrs_coo.cartesian
                             - observed_frame.location.get_itrs().cartesian)

    # Transform to the observed frame coordinate system
    rep = topocentric_itrs_repr.transform(itrs_to_observed_mat(observed_frame))

    return observed_frame.realize_frame(rep)


@frame_transform_graph.transform(FunctionTransformWithFiniteDifference, AltAz, ITRS)
@frame_transform_graph.transform(FunctionTransformWithFiniteDifference, HADec, ITRS)
def observed_to_itrs(observed_coo, itrs_frame):
    """
    Transform from an observed frame (AltAz or HADec) to ITRS.

    This transformation is the inverse of itrs_to_observed, converting from
    topocentric observed coordinates back to geocentric ITRS.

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

    Notes
    -----
    The output ITRS coordinate adopts the obstime from the input observed
    coordinate, as ITRS coordinates are treated as time invariant in this
    transformation.
    """
    # Transform from observed frame to topocentric ITRS
    topocentric_itrs_repr = observed_coo.cartesian.transform(
        matrix_transpose(itrs_to_observed_mat(observed_coo)))

    # Form the geocentric ITRS position by adding observer location
    rep = topocentric_itrs_repr + observed_coo.location.get_itrs().cartesian

    return itrs_frame.realize_frame(rep)
