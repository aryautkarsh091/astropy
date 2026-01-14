# Licensed under a 3-clause BSD style license - see LICENSE.rst
"""
Contains the transformation functions for getting to "observed" systems from ITRS.

This module provides direct transformations between ITRS and the observed coordinate
systems (AltAz and HADec) that stay entirely within the ITRS frame. These transformations
are particularly useful for nearby objects (satellites, airplanes, mountains, etc.) where
the geocentric vs topocentric aberration issues that plague the ICRS->observed path are
problematic.

Key features of this approach:
1. Stays entirely within ITRS - no aberration corrections
2. Treats ITRS positions as time invariant (which they are, being tied to Earth)
3. Simple rotation matrices based on observer location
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
    Create the transformation matrix from ITRS to an observed frame (AltAz or HADec).

    This matrix converts geocentric ITRS coordinates to topocentric observed coordinates
    based solely on the observer's location on Earth.

    Parameters
    ----------
    observed_frame : AltAz or HADec
        The target observed frame, which must have a location attribute

    Returns
    -------
    mat : ndarray
        Transformation matrix from ITRS to the observed frame
    """
    lon, lat, height = observed_frame.location.to_geodetic('WGS84')
    elong = lon.to_value(u.radian)

    if isinstance(observed_frame, AltAz):
        # form ITRS to AltAz matrix
        elat = lat.to_value(u.radian)
        # AltAz frame is left handed
        minus_x = np.eye(3)
        minus_x[0][0] = -1.0
        mat = (minus_x
               @ rotation_matrix(PIOVER2 - elat, 'y', unit=u.radian)
               @ rotation_matrix(elong, 'z', unit=u.radian))

    else:
        # form ITRS to HADec matrix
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
    Transform ITRS coordinates to observed coordinates (AltAz or HADec).

    This transformation stays entirely within the ITRS and treats ITRS coordinates
    as time invariant. It makes no sense to synchronize obstimes here, as doing an
    ITRS->ITRS transform for differing obstimes would incorrectly reference the
    ITRS coordinates to the SSB rather than keeping them tied to the rotating Earth.

    Instead, the obstime of the output frame is simply adopted, and the transformation
    is a simple rotation based on the observer's location.

    Parameters
    ----------
    itrs_coo : ITRS
        The input ITRS coordinate
    observed_frame : AltAz or HADec
        The target observed frame

    Returns
    -------
    observed : AltAz or HADec
        The coordinate in the observed frame
    """
    # Trying to synchronize the obstimes here makes no sense. In fact,
    # it's a real gotcha as doing an ITRS->ITRS transform references
    # ITRS coordinates, which should be tied to the Earth, to the SSB.
    # Instead, we treat ITRS coordinates as time invariant here.

    # form the Topocentric ITRS position
    topocentric_itrs_repr = (itrs_coo.cartesian
                             - observed_frame.location.get_itrs().cartesian)
    rep = topocentric_itrs_repr.transform(itrs_to_observed_mat(observed_frame))
    return observed_frame.realize_frame(rep)


@frame_transform_graph.transform(FunctionTransformWithFiniteDifference, AltAz, ITRS)
@frame_transform_graph.transform(FunctionTransformWithFiniteDifference, HADec, ITRS)
def observed_to_itrs(observed_coo, itrs_frame):
    """
    Transform observed coordinates (AltAz or HADec) to ITRS coordinates.

    This is the inverse of itrs_to_observed, converting topocentric observed
    coordinates back to geocentric ITRS coordinates.

    Parameters
    ----------
    observed_coo : AltAz or HADec
        The input observed coordinate
    itrs_frame : ITRS
        The target ITRS frame

    Returns
    -------
    itrs : ITRS
        The coordinate in the ITRS frame
    """
    # form the Topocentric ITRS position
    topocentric_itrs_repr = observed_coo.cartesian.transform(
        matrix_transpose(itrs_to_observed_mat(observed_coo)))

    # form the Geocentric ITRS position
    rep = topocentric_itrs_repr + observed_coo.location.get_itrs().cartesian
    return itrs_frame.realize_frame(rep)
