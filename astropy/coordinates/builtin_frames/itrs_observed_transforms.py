# Licensed under a 3-clause BSD style license - see LICENSE.rst
"""
Contains direct transformation functions between ITRS and observed frames (AltAz, HADec).

This module provides transformations that stay entirely within the ITRS frame,
avoiding the complications of geocentric vs topocentric aberration that arise
when transforming through ICRS/GCRS/CIRS. These transformations are particularly
useful for observing nearby objects like satellites, aircraft, and terrestrial
features.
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
        The target observed frame with a location attribute.

    Returns
    -------
    mat : ndarray
        3x3 rotation matrix for transforming ITRS Cartesian coordinates to
        the observed frame's Cartesian representation.

    Notes
    -----
    This function constructs a rotation matrix based on the observer's geodetic
    longitude and latitude. For AltAz, the resulting frame is left-handed (hence
    the -x reflection). For HADec, the frame is also left-handed (hence the -y
    reflection).
    """
    lon, lat, height = observed_frame.location.to_geodetic('WGS84')
    elong = lon.to_value(u.radian)

    if isinstance(observed_frame, AltAz):
        # Form ITRS to AltAz matrix
        elat = lat.to_value(u.radian)
        # AltAz frame is left-handed
        minus_x = np.eye(3)
        minus_x[0][0] = -1.0
        mat = (minus_x
               @ rotation_matrix(PIOVER2 - elat, 'y', unit=u.radian)
               @ rotation_matrix(elong, 'z', unit=u.radian))
    else:
        # Form ITRS to HADec matrix
        # HADec frame is left-handed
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

    This transformation stays entirely within ITRS and treats ITRS coordinates
    as time-invariant. The output frame adopts the obstime of the observed_frame,
    even if it is None.

    Parameters
    ----------
    itrs_coo : ITRS
        Input ITRS coordinate.
    observed_frame : AltAz or HADec
        Target observed frame.

    Returns
    -------
    observed_coo : AltAz or HADec
        Coordinate in the observed frame.

    Notes
    -----
    This transformation does NOT perform an ITRS->ITRS transform to synchronize
    obstimes. Such a transform would reference ITRS coordinates to the SSB,
    which is inappropriate for nearby objects tied to the Earth. Instead, we
    treat ITRS coordinates as time-invariant and simply adopt the output frame's
    obstime.
    """
    # Form the topocentric ITRS position by subtracting the observer's location
    topocentric_itrs_repr = (itrs_coo.cartesian
                             - observed_frame.location.get_itrs().cartesian)

    # Transform to the observed frame's coordinate system
    rep = topocentric_itrs_repr.transform(itrs_to_observed_mat(observed_frame))

    return observed_frame.realize_frame(rep)


@frame_transform_graph.transform(FunctionTransformWithFiniteDifference, AltAz, ITRS)
@frame_transform_graph.transform(FunctionTransformWithFiniteDifference, HADec, ITRS)
def observed_to_itrs(observed_coo, itrs_frame):
    """
    Transform from an observed frame (AltAz or HADec) to ITRS.

    Parameters
    ----------
    observed_coo : AltAz or HADec
        Input coordinate in an observed frame.
    itrs_frame : ITRS
        Target ITRS frame.

    Returns
    -------
    itrs_coo : ITRS
        Coordinate in ITRS.

    Notes
    -----
    This transformation converts topocentric observed coordinates back to
    geocentric ITRS coordinates. The output adopts the obstime of the itrs_frame.
    """
    # Form the topocentric ITRS position by applying the inverse transformation
    topocentric_itrs_repr = observed_coo.cartesian.transform(
        matrix_transpose(itrs_to_observed_mat(observed_coo))
    )

    # Form the geocentric ITRS position by adding the observer's location
    rep = topocentric_itrs_repr + observed_coo.location.get_itrs().cartesian

    return itrs_frame.realize_frame(rep)


# Add loopback transformations through ITRS
# This allows AltAz<->AltAz and HADec<->HADec transformations via ITRS
frame_transform_graph._add_merged_transform(AltAz, ITRS, AltAz)
frame_transform_graph._add_merged_transform(HADec, ITRS, HADec)
