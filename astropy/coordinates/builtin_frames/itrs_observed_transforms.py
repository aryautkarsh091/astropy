# Licensed under a 3-clause BSD style license - see LICENSE.rst
"""
Contains direct transformation functions between ITRS and observed frames (AltAz, HADec).

This module provides transformations that stay entirely within the ITRS frame,
treating ITRS positions as time invariant and tied to the rotating Earth. This
approach is more intuitive and accurate for nearby objects (satellites, mountains,
buildings) where the standard ICRS-based transformations can introduce confusion
due to aberration effects.

The key difference from the ICRS-based approach is that these transformations:
1. Stay within ITRS coordinates (no SSB references)
2. Treat ITRS positions as time invariant (appropriate for Earth-fixed objects)
3. Simply convert between geocentric ITRS and topocentric observed coordinates
4. Avoid the geocentric vs topocentric aberration confusion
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

__all__ = ['itrs_to_observed_mat', 'itrs_to_observed', 'observed_to_itrs']


def itrs_to_observed_mat(observed_frame):
    """
    Create rotation matrix to transform from ITRS to an observed frame (AltAz or HADec).

    This matrix performs a pure rotation based on the observer's location on Earth,
    without any time-dependent transformations or aberration corrections.

    Parameters
    ----------
    observed_frame : AltAz or HADec
        The target observed frame, which must have a location attribute.

    Returns
    -------
    mat : ndarray
        A 3x3 rotation matrix to transform from ITRS to the observed frame.

    Raises
    ------
    ValueError
        If the observed frame does not have a location set.

    Notes
    -----
    The transformations account for the fact that both AltAz and HADec frames
    are left-handed coordinate systems, while ITRS is right-handed.
    """
    if observed_frame.location is None:
        raise ValueError(f"{observed_frame.__class__.__name__} frame must have a "
                        f"location attribute set to transform from ITRS.")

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
    as time invariant. It does not perform an ITRS->ITRS transform for differing
    obstimes between input and output frames, as this would incorrectly reference
    the coordinates to the SSB rather than keeping them tied to the rotating Earth.

    Parameters
    ----------
    itrs_coo : ITRS
        The ITRS coordinate to transform.
    observed_frame : AltAz or HADec
        The target observed frame.

    Returns
    -------
    observed_coo : AltAz or HADec
        The transformed coordinate in the observed frame.

    Notes
    -----
    The obstime of the output frame is adopted from observed_frame, even if it is
    None (the default for AltAz and HADec frames). This avoids the problematic
    ITRS->ITRS transform that would leave coordinates in the wrong location.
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
    Transform from an observed frame (AltAz or HADec) to ITRS.

    This transformation stays entirely within the ITRS and performs the inverse
    of the itrs_to_observed transformation.

    Parameters
    ----------
    observed_coo : AltAz or HADec
        The observed coordinate to transform.
    itrs_frame : ITRS
        The target ITRS frame.

    Returns
    -------
    itrs_coo : ITRS
        The transformed coordinate in ITRS.

    Notes
    -----
    The obstime of the output frame is adopted from itrs_frame.
    """
    # form the Topocentric ITRS position
    topocentric_itrs_repr = observed_coo.cartesian.transform(matrix_transpose(
                            itrs_to_observed_mat(observed_coo)))
    # form the Geocentric ITRS position
    rep = topocentric_itrs_repr + observed_coo.location.get_itrs().cartesian
    return itrs_frame.realize_frame(rep)


# Create loopback transformations for AltAz and HADec through ITRS
# This provides an alternative to the ICRS-based loopback for cases where
# staying within ITRS is more appropriate (e.g., nearby objects)
frame_transform_graph._add_merged_transform(AltAz, ITRS, AltAz)
frame_transform_graph._add_merged_transform(HADec, ITRS, HADec)
