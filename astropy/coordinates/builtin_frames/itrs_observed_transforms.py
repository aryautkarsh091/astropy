# Licensed under a 3-clause BSD style license - see LICENSE.rst
"""
Contains the transformation functions for direct ITRS<->Observed (AltAz, HADec) transformations.

This module provides a direct approach to transforming between ITRS and observed frames
(AltAz and HADec) that stays entirely within the ITRS frame, avoiding the complications
of geocentric versus topocentric aberration that arise when going through GCRS or CIRS.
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
    Create a transformation matrix from ITRS to an observed frame (AltAz or HADec).

    This matrix transforms geocentric ITRS Cartesian coordinates to the local
    topocentric observed frame at the location specified in observed_frame.

    Parameters
    ----------
    observed_frame : AltAz or HADec
        The target observed frame with a specified location

    Returns
    -------
    mat : ndarray
        A 3x3 rotation matrix for the transformation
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

    This transformation treats ITRS coordinates as time-invariant, tied to the
    rotating Earth reference frame. The output frame's obstime is adopted without
    performing an ITRS->ITRS transform that would reference coordinates to the SSB.

    Parameters
    ----------
    itrs_coo : ITRS
        The input ITRS coordinate
    observed_frame : AltAz or HADec
        The target observed frame

    Returns
    -------
    observed_coo : AltAz or HADec
        The transformed coordinate in the observed frame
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
    Transform an observed frame coordinate (AltAz or HADec) to ITRS.

    This transformation treats ITRS coordinates as time-invariant, tied to the
    rotating Earth reference frame. The output frame's obstime is adopted.

    Parameters
    ----------
    observed_coo : AltAz or HADec
        The input observed frame coordinate
    itrs_frame : ITRS
        The target ITRS frame

    Returns
    -------
    itrs_coo : ITRS
        The transformed coordinate in ITRS
    """
    # form the Topocentric ITRS position
    topocentric_itrs_repr = observed_coo.cartesian.transform(matrix_transpose(
                            itrs_to_observed_mat(observed_coo)))
    # form the Geocentric ITRS position
    rep = topocentric_itrs_repr + observed_coo.location.get_itrs().cartesian
    return itrs_frame.realize_frame(rep)


# Create loopback transformations
# These allow direct transformation between observed frames at different times/locations
# by going through ITRS as an intermediate
frame_transform_graph._add_merged_transform(AltAz, ITRS, AltAz)
frame_transform_graph._add_merged_transform(HADec, ITRS, HADec)
