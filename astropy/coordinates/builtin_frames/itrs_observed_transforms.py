# Licensed under a 3-clause BSD style license - see LICENSE.rst
"""
Contains the transformation functions for getting to "observed" systems from ITRS.

This module provides a direct approach to ITRS<->Observed transformations that
stays entirely within the ITRS frame. This is particularly useful for observing
nearby objects (satellites, airplanes, mountains, etc.) where the traditional
approach via CIRS introduces complications with geocentric vs topocentric
aberration.

The key insight is that ITRS positions should be treated as time invariant
and tied to the rotating Earth, rather than being referenced to the Solar
System Barycenter (SSB). This makes the transformations much more intuitive
for terrestrial observers.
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
    Compute the rotation matrix from ITRS to an observed frame (AltAz or HADec).

    This is a purely geometric transformation that depends only on the observer's
    location on Earth. It does not include any time-dependent effects like
    aberration or light deflection, making it suitable for nearby objects.

    Parameters
    ----------
    observed_frame : AltAz or HADec
        The observed frame to transform to, which must have a location attribute.

    Returns
    -------
    mat : ndarray
        The 3x3 rotation matrix for transforming from ITRS to the observed frame.

    Notes
    -----
    For AltAz frames, the transformation accounts for the left-handed nature of
    the AltAz coordinate system by negating the x-axis.

    For HADec frames, the transformation accounts for the left-handed nature of
    the HADec coordinate system by negating the y-axis.
    """
    lon, lat, height = observed_frame.location.to_geodetic('WGS84')
    elong = lon.to_value(u.radian)

    if isinstance(observed_frame, AltAz):
        # Form ITRS to AltAz matrix
        elat = lat.to_value(u.radian)
        # AltAz frame is left handed, so negate x-axis
        minus_x = np.eye(3)
        minus_x[0][0] = -1.0
        mat = (minus_x
               @ rotation_matrix(PIOVER2 - elat, 'y', unit=u.radian)
               @ rotation_matrix(elong, 'z', unit=u.radian))

    else:
        # Form ITRS to HADec matrix
        # HADec frame is left handed, so negate y-axis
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

    This transformation treats ITRS coordinates as time invariant and tied to
    the rotating Earth. The obstime of the output frame is simply adopted,
    even if it ends up being None (the default for AltAz and HADec frames).

    This approach is particularly useful for nearby objects where the traditional
    transformation via CIRS introduces complications with geocentric vs topocentric
    aberration effects.

    Parameters
    ----------
    itrs_coo : ITRS
        The ITRS coordinate to transform.
    observed_frame : AltAz or HADec
        The observed frame to transform to.

    Returns
    -------
    observed : AltAz or HADec
        The coordinates in the observed frame.

    Notes
    -----
    This transformation does NOT synchronize obstimes between the input and output
    frames, because doing an ITRS->ITRS transform for differing obstimes would
    reference ITRS coordinates (which should be tied to the Earth) to the SSB,
    potentially leaving the position millions of kilometers from where it should be.

    This transformation does NOT include refraction corrections. To include
    refraction, set the pressure attribute on the observed frame to a non-zero
    value (currently not implemented in this direct transformation).
    """
    # Form the topocentric ITRS position by subtracting the observer's position
    # We use the observed frame's obstime if available, otherwise use the ITRS obstime
    obs_itrs_time = observed_frame.obstime if observed_frame.obstime is not None else itrs_coo.obstime
    topocentric_itrs_repr = (itrs_coo.cartesian
                             - observed_frame.location.get_itrs(obs_itrs_time).cartesian)

    # Apply the rotation matrix to convert to the observed frame
    rep = topocentric_itrs_repr.transform(itrs_to_observed_mat(observed_frame))

    return observed_frame.realize_frame(rep)


@frame_transform_graph.transform(FunctionTransformWithFiniteDifference, AltAz, ITRS)
@frame_transform_graph.transform(FunctionTransformWithFiniteDifference, HADec, ITRS)
def observed_to_itrs(observed_coo, itrs_frame):
    """
    Transform observed coordinates (AltAz or HADec) to ITRS coordinates.

    This transformation treats ITRS coordinates as time invariant and tied to
    the rotating Earth. It is the inverse of the itrs_to_observed transformation.

    Parameters
    ----------
    observed_coo : AltAz or HADec
        The observed coordinate to transform.
    itrs_frame : ITRS
        The ITRS frame to transform to.

    Returns
    -------
    itrs : ITRS
        The coordinates in the ITRS frame.

    Notes
    -----
    This transformation does NOT synchronize obstimes between the input and output
    frames. The output ITRS coordinate will have the obstime of the itrs_frame.

    This transformation does NOT include refraction corrections. If the input
    observed coordinate includes refraction (pressure != 0), that refraction
    will not be removed (currently not implemented in this direct transformation).
    """
    # Apply the inverse rotation matrix to convert from observed to ITRS topocentric
    topocentric_itrs_repr = observed_coo.cartesian.transform(
        matrix_transpose(itrs_to_observed_mat(observed_coo)))

    # Add the observer's position to get geocentric ITRS coordinates
    # We use the ITRS frame's obstime if available, otherwise use the observed obstime
    obs_itrs_time = itrs_frame.obstime if itrs_frame.obstime is not None else observed_coo.obstime
    rep = topocentric_itrs_repr + observed_coo.location.get_itrs(obs_itrs_time).cartesian

    return itrs_frame.realize_frame(rep)
