# Licensed under a 3-clause BSD style license - see LICENSE.rst
"""
Contains the transformation functions for direct ITRS<->Observed conversions.

This module provides direct transformations between ITRS and observed frames
(AltAz and HADec) that stay within the ITRS frame without going through
intermediate celestial frames. This approach treats ITRS positions as
time-invariant, which is appropriate for local/nearby objects like satellites,
aircraft, or ground-based targets.

The key principle is that these transformations are purely geometric rotations
based on the observer's location on Earth, without applying aberration
corrections or other effects that are appropriate for celestial objects but
not for nearby terrestrial targets.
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
    Compute the transformation matrix from ITRS to an observed frame.

    This matrix converts topocentric ITRS Cartesian coordinates to either
    AltAz or HADec coordinates. The transformation is purely geometric,
    based on the observer's geodetic location.

    Parameters
    ----------
    observed_frame : AltAz or HADec
        The target observed frame, which must have a defined location attribute.

    Returns
    -------
    mat : ndarray
        3x3 rotation matrix to transform from ITRS to the observed frame.

    Notes
    -----
    For AltAz: The transformation accounts for the observer's longitude and
    latitude. The AltAz frame is left-handed (azimuth increases eastward),
    so we include a sign flip on the x-axis.

    For HADec: The transformation only accounts for the observer's longitude,
    rotating to align with the local meridian. The HADec frame is also
    left-handed (hour angle increases westward), so we include a sign flip
    on the y-axis.
    """
    lon, lat, height = observed_frame.location.to_geodetic('WGS84')
    elong = lon.to_value(u.radian)

    if isinstance(observed_frame, AltAz):
        # Form ITRS to AltAz matrix
        # AltAz has azimuth measured East from North, altitude from horizon
        elat = lat.to_value(u.radian)
        # AltAz frame is left-handed, so flip x-axis
        minus_x = np.eye(3)
        minus_x[0][0] = -1.0
        # Rotation sequence:
        # 1. Rotate by longitude around z-axis (aligns with local meridian)
        # 2. Rotate by (90° - latitude) around y-axis (aligns with local vertical)
        # 3. Flip x to account for left-handed frame
        mat = (minus_x
               @ rotation_matrix(PIOVER2 - elat, 'y', unit=u.radian)
               @ rotation_matrix(elong, 'z', unit=u.radian))
    else:
        # Form ITRS to HADec matrix
        # HADec has hour angle measured from upper culmination (local meridian)
        # HADec frame is left-handed, so flip y-axis
        minus_y = np.eye(3)
        minus_y[1][1] = -1.0
        # Only need to rotate by longitude around z-axis
        mat = (minus_y
               @ rotation_matrix(elong, 'z', unit=u.radian))

    return mat


@frame_transform_graph.transform(FunctionTransformWithFiniteDifference, ITRS, AltAz)
@frame_transform_graph.transform(FunctionTransformWithFiniteDifference, ITRS, HADec)
def itrs_to_observed(itrs_coo, observed_frame):
    """
    Transform from ITRS to observed frames (AltAz or HADec).

    This is a direct geometric transformation that treats ITRS coordinates
    as time-invariant. It does not apply aberration corrections or other
    effects appropriate for celestial sources.

    Parameters
    ----------
    itrs_coo : ITRS
        Input ITRS coordinates (geocentric).
    observed_frame : AltAz or HADec
        Target observed frame with location attribute.

    Returns
    -------
    observed : AltAz or HADec
        Coordinates in the target observed frame.

    Notes
    -----
    The transformation treats ITRS coordinates as fixed to the rotating Earth.
    We do not attempt to transform between different obstimes, as this would
    reference ITRS coordinates to the solar system barycenter rather than
    keeping them Earth-fixed. The output frame's obstime is adopted directly.

    For local objects (satellites, aircraft, buildings, etc.), this approach
    gives the correct geometric relationship without the confusion of
    geocentric vs. topocentric aberration that affects the ICRS->AltAz path.
    """
    # Form the topocentric ITRS position vector
    # This is simply the difference between the object and observer positions
    topocentric_itrs_repr = (itrs_coo.cartesian
                             - observed_frame.location.get_itrs().cartesian)

    # Apply the rotation matrix to convert to observed frame
    rep = topocentric_itrs_repr.transform(itrs_to_observed_mat(observed_frame))

    return observed_frame.realize_frame(rep)


@frame_transform_graph.transform(FunctionTransformWithFiniteDifference, AltAz, ITRS)
@frame_transform_graph.transform(FunctionTransformWithFiniteDifference, HADec, ITRS)
def observed_to_itrs(observed_coo, itrs_frame):
    """
    Transform from observed frames (AltAz or HADec) to ITRS.

    This is the inverse of the ITRS to observed transformation, converting
    local horizontal or equatorial coordinates back to ITRS.

    Parameters
    ----------
    observed_coo : AltAz or HADec
        Input coordinates in an observed frame.
    itrs_frame : ITRS
        Target ITRS frame.

    Returns
    -------
    itrs : ITRS
        Geocentric ITRS coordinates.

    Notes
    -----
    The transformation first converts the observed coordinates to topocentric
    ITRS Cartesian coordinates, then adds the observer's position to get
    geocentric ITRS coordinates.
    """
    # Convert observed coordinates to topocentric ITRS Cartesian
    # Use the transpose of the forward transformation matrix
    topocentric_itrs_repr = observed_coo.cartesian.transform(
        matrix_transpose(itrs_to_observed_mat(observed_coo)))

    # Add observer's position to get geocentric ITRS coordinates
    rep = topocentric_itrs_repr + observed_coo.location.get_itrs().cartesian

    return itrs_frame.realize_frame(rep)
