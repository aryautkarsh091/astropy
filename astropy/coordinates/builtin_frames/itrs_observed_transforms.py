# Licensed under a 3-clause BSD style license - see LICENSE.rst
"""
Contains the transformation functions for getting to "observed" systems (AltAz, HADec) from ITRS.

This approach stays entirely within ITRS and converts between ITRS, AltAz, and HADec coordinates
by performing topocentric coordinate transformations. Unlike the ICRS->AltAz/HADec transformations,
this approach treats ITRS positions as time-invariant and does not involve aberration corrections.
"""

import numpy as np

from astropy import units as u
from astropy.coordinates.baseframe import frame_transform_graph
from astropy.coordinates.transformations import FunctionTransformWithFiniteDifference
from astropy.coordinates.matrix_utilities import rotation_matrix, matrix_transpose
from astropy.coordinates.representation import CartesianRepresentation

from .altaz import AltAz
from .hadec import HADec
from .itrs import ITRS
from .utils import PIOVER2


def itrs_to_observed_mat(observed_frame):
    """
    Generate the transformation matrix from ITRS to the observed frame (AltAz or HADec).

    This matrix accounts for the rotation from the Earth-fixed ITRS frame to either:
    - AltAz (Altitude-Azimuth): horizontal coordinates
    - HADec (Hour Angle-Declination): equatorial topocentric coordinates

    Parameters
    ----------
    observed_frame : AltAz or HADec
        The target observed frame with location information.

    Returns
    -------
    mat : ndarray
        3x3 transformation matrix from ITRS to the observed frame.
    """
    lon, lat, height = observed_frame.location.to_geodetic('WGS84')
    elong = lon.to_value(u.radian)

    if isinstance(observed_frame, AltAz):
        # Form ITRS to AltAz matrix
        elat = lat.to_value(u.radian)
        # AltAz frame is left handed, so we need to negate the x-axis
        minus_x = np.eye(3)
        minus_x[0][0] = -1.0
        mat = (minus_x
               @ rotation_matrix(PIOVER2 - elat, 'y', unit=u.radian)
               @ rotation_matrix(elong, 'z', unit=u.radian))
    else:
        # Form ITRS to HADec matrix
        # HADec frame is left handed, so we need to negate the y-axis
        minus_y = np.eye(3)
        minus_y[1][1] = -1.0
        mat = (minus_y
               @ rotation_matrix(elong, 'z', unit=u.radian))

    return mat


@frame_transform_graph.transform(FunctionTransformWithFiniteDifference, ITRS, AltAz)
@frame_transform_graph.transform(FunctionTransformWithFiniteDifference, ITRS, HADec)
def itrs_to_observed(itrs_coo, observed_frame):
    """
    Transform from ITRS to observed frame (AltAz or HADec).

    This transformation stays entirely within the ITRS frame and converts topocentric
    ITRS coordinates to AltAz or HADec coordinates.

    ITRS positions are treated as time-invariant. If the input and output frames have
    different obstimes, the output frame's obstime is adopted, as doing an ITRS->ITRS
    transform with different times would reference ITRS coordinates to the Solar System
    Barycenter rather than the rotating ITRF, which is incorrect for nearby objects.

    Parameters
    ----------
    itrs_coo : ITRS
        The coordinate in the ITRS frame.
    observed_frame : AltAz or HADec
        The target observed frame with location and other attributes.

    Returns
    -------
    observed_coo : AltAz or HADec
        The coordinate transformed to the observed frame.
    """
    # Form the topocentric ITRS position by subtracting the observer's location
    topocentric_itrs_repr = (itrs_coo.cartesian
                             - observed_frame.location.get_itrs().cartesian)

    # Transform to the observed frame using the rotation matrix
    rep = topocentric_itrs_repr.transform(itrs_to_observed_mat(observed_frame))

    return observed_frame.realize_frame(rep)


@frame_transform_graph.transform(FunctionTransformWithFiniteDifference, AltAz, ITRS)
@frame_transform_graph.transform(FunctionTransformWithFiniteDifference, HADec, ITRS)
def observed_to_itrs(observed_coo, itrs_frame):
    """
    Transform from observed frame (AltAz or HADec) to ITRS.

    This is the inverse transformation of itrs_to_observed, converting topocentric
    AltAz or HADec coordinates back to geocentric ITRS coordinates.

    Parameters
    ----------
    observed_coo : AltAz or HADec
        The coordinate in the observed frame.
    itrs_frame : ITRS
        The target ITRS frame.

    Returns
    -------
    itrs_coo : ITRS
        The coordinate transformed to the ITRS frame.
    """
    # Transform from the observed frame to topocentric ITRS using the transpose of the matrix
    topocentric_itrs_repr = observed_coo.cartesian.transform(
        matrix_transpose(itrs_to_observed_mat(observed_coo)))

    # Add the observer's location to get the geocentric ITRS position
    rep = topocentric_itrs_repr + observed_coo.location.get_itrs().cartesian

    return itrs_frame.realize_frame(rep)
