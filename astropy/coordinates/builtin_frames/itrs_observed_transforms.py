# Licensed under a 3-clause BSD style license - see LICENSE.rst
"""
Contains the transformation functions for direct conversions between ITRS and
observed frames (AltAz, HADec). These transformations stay entirely within the
ITRS coordinate system and avoid the complications of aberration that arise
when transforming through other intermediate frames like CIRS or GCRS.

This direct approach is particularly useful for observing nearby objects like
satellites, airplanes, or terrestrial features where geocentric vs topocentric
aberration corrections can be confusing or inappropriate.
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
    Compute the rotation matrix for transforming topocentric ITRS coordinates
    to the observed frame (AltAz or HADec).

    Parameters
    ----------
    observed_frame : AltAz or HADec
        The observed frame with location information

    Returns
    -------
    mat : ndarray
        The rotation matrix to transform from ITRS to the observed frame
    """
    lon, lat, height = observed_frame.location.to_geodetic('WGS84')
    elong = lon.to_value(u.radian)

    if isinstance(observed_frame, AltAz):
        # Form ITRS to AltAz matrix
        # The AltAz frame is defined with azimuth measured East of North
        # and altitude measured up from the horizon
        elat = lat.to_value(u.radian)
        # AltAz frame is left-handed (azimuth increases clockwise when viewed from above)
        minus_x = np.eye(3)
        minus_x[0][0] = -1.0
        mat = (minus_x
               @ rotation_matrix(PIOVER2 - elat, 'y', unit=u.radian)
               @ rotation_matrix(elong, 'z', unit=u.radian))

    else:
        # Form ITRS to HADec matrix
        # The HADec frame is defined with hour angle measured from upper culmination
        # HADec frame is left-handed (hour angle is negative to the East)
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

    This transformation stays entirely within the ITRS coordinate system and
    simply performs a rotation to the topocentric observed frame. The ITRS
    coordinates are treated as time-invariant; the obstime of the observed
    frame is adopted without attempting to transform ITRS coordinates between
    different obstimes (which would incorrectly reference them to the SSB).

    Parameters
    ----------
    itrs_coo : ITRS
        The ITRS coordinate to transform
    observed_frame : AltAz or HADec
        The target observed frame

    Returns
    -------
    observed : AltAz or HADec
        The coordinates in the observed frame
    """
    # Synchronizing obstimes here makes no sense. In fact, it's a real gotcha
    # as doing an ITRS->ITRS transform references ITRS coordinates, which should
    # be tied to the Earth, to the SSB. Instead, we treat ITRS coordinates as
    # time invariant here.

    # Form the topocentric ITRS position
    topocentric_itrs_repr = (itrs_coo.cartesian
                             - observed_frame.location.get_itrs().cartesian)
    rep = topocentric_itrs_repr.transform(itrs_to_observed_mat(observed_frame))
    return observed_frame.realize_frame(rep)


@frame_transform_graph.transform(FunctionTransformWithFiniteDifference, AltAz, ITRS)
@frame_transform_graph.transform(FunctionTransformWithFiniteDifference, HADec, ITRS)
def observed_to_itrs(observed_coo, itrs_frame):
    """
    Transform observed coordinates (AltAz or HADec) to ITRS.

    This transformation stays entirely within the ITRS coordinate system and
    simply performs a rotation from the topocentric observed frame.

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
    topocentric_itrs_repr = observed_coo.cartesian.transform(matrix_transpose(
                            itrs_to_observed_mat(observed_coo)))
    # Form the geocentric ITRS position
    rep = topocentric_itrs_repr + observed_coo.location.get_itrs().cartesian
    return itrs_frame.realize_frame(rep)


# Create loopback transformations
frame_transform_graph._add_merged_transform(AltAz, ITRS, AltAz)
frame_transform_graph._add_merged_transform(HADec, ITRS, HADec)
