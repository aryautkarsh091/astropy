# Licensed under a 3-clause BSD style license - see LICENSE.rst
"""
Contains direct transformation functions for ITRS to/from observed coordinate systems
(AltAz and HADec) that stay within the ITRS frame and avoid aberration issues.

This approach treats ITRS coordinates as time-invariant positions tied to Earth,
rather than positions that need to be transformed through the SSB. This is more
appropriate for nearby objects like satellites, aircraft, and ground-based targets.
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
    Create the rotation matrix to transform from ITRS to an observed frame (AltAz or HADec).

    Parameters
    ----------
    observed_frame : AltAz or HADec
        The target observed frame containing location information

    Returns
    -------
    mat : ndarray
        3x3 rotation matrix for ITRS -> Observed transformation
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
    Transform ITRS coordinates to observed coordinates (AltAz or HADec).

    This transformation stays entirely within the ITRS frame and treats ITRS positions
    as time-invariant. It does not perform ITRS->ITRS transformations with different
    obstimes, which would incorrectly reference positions to the SSB.

    Parameters
    ----------
    itrs_coo : ITRS
        Input ITRS coordinate
    observed_frame : AltAz or HADec
        Target observed frame with location information

    Returns
    -------
    observed_coo : AltAz or HADec
        Coordinates in the observed frame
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
    Transform observed coordinates (AltAz or HADec) to ITRS coordinates.

    This transformation stays entirely within the ITRS frame and treats ITRS positions
    as time-invariant.

    Parameters
    ----------
    observed_coo : AltAz or HADec
        Input coordinate in observed frame
    itrs_frame : ITRS
        Target ITRS frame

    Returns
    -------
    itrs_coo : ITRS
        Coordinates in ITRS frame
    """
    # form the Topocentric ITRS position
    topocentric_itrs_repr = observed_coo.cartesian.transform(matrix_transpose(
                            itrs_to_observed_mat(observed_coo)))
    # form the Geocentric ITRS position
    rep = topocentric_itrs_repr + observed_coo.location.get_itrs().cartesian
    return itrs_frame.realize_frame(rep)


# Create loopback transformations via ITRS
frame_transform_graph._add_merged_transform(AltAz, ITRS, AltAz)
frame_transform_graph._add_merged_transform(HADec, ITRS, HADec)
