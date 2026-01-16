# Licensed under a 3-clause BSD style license - see LICENSE.rst
"""
Contains direct transformation functions between ITRS and observed frames (AltAz, HADec).

These transformations stay entirely within the ITRS and do not involve aberration
corrections or barycentric/heliocentric transformations. They are suitable for
nearby objects like satellites, aircraft, and terrestrial features.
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

    This matrix performs a purely geometric transformation based on the observer's
    location on Earth, without any corrections for aberration, light deflection,
    or other relativistic effects.

    Parameters
    ----------
    observed_frame : AltAz or HADec
        The observed frame, which must have a defined location attribute.

    Returns
    -------
    mat : numpy.ndarray
        3x3 rotation matrix (or stack of matrices) for transforming from ITRS
        to the observed frame.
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

    This transformation treats ITRS coordinates as time-invariant, which is
    appropriate for terrestrial and near-Earth objects. The transformation
    consists of:

    1. Subtracting the observer's ITRS position to get topocentric ITRS coordinates
    2. Applying a rotation matrix to convert to the observed frame

    No corrections are applied for:
    - Stellar aberration (appropriate for nearby objects)
    - Light deflection (negligible for nearby objects)
    - Parallax due to Earth's motion around the Sun

    Parameters
    ----------
    itrs_coo : ITRS
        The ITRS coordinate to transform.
    observed_frame : AltAz or HADec
        The target observed frame, which must have location and obstime defined.

    Returns
    -------
    observed_coord : AltAz or HADec
        The coordinate in the observed frame.

    Notes
    -----
    The obstime of the output frame is adopted from observed_frame, even if it
    differs from itrs_coo.obstime or is None. This is because ITRS coordinates
    should represent positions fixed to the Earth's surface, and transforming
    between different obstimes using the standard ITRS->ITRS transform would
    incorrectly reference coordinates to the Solar System Barycenter.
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

    This is the inverse of itrs_to_observed, converting from topocentric
    observed coordinates back to geocentric ITRS coordinates. The transformation
    consists of:

    1. Applying the inverse rotation matrix to get topocentric ITRS coordinates
    2. Adding the observer's ITRS position to get geocentric ITRS coordinates

    Parameters
    ----------
    observed_coo : AltAz or HADec
        The observed coordinate to transform, which must have location defined.
    itrs_frame : ITRS
        The target ITRS frame.

    Returns
    -------
    itrs_coord : ITRS
        The coordinate in ITRS frame.

    Notes
    -----
    The obstime of the output frame is adopted from itrs_frame. If itrs_frame
    does not specify an obstime, the default obstime is used.
    """
    # form the Topocentric ITRS position
    topocentric_itrs_repr = observed_coo.cartesian.transform(matrix_transpose(
                            itrs_to_observed_mat(observed_coo)))
    # form the Geocentric ITRS position
    rep = topocentric_itrs_repr + observed_coo.location.get_itrs().cartesian
    return itrs_frame.realize_frame(rep)
