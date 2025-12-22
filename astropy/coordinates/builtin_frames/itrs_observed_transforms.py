# Licensed under a 3-clause BSD style license - see LICENSE.rst
"""
Contains the direct transformation functions for ITRS<->observed (AltAz, HADec).

This module provides a direct approach to transforming between ITRS and observed
coordinate frames (AltAz and HADec) that stays entirely within the ITRS frame.
This avoids the complications of geocentric vs topocentric aberration that arise
when transforming through celestial frames like ICRS or CIRS.

The key principle is that ITRS positions are treated as time-invariant and tied
to the rotating Earth reference frame, rather than being referenced to the SSB.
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
    Create the rotation matrix to transform from ITRS to observed frame (AltAz or HADec).

    Parameters
    ----------
    observed_frame : `~astropy.coordinates.AltAz` or `~astropy.coordinates.HADec`
        The observed frame with location information.

    Returns
    -------
    mat : array-like
        Rotation matrix to transform ITRS coordinates to the observed frame.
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

    This transformation stays entirely within the ITRS frame and treats ITRS
    coordinates as time-invariant. The obstime of the output frame is adopted
    from the observed_frame parameter.

    This approach avoids the complications with geocentric vs topocentric
    aberration that arise when transforming through celestial frames.

    Parameters
    ----------
    itrs_coo : `~astropy.coordinates.ITRS`
        Input ITRS coordinates.
    observed_frame : `~astropy.coordinates.AltAz` or `~astropy.coordinates.HADec`
        Target observed frame with location and obstime.

    Returns
    -------
    observed : `~astropy.coordinates.AltAz` or `~astropy.coordinates.HADec`
        Coordinates in the observed frame.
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

    This transformation stays entirely within the ITRS frame and treats ITRS
    coordinates as time-invariant. The obstime of the output frame is adopted
    from the itrs_frame parameter.

    Parameters
    ----------
    observed_coo : `~astropy.coordinates.AltAz` or `~astropy.coordinates.HADec`
        Input observed coordinates.
    itrs_frame : `~astropy.coordinates.ITRS`
        Target ITRS frame with obstime.

    Returns
    -------
    itrs : `~astropy.coordinates.ITRS`
        Coordinates in the ITRS frame.
    """
    # form the Topocentric ITRS position
    topocentric_itrs_repr = observed_coo.cartesian.transform(matrix_transpose(
                            itrs_to_observed_mat(observed_coo)))
    # form the Geocentric ITRS position
    rep = topocentric_itrs_repr + observed_coo.location.get_itrs().cartesian
    return itrs_frame.realize_frame(rep)
