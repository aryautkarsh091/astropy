# Licensed under a 3-clause BSD style license - see LICENSE.rst
"""
Contains the transformation functions for direct ITRS<->Observed (AltAz, HADec) transforms.

This module provides a direct approach to ITRS<->Observed transformations that stays
entirely within the ITRS frame, avoiding the complications of geocentric versus
topocentric aberration that arise when going through GCRS/ICRS.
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
    Create the rotation matrix to convert from ITRS to the observed frame.

    This matrix performs a purely geometric rotation from Earth-fixed ITRS
    coordinates to the horizon-based (AltAz) or equatorial-based (HADec)
    coordinates for the observer's location.

    Parameters
    ----------
    observed_frame : AltAz or HADec
        The observed frame containing the location information.

    Returns
    -------
    mat : ndarray
        The rotation matrix to transform ITRS Cartesian coordinates to
        the observed frame's Cartesian coordinates.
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
    Convert ITRS coordinates to observed frame (AltAz or HADec).

    This transformation stays entirely within the ITRS and treats ITRS coordinates
    as time invariant. It makes no sense to do an ITRS->ITRS transform for differing
    obstimes, so the obstime of the output frame is simply adopted.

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
    This transformation does NOT include refraction corrections. Refraction
    should be handled by setting appropriate atmospheric parameters (pressure,
    temperature, etc.) in the observed frame, which will be applied by the
    standard ICRS<->Observed transformations if needed.
    """
    # Form the topocentric ITRS position
    # Subtract observer location to get topocentric vector
    topocentric_itrs_repr = (itrs_coo.cartesian
                             - observed_frame.location.get_itrs().cartesian)

    # Apply rotation matrix to convert to observed frame
    rep = topocentric_itrs_repr.transform(itrs_to_observed_mat(observed_frame))

    return observed_frame.realize_frame(rep)


@frame_transform_graph.transform(FunctionTransformWithFiniteDifference, AltAz, ITRS)
@frame_transform_graph.transform(FunctionTransformWithFiniteDifference, HADec, ITRS)
def observed_to_itrs(observed_coo, itrs_frame):
    """
    Convert observed frame (AltAz or HADec) coordinates to ITRS.

    This transformation stays entirely within the ITRS and treats ITRS coordinates
    as time invariant.

    Parameters
    ----------
    observed_coo : AltAz or HADec
        The observed coordinate to transform.
    itrs_frame : ITRS
        The target ITRS frame.

    Returns
    -------
    itrs_coo : ITRS
        The transformed coordinate in the ITRS frame.

    Notes
    -----
    This transformation does NOT include refraction corrections. If the input
    observed coordinate includes refraction effects, those will be preserved
    in the transformation (which may not be physically meaningful for nearby objects).
    """
    # Form the topocentric ITRS position by applying inverse rotation
    topocentric_itrs_repr = observed_coo.cartesian.transform(
        matrix_transpose(itrs_to_observed_mat(observed_coo)))

    # Form the geocentric ITRS position by adding observer location
    rep = topocentric_itrs_repr + observed_coo.location.get_itrs().cartesian

    return itrs_frame.realize_frame(rep)
