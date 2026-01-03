# Licensed under a 3-clause BSD style license - see LICENSE.rst
"""
Contains the direct transformation functions for ITRS<->Observed systems.

This module implements direct transformations between ITRS and observed frames
(AltAz and HADec) that stay within the ITRS reference system. This approach
avoids the complications of geocentric versus topocentric aberration that arise
when transforming through other intermediate frames.

The key insight is that for nearby objects (satellites, buildings, etc.), we
can perform a simple geometric rotation from ITRS to the observer's local
topocentric frame without going through GCRS or CIRS. This treats ITRS
coordinates as time-invariant, which is appropriate since they are tied to
the rotating Earth.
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
    Create the transformation matrix from ITRS to an observed frame.

    This matrix converts from geocentric ITRS coordinates to the local
    topocentric coordinate system (either AltAz or HADec) at the observer's
    location.

    Parameters
    ----------
    observed_frame : AltAz or HADec
        The target observed frame with location information.

    Returns
    -------
    mat : array
        3x3 rotation matrix for transforming ITRS to observed coordinates.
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
    Transform from ITRS to an observed frame (AltAz or HADec).

    This transformation treats ITRS coordinates as time-invariant, which is
    appropriate since they are tied to the rotating Earth. It makes no sense
    to synchronize obstimes here, as doing an ITRS->ITRS transform with
    differing obstimes would incorrectly reference the Earth-fixed coordinates
    to the Solar System Barycenter (SSB).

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
    """
    # Form the topocentric ITRS position by subtracting the observer's location
    topocentric_itrs_repr = (itrs_coo.cartesian
                             - observed_frame.location.get_itrs().cartesian)

    # Transform to the observed frame coordinate system
    rep = topocentric_itrs_repr.transform(itrs_to_observed_mat(observed_frame))

    # The obstime of the output frame is adopted without modification
    return observed_frame.realize_frame(rep)


@frame_transform_graph.transform(FunctionTransformWithFiniteDifference, AltAz, ITRS)
@frame_transform_graph.transform(FunctionTransformWithFiniteDifference, HADec, ITRS)
def observed_to_itrs(observed_coo, itrs_frame):
    """
    Transform from an observed frame (AltAz or HADec) to ITRS.

    This is the inverse of itrs_to_observed, converting local topocentric
    coordinates back to geocentric ITRS coordinates.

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
    """
    # Form the topocentric ITRS position by applying the inverse rotation
    topocentric_itrs_repr = observed_coo.cartesian.transform(
        matrix_transpose(itrs_to_observed_mat(observed_coo)))

    # Form the geocentric ITRS position by adding the observer's location
    rep = topocentric_itrs_repr + observed_coo.location.get_itrs().cartesian

    return itrs_frame.realize_frame(rep)


# Create loopback transformations
# These allow AltAz<->AltAz and HADec<->HADec transformations via ITRS
frame_transform_graph._add_merged_transform(AltAz, ITRS, AltAz)
frame_transform_graph._add_merged_transform(HADec, ITRS, HADec)
