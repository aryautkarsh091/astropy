# Licensed under a 3-clause BSD style license - see LICENSE.rst
"""
Contains direct transformation functions for ITRS to/from observed frames (AltAz, HADec).

These transformations stay entirely within the ITRS frame and treat ITRS positions as
time-invariant, which is appropriate for nearby terrestrial objects like satellites,
airplanes, mountains, and buildings. The approach avoids the geocentric vs topocentric
aberration issues that arise when transforming through ICRS/CIRS for nearby objects.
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
    Generate the rotation matrix for transforming from ITRS to an observed frame.

    Parameters
    ----------
    observed_frame : AltAz or HADec
        The target observed frame with location information

    Returns
    -------
    mat : ndarray
        The rotation matrix from ITRS to the observed frame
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
    Convert ITRS coordinates to observed coordinates (AltAz or HADec).

    This transformation stays within the ITRS and treats ITRS positions as
    time-invariant. It makes no sense to do an ITRS->ITRS transform for
    differing obstimes between input and output frames, so the obstime of
    the output frame is simply adopted.

    This approach is appropriate for nearby terrestrial objects where the
    traditional transformation through ICRS/CIRS would incorrectly apply
    geocentric aberration corrections.

    Parameters
    ----------
    itrs_coo : ITRS
        The input ITRS coordinate
    observed_frame : AltAz or HADec
        The target observed frame

    Returns
    -------
    coord : AltAz or HADec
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
    Convert observed coordinates (AltAz or HADec) to ITRS coordinates.

    This transformation stays within the ITRS and is the inverse of
    itrs_to_observed.

    Parameters
    ----------
    observed_coo : AltAz or HADec
        The input observed coordinate
    itrs_frame : ITRS
        The target ITRS frame

    Returns
    -------
    coord : ITRS
        The coordinate in ITRS
    """
    # form the Topocentric ITRS position
    topocentric_itrs_repr = observed_coo.cartesian.transform(
        matrix_transpose(itrs_to_observed_mat(observed_coo)))
    # form the Geocentric ITRS position
    rep = topocentric_itrs_repr + observed_coo.location.get_itrs().cartesian
    return itrs_frame.realize_frame(rep)
