# Licensed under a 3-clause BSD style license - see LICENSE.rst
"""
Contains the transformation functions for direct ITRS to observed coordinate transformations.

This module provides a direct approach to ITRS<->AltAz and ITRS<->HADec transformations
that stays entirely within the ITRS frame, avoiding issues with geocentric versus topocentric
aberration that occur when transforming through ICRS.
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

    This transformation is purely geometric and stays within the ITRS reference frame.
    It converts between the geocentric ITRS Cartesian representation and the
    topocentric horizontal or equatorial representation.

    Parameters
    ----------
    observed_frame : AltAz or HADec
        The observed frame to transform to. Must have a valid location attribute.

    Returns
    -------
    mat : ndarray
        The rotation matrix for transforming from ITRS to the observed frame.
    """
    lon, lat, height = observed_frame.location.to_geodetic('WGS84')
    elong = lon.to_value(u.radian)

    if isinstance(observed_frame, AltAz):
        # Form ITRS to AltAz matrix
        # The AltAz frame has azimuth (longitude) increasing eastward from North,
        # and altitude (latitude) increasing upward from the horizon.
        # The transformation involves:
        # 1. Rotate by longitude about the z-axis
        # 2. Rotate by (90° - latitude) about the y-axis to align with local vertical
        # 3. Flip x-axis because AltAz frame is left-handed
        elat = lat.to_value(u.radian)
        # AltAz frame is left handed
        minus_x = np.eye(3)
        minus_x[0][0] = -1.0
        mat = (minus_x
               @ rotation_matrix(PIOVER2 - elat, 'y', unit=u.radian)
               @ rotation_matrix(elong, 'z', unit=u.radian))

    else:
        # Form ITRS to HADec matrix
        # The HADec frame has hour angle (longitude) and declination (latitude).
        # The transformation involves:
        # 1. Rotate by longitude about the z-axis
        # 2. Flip y-axis because HADec frame is left-handed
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

    This transformation treats ITRS coordinates as time-invariant and stays entirely
    within the ITRS reference frame. It is appropriate for nearby objects like
    satellites, mountains, or terrestrial features where the distinction between
    geocentric and topocentric aberration matters.

    The transformation does not perform any time-dependent adjustments to the ITRS
    position, as these coordinates are tied to the Earth's surface and rotating with it.
    The obstime of the output frame is simply adopted without modifying the input position.

    Parameters
    ----------
    itrs_coo : ITRS
        The ITRS coordinate to transform.
    observed_frame : AltAz or HADec
        The observed frame to transform to.

    Returns
    -------
    observed : AltAz or HADec
        The coordinate in the observed frame.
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
    Transform from an observed frame (AltAz or HADec) to ITRS.

    This transformation treats ITRS coordinates as time-invariant and stays entirely
    within the ITRS reference frame. It is appropriate for nearby objects like
    satellites, mountains, or terrestrial features.

    Parameters
    ----------
    observed_coo : AltAz or HADec
        The observed coordinate to transform.
    itrs_frame : ITRS
        The ITRS frame to transform to.

    Returns
    -------
    itrs : ITRS
        The coordinate in the ITRS frame.
    """
    # Form the topocentric ITRS position
    topocentric_itrs_repr = observed_coo.cartesian.transform(
        matrix_transpose(itrs_to_observed_mat(observed_coo)))
    # Form the geocentric ITRS position
    rep = topocentric_itrs_repr + observed_coo.location.get_itrs().cartesian
    return itrs_frame.realize_frame(rep)


# Create loopback transformations through ITRS
# These allow AltAz<->AltAz and HADec<->HADec transformations via ITRS
frame_transform_graph._add_merged_transform(AltAz, ITRS, AltAz)
frame_transform_graph._add_merged_transform(HADec, ITRS, HADec)
