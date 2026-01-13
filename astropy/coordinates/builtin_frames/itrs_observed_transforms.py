# Licensed under a 3-clause BSD style license - see LICENSE.rst
"""
Contains the transformation functions for getting to "observed" systems from ITRS.

This module provides direct transformations between ITRS and observed frames
(AltAz, HADec) that stay entirely within the ITRS frame. This approach is more
intuitive for nearby objects like satellites, airplanes, or terrestrial features
where the geocentric vs. topocentric aberration distinction is problematic.

The key insight is that ITRS coordinates are tied to the rotating Earth, so we
treat them as time-invariant when transforming between frames at the same instant.
This avoids the issue where ITRS->ITRS transforms at different obstimes would
otherwise reference coordinates to the solar system barycenter.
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

    This function creates a rotation matrix to transform from the ITRS
    (International Terrestrial Reference System) to either AltAz or HADec
    observed frames. The transformation accounts for the observer's location
    on the Earth.

    Parameters
    ----------
    observed_frame : AltAz or HADec
        The observed frame to transform to. Must have a location attribute.

    Returns
    -------
    mat : ndarray
        A 3x3 rotation matrix (or array of matrices) for transforming from
        ITRS Cartesian coordinates to the observed frame's Cartesian coordinates.

    Notes
    -----
    For AltAz frames, the returned matrix includes a left-handed coordinate
    system transformation (negating X). For HADec frames, it includes a
    left-handed transformation (negating Y).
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
    Transform ITRS coordinates to observed frame (AltAz or HADec).

    This transformation stays entirely within the ITRS (rotating Earth frame)
    and treats ITRS coordinates as time-invariant. This is the appropriate
    approach for nearby objects (satellites, aircraft, terrestrial features)
    where topocentric corrections are more straightforward than going through
    inertial frames.

    Parameters
    ----------
    itrs_coo : ITRS
        The ITRS coordinate to transform
    observed_frame : AltAz or HADec
        The target observed frame

    Returns
    -------
    observed_coo : AltAz or HADec
        The coordinates in the observed frame

    Notes
    -----
    The obstime of the output frame is adopted from observed_frame. This is
    because ITRS coordinates should be tied to the rotating Earth reference
    frame, not referenced to the solar system barycenter. Trying to transform
    ITRS coordinates at different obstimes would cause them to drift away from
    Earth in its orbit, which is nonsensical for Earth-fixed positions.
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
    Transform observed frame (AltAz or HADec) coordinates to ITRS.

    This transformation stays entirely within the ITRS (rotating Earth frame)
    and treats ITRS coordinates as time-invariant. This is the appropriate
    approach for nearby objects (satellites, aircraft, terrestrial features).

    Parameters
    ----------
    observed_coo : AltAz or HADec
        The observed coordinate to transform
    itrs_frame : ITRS
        The target ITRS frame

    Returns
    -------
    itrs_coo : ITRS
        The coordinates in the ITRS frame

    Notes
    -----
    The obstime of the output frame is adopted from itrs_frame. The input
    observed coordinates are treated as instantaneous observations that get
    converted directly to Earth-fixed ITRS coordinates.
    """
    # form the Topocentric ITRS position
    topocentric_itrs_repr = observed_coo.cartesian.transform(matrix_transpose(
                            itrs_to_observed_mat(observed_coo)))
    # form the Geocentric ITRS position
    rep = topocentric_itrs_repr + observed_coo.location.get_itrs().cartesian
    return itrs_frame.realize_frame(rep)
