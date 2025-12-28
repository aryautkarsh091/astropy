# Licensed under a 3-clause BSD style license - see LICENSE.rst
"""
Contains the direct transformation functions for ITRS to "observed" systems.

This module provides direct transformations between ITRS and AltAz/HADec frames
that stay entirely within the ITRS reference frame, avoiding the complications
of geocentric vs topocentric aberration that arise when transforming through
ICRS or CIRS.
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

    This matrix represents a pure rotation from the ITRS Cartesian frame to the
    topocentric observed frame at the observer's location. The transformation is
    time-invariant in the sense that ITRS coordinates are tied to the Earth's
    surface and do not require time-dependent corrections.

    Parameters
    ----------
    observed_frame : AltAz or HADec frame
        The target observed frame containing the observer location.

    Returns
    -------
    mat : ndarray
        3x3 rotation matrix from ITRS to the observed frame.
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
    Convert ITRS coordinates to an observed frame (AltAz or HADec).

    This transformation stays entirely within the ITRS reference frame, treating
    the Earth-fixed ITRS coordinates as time-invariant. This approach is appropriate
    for nearby objects like satellites, aircraft, or terrestrial features where the
    topocentric position relative to the observer is what matters.

    The transformation does NOT synchronize obstimes between frames. Attempting to
    do an ITRS->ITRS transform with different obstimes would incorrectly reference
    the ITRS coordinates (which should be tied to the Earth) to the SSB.

    Parameters
    ----------
    itrs_coo : ITRS coordinate
        The input ITRS coordinate.
    observed_frame : AltAz or HADec frame
        The target observed frame.

    Returns
    -------
    observed_coo : AltAz or HADec coordinate
        The coordinate in the observed frame.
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
    Convert observed coordinates (AltAz or HADec) to ITRS.

    This transformation stays entirely within the ITRS reference frame, converting
    the topocentric observed coordinates back to geocentric ITRS coordinates.

    Parameters
    ----------
    observed_coo : AltAz or HADec coordinate
        The input observed coordinate.
    itrs_frame : ITRS frame
        The target ITRS frame.

    Returns
    -------
    itrs_coo : ITRS coordinate
        The coordinate in the ITRS frame.
    """
    # form the Topocentric ITRS position
    topocentric_itrs_repr = observed_coo.cartesian.transform(matrix_transpose(
                            itrs_to_observed_mat(observed_coo)))
    # form the Geocentric ITRS position
    rep = topocentric_itrs_repr + observed_coo.location.get_itrs().cartesian
    return itrs_frame.realize_frame(rep)
