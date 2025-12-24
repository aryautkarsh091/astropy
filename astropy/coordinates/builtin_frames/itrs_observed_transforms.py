# Licensed under a 3-clause BSD style license - see LICENSE.rst
"""
Contains the transformation functions for direct ITRS to Observed transformations.

This module implements direct transformations between ITRS and observed frames
(AltAz and HADec) that stay entirely within the ITRS reference frame. These
transformations are more intuitive for nearby objects like satellites, airplanes,
and terrestrial features, avoiding the complications of geocentric versus
topocentric aberration that arise when transforming through ICRS.

The key principle is that ITRS positions are treated as time-invariant, being
tied to the rotating Earth rather than referenced to the solar system barycenter.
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

    This matrix converts from geocentric ITRS Cartesian coordinates to the
    topocentric observed frame coordinates.

    Parameters
    ----------
    observed_frame : AltAz or HADec
        The observed frame, which must have a location attribute.

    Returns
    -------
    mat : ndarray
        The 3x3 rotation matrix to transform from ITRS to the observed frame.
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
    Transform an ITRS coordinate to an observed frame (AltAz or HADec).

    This transformation stays entirely within the ITRS reference frame,
    simply converting between coordinate representations. The ITRS coordinates
    are treated as time-invariant, tied to the rotating Earth.

    Parameters
    ----------
    itrs_coo : ITRS
        The ITRS coordinate to transform.
    observed_frame : AltAz or HADec
        The target observed frame.

    Returns
    -------
    observed : AltAz or HADec
        The coordinate in the observed frame.

    Notes
    -----
    The obstime of the output frame is adopted from the observed_frame, even if
    it is None. This is because synchronizing obstimes via an ITRS->ITRS transform
    would incorrectly reference ITRS coordinates to the solar system barycenter
    rather than keeping them tied to the rotating Earth.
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
    Transform an observed coordinate (AltAz or HADec) to ITRS.

    This transformation stays entirely within the ITRS reference frame,
    simply converting between coordinate representations.

    Parameters
    ----------
    observed_coo : AltAz or HADec
        The observed coordinate to transform.
    itrs_frame : ITRS
        The target ITRS frame.

    Returns
    -------
    itrs : ITRS
        The coordinate in the ITRS frame.

    Notes
    -----
    The obstime of the output frame is adopted from the itrs_frame.
    """
    # form the Topocentric ITRS position
    topocentric_itrs_repr = observed_coo.cartesian.transform(matrix_transpose(
                            itrs_to_observed_mat(observed_coo)))
    # form the Geocentric ITRS position
    rep = topocentric_itrs_repr + observed_coo.location.get_itrs().cartesian
    return itrs_frame.realize_frame(rep)
