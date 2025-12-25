# Licensed under a 3-clause BSD style license - see LICENSE.rst
"""
Contains direct transformation functions for ITRS to "observed" systems (AltAz, HADec).

This module provides a direct approach to ITRS<->Observed transformations that stays
entirely within the ITRS frame. This avoids the complexities of geocentric versus
topocentric aberration that arise when transforming through ICRS or CIRS.

The key insight is that for nearby objects (satellites, airplanes, mountains, etc.),
the ITRS position should be treated as time-invariant and tied to the rotating Earth,
rather than being transformed to the SSB reference frame.
"""
import numpy as np
from astropy import units as u
from astropy.coordinates.matrix_utilities import rotation_matrix, matrix_transpose
from astropy.coordinates.baseframe import frame_transform_graph
from astropy.coordinates.transformations import FunctionTransformWithFiniteDifference
from astropy.coordinates.representation import (CartesianRepresentation,
                                                UnitSphericalRepresentation,
                                                SphericalRepresentation)
from .altaz import AltAz
from .hadec import HADec
from .itrs import ITRS
from .utils import PIOVER2


def itrs_to_observed_mat(observed_frame):
    """
    Create the transformation matrix from ITRS to an observed frame (AltAz or HADec).

    This uses a simple rotation matrix approach based on the observer's geodetic
    coordinates. The transformation is purely geometric and does not include
    atmospheric refraction (which would require additional corrections).

    Parameters
    ----------
    observed_frame : `~astropy.coordinates.AltAz` or `~astropy.coordinates.HADec`
        The target observed frame, which must have a defined location attribute.

    Returns
    -------
    mat : `~numpy.ndarray`
        A 3x3 rotation matrix for transforming ITRS Cartesian coordinates to
        the observed frame.

    Notes
    -----
    The transformation is built from rotation matrices as follows:

    For AltAz:
    1. Rotate by longitude (elong) around z-axis to align x-axis with local meridian
    2. Rotate by (90° - latitude) around y-axis to align z-axis with zenith
    3. Apply left-handed coordinate flip (negate x-axis) for AltAz convention

    For HADec:
    1. Rotate by longitude (elong) around z-axis
    2. Apply left-handed coordinate flip (negate y-axis) for HADec convention
    """
    lon, lat, height = observed_frame.location.to_geodetic('WGS84')
    elong = lon.to_value(u.radian)

    if isinstance(observed_frame, AltAz):
        # form ITRS to AltAz matrix
        elat = lat.to_value(u.radian)
        # AltAz frame is left handed (Az increases clockwise from North)
        # We need to flip the x-axis
        minus_x = np.eye(3)
        minus_x[0][0] = -1.0
        mat = (minus_x
               @ rotation_matrix(PIOVER2 - elat, 'y', unit=u.radian)
               @ rotation_matrix(elong, 'z', unit=u.radian))

    else:
        # form ITRS to HADec matrix
        # HADec frame is left handed (HA increases westward)
        # We need to flip the y-axis
        minus_y = np.eye(3)
        minus_y[1][1] = -1.0
        mat = (minus_y
               @ rotation_matrix(elong, 'z', unit=u.radian))
    return mat


@frame_transform_graph.transform(FunctionTransformWithFiniteDifference, ITRS, AltAz)
@frame_transform_graph.transform(FunctionTransformWithFiniteDifference, ITRS, HADec)
def itrs_to_observed(itrs_coo, observed_frame):
    """
    Convert an ITRS coordinate to an observed frame (AltAz or HADec).

    This transformation treats ITRS coordinates as time-invariant, which is
    appropriate for objects fixed to (or near) the Earth's surface. The obstime
    of the output frame is simply adopted from the observed_frame.

    Key features:
    - No aberration corrections (appropriate for nearby objects)
    - No ITRS->ITRS time transformation (avoids SSB reference issues)
    - Simple geometric transformation based on observer location
    - Optionally includes atmospheric refraction if pressure > 0

    Parameters
    ----------
    itrs_coo : `~astropy.coordinates.ITRS`
        The ITRS coordinate to transform
    observed_frame : `~astropy.coordinates.AltAz` or `~astropy.coordinates.HADec`
        The target observed frame

    Returns
    -------
    observed_coord : `~astropy.coordinates.AltAz` or `~astropy.coordinates.HADec`
        The transformed coordinate in the observed frame

    Notes
    -----
    This transformation is designed for nearby objects where:
    1. Aberration corrections are negligible or inappropriate
    2. The ITRS position should be treated as fixed to the rotating Earth
    3. Simple geometric transformations are sufficient

    For distant astronomical sources, use the standard ICRS->AltAz or CIRS->AltAz
    transformations which include proper aberration corrections.
    """
    # Trying to synchronize the obstimes here makes no sense. In fact,
    # it's a real gotcha as doing an ITRS->ITRS transform references
    # ITRS coordinates, which should be tied to the Earth, to the SSB.
    # Instead, we treat ITRS coordinates as time invariant here.

    # form the Topocentric ITRS position
    topocentric_itrs_repr = (itrs_coo.cartesian
                             - observed_frame.location.get_itrs().cartesian)

    # Apply refraction correction if pressure > 0
    # Note: For now, refraction is not implemented in this direct transformation.
    # If refraction is needed, it can be added here following the approach in
    # icrs_observed_transforms.py using ERFA refraction functions.
    if observed_frame.pressure.value > 0:
        # TODO: Implement refraction correction
        # This would require converting to spherical, applying refraction,
        # and converting back, similar to the ERFA atioq/atoiq approach
        import warnings
        warnings.warn(
            "Atmospheric refraction is not yet implemented for direct ITRS to "
            f"{observed_frame.__class__.__name__} transformations. "
            "The transformation will proceed without refraction corrections. "
            "For refraction-corrected coordinates, transform through CIRS.",
            UserWarning
        )

    rep = topocentric_itrs_repr.transform(itrs_to_observed_mat(observed_frame))
    return observed_frame.realize_frame(rep)


@frame_transform_graph.transform(FunctionTransformWithFiniteDifference, AltAz, ITRS)
@frame_transform_graph.transform(FunctionTransformWithFiniteDifference, HADec, ITRS)
def observed_to_itrs(observed_coo, itrs_frame):
    """
    Convert an observed coordinate (AltAz or HADec) to ITRS.

    This is the inverse of itrs_to_observed and uses the same philosophy:
    treat ITRS coordinates as time-invariant and tied to the rotating Earth.

    Parameters
    ----------
    observed_coo : `~astropy.coordinates.AltAz` or `~astropy.coordinates.HADec`
        The observed coordinate to transform
    itrs_frame : `~astropy.coordinates.ITRS`
        The target ITRS frame

    Returns
    -------
    itrs_coord : `~astropy.coordinates.ITRS`
        The transformed coordinate in the ITRS frame

    Notes
    -----
    If the input observed coordinate includes atmospheric refraction
    (pressure > 0), a warning will be issued as refraction removal is
    not yet implemented in this direct transformation.
    """
    # Warn if refraction is present
    if observed_coo.pressure.value > 0:
        import warnings
        warnings.warn(
            "Atmospheric refraction removal is not yet implemented for direct "
            f"{observed_coo.__class__.__name__} to ITRS transformations. "
            "The transformation will proceed without removing refraction. "
            "For refraction-corrected coordinates, transform through CIRS.",
            UserWarning
        )

    # form the Topocentric ITRS position
    topocentric_itrs_repr = observed_coo.cartesian.transform(matrix_transpose(
                            itrs_to_observed_mat(observed_coo)))
    # form the Geocentric ITRS position
    rep = topocentric_itrs_repr + observed_coo.location.get_itrs().cartesian
    return itrs_frame.realize_frame(rep)


# Note: We do NOT add loopback transformations here because:
# 1. AltAz and HADec already have loopback transformations through ICRS
#    (see icrs_observed_transforms.py)
# 2. Adding additional loopbacks could create transformation ambiguities
# 3. The existing loopbacks are appropriate for astronomical sources
#    while these direct transforms are for nearby objects
