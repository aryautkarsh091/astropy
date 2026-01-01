# Licensed under a 3-clause BSD style license - see LICENSE.rst
"""
Contains the transformation functions for direct ITRS<->Observed transformations.

This module provides a direct approach to ITRS<->AltAz and ITRS<->HADec transformations
that stays entirely within the ITRS frame, avoiding the complications of geocentric
versus topocentric aberration that arise when transforming through intermediate frames.

The key feature of this approach is that it treats ITRS coordinates as time invariant,
which makes sense since ITRS is tied to the Earth's surface. The transformation simply
converts between different representations of the same topocentric position.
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
    Create the rotation matrix to convert from ITRS to an observed frame (AltAz or HADec).

    This matrix represents a simple rotation based on the observer's location on Earth,
    without any time-dependent effects like aberration or nutation.

    Parameters
    ----------
    observed_frame : AltAz or HADec
        The observed frame with location information

    Returns
    -------
    mat : ndarray
        3x3 rotation matrix to transform ITRS Cartesian coordinates to observed frame
    """
    lon, lat, height = observed_frame.location.to_geodetic('WGS84')
    elong = lon.to_value(u.radian)

    if isinstance(observed_frame, AltAz):
        # Form ITRS to AltAz matrix
        elat = lat.to_value(u.radian)
        # AltAz frame is left handed (Az increases East from North)
        minus_x = np.eye(3)
        minus_x[0][0] = -1.0
        mat = (minus_x
               @ rotation_matrix(PIOVER2 - elat, 'y', unit=u.radian)
               @ rotation_matrix(elong, 'z', unit=u.radian))

    else:
        # Form ITRS to HADec matrix
        # HADec frame is left handed (HA increases West from upper culmination)
        minus_y = np.eye(3)
        minus_y[1][1] = -1.0
        mat = (minus_y
               @ rotation_matrix(elong, 'z', unit=u.radian))
    return mat


@frame_transform_graph.transform(FunctionTransformWithFiniteDifference, ITRS, AltAz)
@frame_transform_graph.transform(FunctionTransformWithFiniteDifference, ITRS, HADec)
def itrs_to_observed(itrs_coo, observed_frame):
    """
    Convert ITRS coordinates to an observed frame (AltAz or HADec).

    This transformation stays entirely within the ITRS frame and treats ITRS positions
    as time invariant. It simply converts the topocentric position from Cartesian ITRS
    to the requested observed coordinate system.

    Note: This transformation does NOT synchronize obstimes between input and output frames.
    Making ITRS coordinates time-dependent by transforming ITRS->ITRS at different times
    would incorrectly reference the position to the solar system barycenter rather than
    the rotating Earth surface where the coordinates are intended to be fixed.

    Parameters
    ----------
    itrs_coo : ITRS
        The ITRS coordinate to transform
    observed_frame : AltAz or HADec
        The target observed frame (must have a location)

    Returns
    -------
    observed : AltAz or HADec
        The coordinates in the requested observed frame
    """
    # Trying to synchronize the obstimes here makes no sense. In fact,
    # it's a real gotcha as doing an ITRS->ITRS transform references
    # ITRS coordinates, which should be tied to the Earth, to the SSB.
    # Instead, we treat ITRS coordinates as time invariant here.

    # Form the topocentric ITRS position
    topocentric_itrs_repr = (itrs_coo.cartesian
                             - observed_frame.location.get_itrs().cartesian)
    rep = topocentric_itrs_repr.transform(itrs_to_observed_mat(observed_frame))
    return observed_frame.realize_frame(rep)


@frame_transform_graph.transform(FunctionTransformWithFiniteDifference, AltAz, ITRS)
@frame_transform_graph.transform(FunctionTransformWithFiniteDifference, HADec, ITRS)
def observed_to_itrs(observed_coo, itrs_frame):
    """
    Convert an observed frame coordinate (AltAz or HADec) to ITRS.

    This transformation stays entirely within the ITRS frame and treats ITRS positions
    as time invariant. It converts the topocentric observed position to Cartesian ITRS
    and adds the observer's location to get the geocentric position.

    Parameters
    ----------
    observed_coo : AltAz or HADec
        The observed coordinate to transform
    itrs_frame : ITRS
        The target ITRS frame

    Returns
    -------
    itrs : ITRS
        The coordinates in the ITRS frame
    """
    # Form the topocentric ITRS position
    topocentric_itrs_repr = observed_coo.cartesian.transform(
        matrix_transpose(itrs_to_observed_mat(observed_coo)))
    # Form the geocentric ITRS position
    rep = topocentric_itrs_repr + observed_coo.location.get_itrs().cartesian
    return itrs_frame.realize_frame(rep)
