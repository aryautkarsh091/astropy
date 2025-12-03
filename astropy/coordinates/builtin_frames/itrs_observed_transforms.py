# Licensed under a 3-clause BSD style license - see LICENSE.rst
"""
Contains direct transformation functions between ITRS and observed frames (AltAz, HADec).

This module implements a direct approach to ITRS<->Observed transformations that stays
entirely within the ITRS frame. This avoids the geocentric versus topocentric aberration
issues that arise when transforming through CIRS or other intermediate frames for nearby
objects like satellites, airplanes, or ground-based targets.

The key insight is that for nearby objects whose positions are naturally expressed in ITRS,
it makes no sense to transform their ITRS coordinates through frames that reference the
solar system barycenter (SSB). Such transformations would place the object millions of
kilometers away from Earth as the coordinate system moves with the SSB.

Instead, this module treats ITRS positions as time-invariant and simply applies geometric
rotations to convert between ITRS Cartesian coordinates and observed coordinates (AltAz
or HADec) at the observer's location.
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
    Compute the rotation matrix for transforming ITRS to observed frame coordinates.

    This matrix converts geocentric ITRS Cartesian coordinates to the local horizontal
    or equatorial coordinate system at the observer's location.

    Parameters
    ----------
    observed_frame : AltAz or HADec
        The observed frame containing the location attribute.

    Returns
    -------
    mat : ndarray
        A 3x3 rotation matrix (or stack of matrices) for transforming from ITRS to
        the observed frame.

    Notes
    -----
    For AltAz:
        The transformation accounts for the left-handed nature of the AltAz frame
        (Az increases clockwise when viewed from above) by including a reflection
        in the X axis.

    For HADec:
        The transformation accounts for the left-handed nature of the HADec frame
        (HA is negative to the east) by including a reflection in the Y axis.
    """
    lon, lat, height = observed_frame.location.to_geodetic('WGS84')
    elong = lon.to_value(u.radian)

    if isinstance(observed_frame, AltAz):
        # Form ITRS to AltAz matrix
        elat = lat.to_value(u.radian)
        # AltAz frame is left-handed (Az increases eastward/clockwise from above)
        minus_x = np.eye(3)
        minus_x[0][0] = -1.0
        # Rotation sequence:
        # 1. Rotate by longitude to align with local meridian
        # 2. Rotate by (90° - latitude) to align with local horizontal
        # 3. Reflect X to get correct Az handedness
        mat = (minus_x
               @ rotation_matrix(PIOVER2 - elat, 'y', unit=u.radian)
               @ rotation_matrix(elong, 'z', unit=u.radian))

    else:
        # Form ITRS to HADec matrix
        # HADec frame is left-handed (HA is negative to the east)
        minus_y = np.eye(3)
        minus_y[1][1] = -1.0
        # Rotation sequence:
        # 1. Rotate by longitude to align with local meridian
        # 2. Reflect Y to get correct HA handedness
        mat = (minus_y
               @ rotation_matrix(elong, 'z', unit=u.radian))

    return mat


@frame_transform_graph.transform(FunctionTransformWithFiniteDifference, ITRS, AltAz)
@frame_transform_graph.transform(FunctionTransformWithFiniteDifference, ITRS, HADec)
def itrs_to_observed(itrs_coo, observed_frame):
    """
    Transform ITRS coordinates to observed frame (AltAz or HADec).

    This transformation treats ITRS coordinates as time-invariant, which is appropriate
    for nearby objects that are naturally tied to the Earth's surface or near-Earth space.

    Parameters
    ----------
    itrs_coo : ITRS
        The ITRS coordinate to transform.
    observed_frame : AltAz or HADec
        The target observed frame.

    Returns
    -------
    observed_coo : AltAz or HADec
        The coordinate in the observed frame.

    Notes
    -----
    This transformation does NOT synchronize obstimes between frames. The obstime of the
    output frame is simply adopted. This is intentional because:

    1. ITRS coordinates for nearby objects should be treated as fixed to the Earth
    2. Attempting to transform ITRS->ITRS for different obstimes would incorrectly
       reference the coordinates to the SSB, potentially displacing them by millions
       of kilometers from their intended Earth-fixed position
    3. The geometric relationship between ITRS and observed frames depends only on
       the observer's location on Earth, not on time

    The transformation:
    1. Computes topocentric ITRS position (object - observer)
    2. Applies rotation matrix to convert to observed frame coordinates
    """
    # Form the topocentric ITRS position vector
    # (position of object relative to observer, both in ITRS)
    topocentric_itrs_repr = (itrs_coo.cartesian
                             - observed_frame.location.get_itrs().cartesian)

    # Apply rotation to convert topocentric ITRS to observed frame
    rep = topocentric_itrs_repr.transform(itrs_to_observed_mat(observed_frame))

    return observed_frame.realize_frame(rep)


@frame_transform_graph.transform(FunctionTransformWithFiniteDifference, AltAz, ITRS)
@frame_transform_graph.transform(FunctionTransformWithFiniteDifference, HADec, ITRS)
def observed_to_itrs(observed_coo, itrs_frame):
    """
    Transform observed frame coordinates (AltAz or HADec) to ITRS.

    This transformation treats ITRS coordinates as time-invariant, which is appropriate
    for nearby objects that are naturally tied to the Earth's surface or near-Earth space.

    Parameters
    ----------
    observed_coo : AltAz or HADec
        The observed coordinate to transform.
    itrs_frame : ITRS
        The target ITRS frame.

    Returns
    -------
    itrs_coo : ITRS
        The coordinate in ITRS.

    Notes
    -----
    This transformation does NOT synchronize obstimes between frames. See the notes in
    `itrs_to_observed` for the rationale.

    The transformation:
    1. Applies inverse rotation matrix to convert observed frame to topocentric ITRS
    2. Adds observer's geocentric ITRS position to get geocentric ITRS position
    """
    # Apply inverse rotation to convert observed frame to topocentric ITRS
    topocentric_itrs_repr = observed_coo.cartesian.transform(
        matrix_transpose(itrs_to_observed_mat(observed_coo)))

    # Form the geocentric ITRS position
    # (add observer's position to get object's geocentric position)
    rep = topocentric_itrs_repr + observed_coo.location.get_itrs().cartesian

    return itrs_frame.realize_frame(rep)
