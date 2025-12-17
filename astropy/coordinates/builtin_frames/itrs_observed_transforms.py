# Licensed under a 3-clause BSD style license - see LICENSE.rst
"""
Contains the transformation functions for getting to "observed" systems from ITRS.

This module provides direct transformations between ITRS and observed frames
(AltAz and HADec) that stay entirely within the ITRS frame. This approach
treats ITRS positions as time-invariant and tied to the Earth, avoiding the
problematic behavior of ITRS->ITRS transforms that reference coordinates to
the SSB.

These transformations are particularly useful for observing nearby objects
such as satellites, where the geocentric vs topocentric distinction is
important and the standard transformations through CIRS can be confusing.
"""

import numpy as np

from astropy import units as u
from astropy.coordinates.baseframe import frame_transform_graph
from astropy.coordinates.transformations import FunctionTransformWithFiniteDifference
from astropy.coordinates.matrix_utilities import rotation_matrix, matrix_transpose

from .altaz import AltAz
from .hadec import HADec
from .itrs import ITRS
from .utils import PIOVER2


def itrs_to_observed_mat(observed_frame):
    """
    Compute the transformation matrix from ITRS to an observed frame (AltAz or HADec).

    This matrix converts from geocentric ITRS coordinates to topocentric observed
    coordinates (either Alt-Az or HA-Dec). The transformation is a pure rotation
    that accounts for the observer's location on Earth.

    Parameters
    ----------
    observed_frame : AltAz or HADec
        The observed frame, which must have a ``location`` attribute.

    Returns
    -------
    mat : ndarray
        A 3x3 rotation matrix that transforms from ITRS to the observed frame.
    """
    lon, lat, height = observed_frame.location.to_geodetic('WGS84')
    elong = lon.to_value(u.radian)

    if isinstance(observed_frame, AltAz):
        # Form ITRS to AltAz matrix
        # The AltAz frame has:
        # - z-axis pointing to zenith (up)
        # - x-axis pointing North
        # - y-axis pointing East
        # Note: AltAz frame is left-handed (azimuth increases clockwise from North)
        elat = lat.to_value(u.radian)

        # The transformation consists of:
        # 1. Rotate by longitude to align with local meridian
        # 2. Rotate by (90° - latitude) to align z with zenith
        # 3. Flip x-axis to make frame left-handed
        minus_x = np.eye(3)
        minus_x[0][0] = -1.0
        mat = (minus_x
               @ rotation_matrix(PIOVER2 - elat, 'y', unit=u.radian)
               @ rotation_matrix(elong, 'z', unit=u.radian))

    else:
        # Form ITRS to HADec matrix
        # The HADec frame has:
        # - z-axis pointing to North Celestial Pole
        # - x-axis pointing to local meridian
        # - y-axis pointing West
        # Note: HADec frame is left-handed (hour angle increases westward)

        # The transformation consists of:
        # 1. Rotate by longitude to align with local meridian
        # 2. Flip y-axis to make frame left-handed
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

    This transformation treats ITRS coordinates as time-invariant and tied to
    the Earth's surface. It does not attempt to synchronize obstimes, as doing
    so would cause ITRS coordinates to be incorrectly referenced to the SSB
    rather than remaining fixed to the rotating Earth.

    Parameters
    ----------
    itrs_coo : ITRS
        The ITRS coordinate to transform.
    observed_frame : AltAz or HADec
        The target observed frame.

    Returns
    -------
    observed : AltAz or HADec
        The transformed coordinate in the observed frame.
    """
    # Treat ITRS coordinates as time-invariant. Synchronizing obstimes here
    # makes no sense, as an ITRS->ITRS transform references coordinates to the
    # SSB rather than keeping them tied to the rotating Earth. Instead, we
    # simply adopt the output frame's obstime (which may be None).

    # Form the topocentric ITRS position by subtracting the observer location
    topocentric_itrs_repr = (itrs_coo.cartesian
                             - observed_frame.location.get_itrs().cartesian)

    # Apply the rotation matrix to convert to observed frame
    rep = topocentric_itrs_repr.transform(itrs_to_observed_mat(observed_frame))

    return observed_frame.realize_frame(rep)


@frame_transform_graph.transform(FunctionTransformWithFiniteDifference, AltAz, ITRS)
@frame_transform_graph.transform(FunctionTransformWithFiniteDifference, HADec, ITRS)
def observed_to_itrs(observed_coo, itrs_frame):
    """
    Transform from an observed frame (AltAz or HADec) to ITRS.

    This transformation treats ITRS coordinates as time-invariant and tied to
    the Earth's surface.

    Parameters
    ----------
    observed_coo : AltAz or HADec
        The observed coordinate to transform.
    itrs_frame : ITRS
        The target ITRS frame.

    Returns
    -------
    itrs : ITRS
        The transformed coordinate in the ITRS frame.
    """
    # Form the topocentric ITRS position by applying the inverse rotation
    topocentric_itrs_repr = observed_coo.cartesian.transform(
        matrix_transpose(itrs_to_observed_mat(observed_coo)))

    # Form the geocentric ITRS position by adding the observer location
    rep = topocentric_itrs_repr + observed_coo.location.get_itrs().cartesian

    return itrs_frame.realize_frame(rep)
