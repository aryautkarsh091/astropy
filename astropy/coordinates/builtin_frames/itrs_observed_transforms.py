# Licensed under a 3-clause BSD style license - see LICENSE.rst
"""
Contains the direct transformation functions for ITRS<->AltAz and ITRS<->HADec.

This module implements direct rotational transforms between ITRS and observed
frames (AltAz, HADec) that stay within the ITRS, avoiding the geocentric vs
topocentric aberration issues that arise when transforming through ICRS/GCRS.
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
    Create the rotation matrix to transform from ITRS to an observed frame.

    This matrix converts geocentric ITRS coordinates to topocentric coordinates
    in the observed frame (AltAz or HADec), staying entirely within the rotating
    ITRS without referencing to inertial frames.

    Parameters
    ----------
    observed_frame : AltAz or HADec
        The target observed frame with location information.

    Returns
    -------
    mat : ndarray
        Rotation matrix to transform from ITRS to the observed frame.
    """
    lon, lat, height = observed_frame.location.to_geodetic('WGS84')
    elong = lon.to_value(u.radian)

    if isinstance(observed_frame, AltAz):
        # Form ITRS to AltAz matrix
        # The AltAz frame has:
        # - x-axis pointing North
        # - y-axis pointing East
        # - z-axis pointing Up (towards zenith)
        # However, Azimuth is measured East of North, making it a left-handed system
        elat = lat.to_value(u.radian)
        # AltAz frame is left handed
        minus_x = np.eye(3)
        minus_x[0][0] = -1.0
        mat = (minus_x
               @ rotation_matrix(PIOVER2 - elat, 'y', unit=u.radian)
               @ rotation_matrix(elong, 'z', unit=u.radian))

    else:
        # Form ITRS to HADec matrix
        # The HADec frame has:
        # - x-axis pointing to the meridian
        # - y-axis pointing West (making it left-handed)
        # - z-axis pointing to the celestial pole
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
    Convert ITRS coordinates to observed coordinates (AltAz or HADec).

    This transformation stays within the ITRS, treating ITRS positions as
    time-invariant and tied to the rotating Earth. The output frame's obstime
    is adopted without modifying the ITRS coordinates, avoiding the problematic
    ITRS->ITRS transformation that references coordinates to the SSB.

    Parameters
    ----------
    itrs_coo : ITRS
        Input ITRS coordinate.
    observed_frame : AltAz or HADec
        Target observed frame with location and obstime information.

    Returns
    -------
    observed_coo : AltAz or HADec
        Coordinates in the target observed frame.

    Notes
    -----
    This approach is particularly suitable for observing nearby objects like
    satellites, aircraft, or terrestrial objects, where the topocentric
    correction is important but aberration from Earth's orbital motion is
    negligible compared to the geocentric-to-topocentric aberration.

    The key insight is that for nearby objects, the ITRS coordinates should
    remain tied to the rotating Earth rather than being transformed through
    inertial frames, which would introduce spurious offsets due to Earth's
    orbital motion.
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
    Convert observed coordinates (AltAz or HADec) to ITRS coordinates.

    This transformation stays within the ITRS, treating ITRS positions as
    time-invariant and tied to the rotating Earth. The output ITRS frame's
    obstime is adopted without time-based position corrections.

    Parameters
    ----------
    observed_coo : AltAz or HADec
        Input observed coordinate.
    itrs_frame : ITRS
        Target ITRS frame.

    Returns
    -------
    itrs_coo : ITRS
        Coordinates in the ITRS frame.

    Notes
    -----
    This is the inverse of `itrs_to_observed`, providing a direct path from
    observed frames back to ITRS without going through inertial frames. See
    `itrs_to_observed` for more details on the approach.
    """
    # Form the topocentric ITRS position
    topocentric_itrs_repr = observed_coo.cartesian.transform(matrix_transpose(
                            itrs_to_observed_mat(observed_coo)))
    # Form the geocentric ITRS position
    rep = topocentric_itrs_repr + observed_coo.location.get_itrs().cartesian
    return itrs_frame.realize_frame(rep)
