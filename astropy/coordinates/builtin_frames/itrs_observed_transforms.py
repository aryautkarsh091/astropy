# Licensed under a 3-clause BSD style license - see LICENSE.rst
"""
Contains the transformation functions for getting to/from ITRS and observed frames (AltAz, HADec).
These transformations stay entirely within the ITRS frame and perform simple rotations
to convert between ITRS, AltAz, and HADec coordinates without aberration corrections.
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
    Create the rotation matrix to transform from ITRS to an observed frame (AltAz or HADec).

    Parameters
    ----------
    observed_frame : `~astropy.coordinates.AltAz` or `~astropy.coordinates.HADec`
        The observed frame to transform to.

    Returns
    -------
    mat : `~numpy.ndarray`
        The 3x3 rotation matrix for the transformation.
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
    Transform from ITRS to an observed frame (AltAz or HADec).

    This transformation stays entirely within the ITRS and treats ITRS coordinates
    as time-invariant. It merely converts between ITRS, AltAz, and HADec coordinates
    via simple rotations.

    Trying to synchronize the obstimes here makes no sense. In fact, it's a real
    gotcha as doing an ITRS->ITRS transform references ITRS coordinates, which should
    be tied to the Earth, to the SSB. Instead, we treat ITRS coordinates as time
    invariant here and simply adopt the obstime of the output frame.

    Parameters
    ----------
    itrs_coo : `~astropy.coordinates.ITRS`
        The ITRS coordinate to transform from.
    observed_frame : `~astropy.coordinates.AltAz` or `~astropy.coordinates.HADec`
        The observed frame to transform to.

    Returns
    -------
    observed_coo : `~astropy.coordinates.AltAz` or `~astropy.coordinates.HADec`
        The transformed coordinate in the observed frame.
    """
    # form the Topocentric ITRS position
    topocentric_itrs_repr = (itrs_coo.cartesian
                             - observed_frame.location.get_itrs().cartesian)
    rep = topocentric_itrs_repr.transform(itrs_to_observed_mat(observed_frame))
    return observed_frame.realize_frame(rep)


@frame_transform_graph.transform(FunctionTransformWithFiniteDifference, AltAz, ITRS)
@frame_transform_graph.transform(FunctionTransformWithFiniteDifference, HADec, ITRS)
def observed_to_itrs(observed_coo, itrs_frame):
    """
    Transform from an observed frame (AltAz or HADec) to ITRS.

    This transformation stays entirely within the ITRS and treats ITRS coordinates
    as time-invariant. It merely converts between AltAz or HADec coordinates and ITRS
    via simple rotations.

    Parameters
    ----------
    observed_coo : `~astropy.coordinates.AltAz` or `~astropy.coordinates.HADec`
        The observed coordinate to transform from.
    itrs_frame : `~astropy.coordinates.ITRS`
        The ITRS frame to transform to.

    Returns
    -------
    itrs_coo : `~astropy.coordinates.ITRS`
        The transformed coordinate in the ITRS frame.
    """
    # form the Topocentric ITRS position
    topocentric_itrs_repr = observed_coo.cartesian.transform(matrix_transpose(
                            itrs_to_observed_mat(observed_coo)))
    # form the Geocentric ITRS position
    rep = topocentric_itrs_repr + observed_coo.location.get_itrs().cartesian
    return itrs_frame.realize_frame(rep)


# Create loopback transformations through ITRS
frame_transform_graph._add_merged_transform(AltAz, ITRS, AltAz)
frame_transform_graph._add_merged_transform(HADec, ITRS, HADec)
