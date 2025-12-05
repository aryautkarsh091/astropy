# Licensed under a 3-clause BSD style license - see LICENSE.rst
"""
Contains the direct transformation functions for ITRS to "observed" systems.
This module provides a direct approach that stays within the ITRS and simply
converts between ITRS, AltAz, and HADec coordinates without going through
intermediate frames like CIRS or ICRS.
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

    Parameters
    ----------
    observed_frame : AltAz or HADec
        The target observed frame with location information

    Returns
    -------
    mat : ndarray
        The 3x3 rotation matrix to transform from ITRS to the observed frame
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

    This transformation stays entirely within the ITRS and merely converts
    between ITRS, AltAz, and HADec coordinates. It treats the ITRS position
    as time invariant - the obstime of the output frame is simply adopted.

    This approach is particularly useful for nearby objects (satellites,
    airplanes, mountains, buildings) where the geocentric vs topocentric
    aberration distinction becomes important.

    Parameters
    ----------
    itrs_coo : ITRS
        The ITRS coordinate to transform
    observed_frame : AltAz or HADec
        The target observed frame

    Returns
    -------
    observed_coo : AltAz or HADec
        The transformed coordinate in the observed frame

    Notes
    -----
    This transformation makes no sense for ITRS->ITRS transform with differing
    obstimes between the input and output frame. The obstime of the output
    frame is simply adopted, as the current ITRS->ITRS transform refers ITRS
    coordinates to the SSB rather than the rotating ITRF. Since ITRS positions
    tend to be nearby, any transform from one time to another would leave the
    ITRS position lost in the wake of the Earth's orbit around the SSB.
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
    Transform observed coordinates (AltAz or HADec) to ITRS.

    This transformation stays entirely within the ITRS and merely converts
    between AltAz/HADec and ITRS coordinates. It treats the ITRS position
    as time invariant.

    Parameters
    ----------
    observed_coo : AltAz or HADec
        The observed coordinate to transform
    itrs_frame : ITRS
        The target ITRS frame

    Returns
    -------
    itrs_coo : ITRS
        The transformed coordinate in ITRS
    """
    # form the Topocentric ITRS position
    topocentric_itrs_repr = observed_coo.cartesian.transform(
        matrix_transpose(itrs_to_observed_mat(observed_coo)))

    # form the Geocentric ITRS position
    rep = topocentric_itrs_repr + observed_coo.location.get_itrs().cartesian
    return itrs_frame.realize_frame(rep)


# Create loopback transformations for Observed frames via ITRS
# These allow transforming between different observed frames or different times
frame_transform_graph._add_merged_transform(AltAz, ITRS, AltAz)
frame_transform_graph._add_merged_transform(HADec, ITRS, HADec)
