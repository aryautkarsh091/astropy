# Licensed under a 3-clause BSD style license - see LICENSE.rst
"""
Contains the transformation functions for direct ITRS<->Observed transformations.

This approach stays entirely within the ITRS frame and merely converts between
ITRS, AltAz, and HADec coordinates. It treats ITRS positions as time invariant,
which is appropriate for nearby objects like satellites, aircraft, and ground-based
features. This avoids the problematic behavior where ITRS->ITRS transforms for
different obstimes reference coordinates to the Solar System Barycenter (SSB)
rather than the rotating Earth.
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
    to an observed frame (AltAz or HADec).

    Parameters
    ----------
    observed_frame : AltAz or HADec
        The target observed frame with location information.

    Returns
    -------
    mat : ndarray
        Rotation matrix to transform from topocentric ITRS to the observed frame.
    """
    lon, lat, height = observed_frame.location.to_geodetic('WGS84')
    elong = lon.to_value(u.radian)
    elat = lat.to_value(u.radian)

    if isinstance(observed_frame, AltAz):
        # Form ITRS (ECEF) to AltAz matrix
        # AltAz has azimuth (lon) East of North and altitude (lat) above horizon
        #
        # The transformation is based on the ECEF to ENU (East-North-Up) transformation,
        # but rearranged for AltAz coordinates.
        #
        # Standard ECEF to ENU (East-North-Up) is:
        #   [  -sin(lon),                cos(lon),               0        ]
        #   [  -sin(lat)*cos(lon),      -sin(lat)*sin(lon),     cos(lat) ]
        #   [   cos(lat)*cos(lon),       cos(lat)*sin(lon),     sin(lat) ]
        #
        # For AltAz, we want the frame to be:
        #   x: -North (negated for left-handed, so azimuth is East of North)
        #   y: East
        #   z: Up
        #
        # This means we rearrange ENU [East, North, Up] to [-North, East, Up]

        sin_lon = np.sin(elong)
        cos_lon = np.cos(elong)
        sin_lat = np.sin(elat)
        cos_lat = np.cos(elat)

        mat = np.array([
            [sin_lat * cos_lon,  sin_lat * sin_lon, -cos_lat],
            [-sin_lon,           cos_lon,            0       ],
            [cos_lat * cos_lon,  cos_lat * sin_lon,  sin_lat]
        ])

    else:
        # Form ITRS to HADec matrix
        # HADec has hour angle (lon) and declination (lat)
        # Hour angle is the angle measured westward from the meridian
        #
        # For HADec, we align with the celestial frame:
        # 1. Rotate by longitude (around z-axis) to align with local meridian
        # 2. Negate y to get hour angle increasing westward (left-handed frame)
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

    This transformation treats ITRS coordinates as time invariant and tied to the
    rotating Earth. The obstime of the output frame is adopted (even if it's None).
    This avoids the problematic behavior of ITRS->ITRS transforms that reference
    coordinates to the Solar System Barycenter.

    This is particularly useful for observing nearby objects (satellites, aircraft,
    ground features) where geocentric vs topocentric aberration differences are
    significant.

    Parameters
    ----------
    itrs_coo : ITRS
        Input ITRS coordinate.
    observed_frame : AltAz or HADec
        Target observed frame with location information.

    Returns
    -------
    observed_coo : AltAz or HADec
        Coordinate in the observed frame.

    Notes
    -----
    Refraction corrections are not applied by this transformation. If the
    observed_frame has non-zero pressure, the coordinates will still be
    "unrefracted" topocentric coordinates. Users who need refraction should
    apply corrections separately or use the ICRS->Observed transformation
    which includes refraction effects when pressure is non-zero.
    """
    # Form the topocentric ITRS position
    # Subtract the observer location to get position relative to observer
    topocentric_itrs_repr = (itrs_coo.cartesian
                             - observed_frame.location.get_itrs().cartesian)

    # Transform to the observed frame coordinate system
    rep = topocentric_itrs_repr.transform(itrs_to_observed_mat(observed_frame))

    return observed_frame.realize_frame(rep)


@frame_transform_graph.transform(FunctionTransformWithFiniteDifference, AltAz, ITRS)
@frame_transform_graph.transform(FunctionTransformWithFiniteDifference, HADec, ITRS)
def observed_to_itrs(observed_coo, itrs_frame):
    """
    Convert an observed frame coordinate (AltAz or HADec) to ITRS.

    This transformation treats ITRS coordinates as time invariant and tied to the
    rotating Earth. The obstime of the output ITRS frame is adopted.

    Parameters
    ----------
    observed_coo : AltAz or HADec
        Input observed coordinate.
    itrs_frame : ITRS
        Target ITRS frame.

    Returns
    -------
    itrs_coo : ITRS
        Coordinate in ITRS frame.

    Notes
    -----
    If the input observed coordinate includes refraction effects (non-zero
    pressure), those effects will be preserved in the transformation. This
    transformation does not remove refraction.
    """
    # Form the topocentric ITRS position by inverting the rotation
    topocentric_itrs_repr = observed_coo.cartesian.transform(
        matrix_transpose(itrs_to_observed_mat(observed_coo)))

    # Form the geocentric ITRS position by adding observer location
    rep = topocentric_itrs_repr + observed_coo.location.get_itrs().cartesian

    return itrs_frame.realize_frame(rep)
