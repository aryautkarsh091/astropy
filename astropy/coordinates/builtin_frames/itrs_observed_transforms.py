# Licensed under a 3-clause BSD style license - see LICENSE.rst
"""
Direct ITRS to Observed (AltAz, HADec) transformations that stay within ITRS.

This module provides a direct approach to ITRS<->AltAz and ITRS<->HADec
transformations that avoids the problems with geocentric versus topocentric
aberration. The approach treats ITRS coordinates as time-invariant and performs
simple rotation transformations based on the observer's location.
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

__all__ = ['itrs_to_observed_mat', 'itrs_to_observed', 'observed_to_itrs']


def itrs_to_observed_mat(observed_frame):
    """
    Create the rotation matrix for ITRS to Observed frame transformation.

    This matrix transforms geocentric ITRS Cartesian coordinates to the
    topocentric observed frame (AltAz or HADec).

    Parameters
    ----------
    observed_frame : AltAz or HADec
        The target observed frame

    Returns
    -------
    mat : ndarray
        Rotation matrix to transform from ITRS to the observed frame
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
    Transform ITRS coordinates to Observed (AltAz or HADec) coordinates.

    This transformation stays within the ITRS frame and treats ITRS coordinates
    as time-invariant. It performs a direct rotation from geocentric ITRS to
    topocentric observed coordinates based on the observer's location.

    Parameters
    ----------
    itrs_coo : ITRS
        The ITRS coordinate to transform
    observed_frame : AltAz or HADec
        The target observed frame

    Returns
    -------
    observed : AltAz or HADec
        The coordinate in the observed frame

    Notes
    -----
    Trying to synchronize the obstimes here makes no sense. In fact,
    it's a real gotcha as doing an ITRS->ITRS transform references
    ITRS coordinates, which should be tied to the Earth, to the SSB.
    Instead, we treat ITRS coordinates as time invariant here.
    """
    # Check if input is UnitSphericalRepresentation
    from astropy.coordinates.representation import UnitSphericalRepresentation
    is_unitspherical = (isinstance(itrs_coo.data, UnitSphericalRepresentation) or
                        itrs_coo.cartesian.x.unit == u.one)

    if is_unitspherical:
        # For unit spherical, we can't subtract a real position, so just rotate
        # the direction. This effectively assumes an infinitely distant object.
        rep = itrs_coo.cartesian.transform(itrs_to_observed_mat(observed_frame))
    else:
        # form the Topocentric ITRS position
        topocentric_itrs_repr = (itrs_coo.cartesian
                                 - observed_frame.location.get_itrs().cartesian)
        rep = topocentric_itrs_repr.transform(itrs_to_observed_mat(observed_frame))

    return observed_frame.realize_frame(rep)


@frame_transform_graph.transform(FunctionTransformWithFiniteDifference, AltAz, ITRS)
@frame_transform_graph.transform(FunctionTransformWithFiniteDifference, HADec, ITRS)
def observed_to_itrs(observed_coo, itrs_frame):
    """
    Transform Observed (AltAz or HADec) coordinates to ITRS coordinates.

    This transformation stays within the ITRS frame and performs a direct
    rotation from topocentric observed coordinates to geocentric ITRS based
    on the observer's location.

    Parameters
    ----------
    observed_coo : AltAz or HADec
        The observed coordinate to transform
    itrs_frame : ITRS
        The target ITRS frame

    Returns
    -------
    itrs : ITRS
        The coordinate in the ITRS frame

    Notes
    -----
    The obstimes of the input and output frames are kept as-is, without
    attempting to synchronize them, since ITRS coordinates are treated
    as time-invariant.
    """
    # Check if input is UnitSphericalRepresentation
    from astropy.coordinates.representation import UnitSphericalRepresentation
    is_unitspherical = (isinstance(observed_coo.data, UnitSphericalRepresentation) or
                        observed_coo.cartesian.x.unit == u.one)

    # form the Topocentric ITRS position
    topocentric_itrs_repr = observed_coo.cartesian.transform(matrix_transpose(
                            itrs_to_observed_mat(observed_coo)))

    if is_unitspherical:
        # For unit spherical, we can't add a real position, so just return
        # the rotated direction
        rep = topocentric_itrs_repr
    else:
        # form the Geocentric ITRS position
        rep = topocentric_itrs_repr + observed_coo.location.get_itrs().cartesian

    return itrs_frame.realize_frame(rep)
