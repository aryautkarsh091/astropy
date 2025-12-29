# Licensed under a 3-clause BSD style license - see LICENSE.rst
"""
Contains the direct transformation functions for ITRS to "observed" systems.

This module implements a direct approach to ITRS<->AltAz and ITRS<->HADec
transformations that stays entirely within the ITRS frame. This avoids the
complications of geocentric versus topocentric aberration that occur when
transforming through ICRS/GCRS/CIRS.

The key insight is that for nearby objects (satellites, airplanes, mountains,
buildings, etc.) that are essentially fixed to the Earth's surface, we should
treat the ITRS coordinates as time-invariant and simply perform geometric
rotations to convert between coordinate systems.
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
    Compute the rotation matrix from ITRS to an observed frame (AltAz or HADec).

    This is a purely geometric transformation based on the observer's location.
    The transformation rotates from the geocentric ITRS frame to a topocentric
    observed frame.

    Parameters
    ----------
    observed_frame : AltAz or HADec
        The target observed frame, which must have a location attribute.

    Returns
    -------
    mat : ndarray
        A 3x3 rotation matrix to transform from ITRS to the observed frame.

    Notes
    -----
    For AltAz:
        The transformation is: ITRS -> rotate by longitude -> rotate to align
        with local horizontal -> flip x-axis (for left-handed AltAz frame)

    For HADec:
        The transformation is: ITRS -> rotate by longitude -> flip y-axis
        (for left-handed HADec frame)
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
    Transform ITRS coordinates to observed frame (AltAz or HADec).

    This is a direct transformation that treats ITRS coordinates as time-invariant
    and performs a purely geometric rotation based on the observer's location.

    Synchronizing obstimes between ITRS and observed frames is explicitly avoided
    because ITRS->ITRS transforms at different obstimes reference coordinates to
    the Solar System Barycenter (SSB) rather than to the rotating Earth. For
    nearby objects that are fixed to Earth's surface, this would incorrectly
    displace them by millions of kilometers.

    Parameters
    ----------
    itrs_coo : ITRS
        The ITRS coordinate to transform.
    observed_frame : AltAz or HADec
        The target observed frame.

    Returns
    -------
    observed_coo : AltAz or HADec
        The transformed coordinate in the observed frame.

    Notes
    -----
    The obstime of the output frame is adopted from the observed_frame parameter,
    even if it is None (the default for AltAz and HADec frames). This is because
    ITRS positions represent locations fixed to Earth and should not be
    transformed across different obstimes using the standard ITRS->ITRS transform.
    """
    # Form the topocentric ITRS position
    topocentric_itrs_repr = (itrs_coo.cartesian
                             - observed_frame.location.get_itrs().cartesian)

    # Apply rotation to observed frame
    rep = topocentric_itrs_repr.transform(itrs_to_observed_mat(observed_frame))

    return observed_frame.realize_frame(rep)


@frame_transform_graph.transform(FunctionTransformWithFiniteDifference, AltAz, ITRS)
@frame_transform_graph.transform(FunctionTransformWithFiniteDifference, HADec, ITRS)
def observed_to_itrs(observed_coo, itrs_frame):
    """
    Transform observed frame (AltAz or HADec) coordinates to ITRS.

    This is the inverse of itrs_to_observed, performing a purely geometric
    rotation to convert from the topocentric observed frame to geocentric ITRS.

    Parameters
    ----------
    observed_coo : AltAz or HADec
        The observed coordinate to transform.
    itrs_frame : ITRS
        The target ITRS frame.

    Returns
    -------
    itrs_coo : ITRS
        The transformed coordinate in ITRS.

    Notes
    -----
    The obstime of the output frame is adopted from the itrs_frame parameter.
    If itrs_frame.obstime is None or not specified, it will use the default
    ITRS obstime.
    """
    # Form the topocentric ITRS position by applying inverse rotation
    topocentric_itrs_repr = observed_coo.cartesian.transform(
        matrix_transpose(itrs_to_observed_mat(observed_coo)))

    # Form the geocentric ITRS position
    rep = topocentric_itrs_repr + observed_coo.location.get_itrs().cartesian

    return itrs_frame.realize_frame(rep)


# Add loopback transformations
frame_transform_graph._add_merged_transform(AltAz, ITRS, AltAz)
frame_transform_graph._add_merged_transform(HADec, ITRS, HADec)
