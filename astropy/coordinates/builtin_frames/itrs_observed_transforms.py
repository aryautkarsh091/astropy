# Licensed under a 3-clause BSD style license - see LICENSE.rst
"""
Contains the transformation functions for getting to "observed" systems from ITRS.

This module provides direct transformations between ITRS and observed coordinate
systems (AltAz and HADec) that stay entirely within the ITRS frame. This approach
treats ITRS positions as time-invariant, which is appropriate for Earth-fixed
objects like satellites, mountains, and buildings.

The key insight is that for nearby objects fixed to the Earth's surface, it makes
no sense to transform ITRS coordinates through time-varying celestial frames.
Instead, we perform a simple geometric transformation from the Earth-fixed ITRS
frame to the topocentric observed frames.
"""

import numpy as np

from astropy import units as u
from astropy.coordinates.matrix_utilities import rotation_matrix, matrix_transpose
from astropy.coordinates.baseframe import frame_transform_graph
from astropy.coordinates.transformations import FunctionTransformWithFiniteDifference
from astropy.coordinates.representation import (CartesianRepresentation,
                                                SphericalRepresentation,
                                                UnitSphericalRepresentation)

from .altaz import AltAz
from .hadec import HADec
from .itrs import ITRS
from .utils import PIOVER2


def itrs_to_observed_mat(observed_frame):
    """
    Compute the transformation matrix from ITRS to an observed frame.

    This computes a rotation matrix that transforms from the geocentric ITRS
    frame to a topocentric observed frame (AltAz or HADec) at the observer's
    location. The transformation accounts for the observer's geodetic latitude
    and longitude.

    Parameters
    ----------
    observed_frame : AltAz or HADec
        The target observed frame with location attribute set.

    Returns
    -------
    mat : ndarray
        3x3 rotation matrix (or stack of matrices) for the transformation.
    """
    lon, lat, height = observed_frame.location.to_geodetic('WGS84')
    elong = lon.to_value(u.radian)

    if isinstance(observed_frame, AltAz):
        # Form ITRS to AltAz matrix
        elat = lat.to_value(u.radian)
        # AltAz frame is left-handed (azimuth increases clockwise from North)
        # The transformation is:
        # 1. Rotate about Z-axis by longitude to align with local meridian
        # 2. Rotate about Y-axis to align with local vertical (colatitude)
        # 3. Flip X-axis to get left-handed system
        minus_x = np.eye(3)
        minus_x[0][0] = -1.0
        mat = (minus_x
               @ rotation_matrix(PIOVER2 - elat, 'y', unit=u.radian)
               @ rotation_matrix(elong, 'z', unit=u.radian))

    else:
        # Form ITRS to HADec matrix
        # HADec frame is left-handed (hour angle increases westward)
        # The transformation is:
        # 1. Rotate about Z-axis by longitude to align with local meridian
        # 2. Flip Y-axis to get left-handed system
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
    appropriate for objects fixed to or near the Earth's surface. The obstime
    of the output frame is adopted without modifying the ITRS position.

    This is the recommended approach for observing satellites, aircraft, or
    other nearby objects, as it avoids the confusing behavior of ITRS-ITRS
    transforms that reference coordinates to the solar system barycenter.

    Parameters
    ----------
    itrs_coo : ITRS
        Input ITRS coordinate
    observed_frame : AltAz or HADec
        Target observed frame

    Returns
    -------
    observed_coo : AltAz or HADec
        Coordinate in the observed frame
    """
    # CRITICAL: We treat ITRS coordinates as time-invariant here.
    # Trying to synchronize obstimes via an ITRS->ITRS transform would
    # reference the ITRS position to the SSB, potentially leaving nearby
    # objects millions of kilometers from their intended Earth-fixed location.

    # Check if we have distance information
    is_unitspherical = (isinstance(itrs_coo.data, UnitSphericalRepresentation) or
                        itrs_coo.cartesian.x.unit == u.one)

    # Form the topocentric ITRS position vector
    topocentric_itrs_repr = (itrs_coo.cartesian
                             - observed_frame.location.get_itrs().cartesian)

    # Transform to observed frame using rotation matrix
    mat = itrs_to_observed_mat(observed_frame)
    obs_repr = topocentric_itrs_repr.transform(mat)

    # Convert to appropriate representation
    if is_unitspherical:
        obs_repr = obs_repr.represent_as(UnitSphericalRepresentation)
    else:
        obs_repr = obs_repr.represent_as(SphericalRepresentation)

    return observed_frame.realize_frame(obs_repr)


@frame_transform_graph.transform(FunctionTransformWithFiniteDifference, AltAz, ITRS)
@frame_transform_graph.transform(FunctionTransformWithFiniteDifference, HADec, ITRS)
def observed_to_itrs(observed_coo, itrs_frame):
    """
    Transform observed coordinates (AltAz or HADec) to ITRS coordinates.

    This transformation converts topocentric observed coordinates to geocentric
    ITRS coordinates. The obstime of the input observed frame is preserved in
    the output ITRS frame.

    Parameters
    ----------
    observed_coo : AltAz or HADec
        Input observed coordinate
    itrs_frame : ITRS
        Target ITRS frame

    Returns
    -------
    itrs_coo : ITRS
        Coordinate in ITRS frame
    """
    # Check if we have distance information
    is_unitspherical = (isinstance(observed_coo.data, UnitSphericalRepresentation) or
                        observed_coo.cartesian.x.unit == u.one)

    # Get the Cartesian representation in the observed frame
    if is_unitspherical:
        # For unit spherical, we need to create a Cartesian with unit distance
        obs_spherical = observed_coo.represent_as(SphericalRepresentation)
        obs_cartesian = CartesianRepresentation(
            x=obs_spherical.lon.cos() * obs_spherical.lat.cos(),
            y=obs_spherical.lon.sin() * obs_spherical.lat.cos(),
            z=obs_spherical.lat.sin()
        )
    else:
        obs_cartesian = observed_coo.cartesian

    # Transform to topocentric ITRS using inverse rotation matrix
    mat = itrs_to_observed_mat(observed_coo)
    topocentric_itrs_repr = obs_cartesian.transform(matrix_transpose(mat))

    # Form the geocentric ITRS position by adding observer location
    geocentric_itrs_repr = (topocentric_itrs_repr
                            + observed_coo.location.get_itrs().cartesian)

    # Convert to appropriate representation
    if is_unitspherical:
        geocentric_itrs_repr = geocentric_itrs_repr.represent_as(UnitSphericalRepresentation)
    else:
        geocentric_itrs_repr = geocentric_itrs_repr.represent_as(CartesianRepresentation)

    # Create ITRS coordinate with obstime from the observed frame
    # We adopt the observed frame's obstime rather than using itrs_frame's obstime
    itrs_with_obstime = ITRS(geocentric_itrs_repr, obstime=observed_coo.obstime)

    # If the target frame has a different obstime, the coordinate will be transformed
    # However, for ITRS-ITRS transforms at different times, this is usually not desired
    # for Earth-fixed objects. Users should be aware of this behavior.
    if itrs_frame.obstime is None:
        # If target frame has no obstime specified, use the one from observed frame
        return itrs_with_obstime
    else:
        # If target frame has a specific obstime, transform to it
        # (though this is rarely desired for Earth-fixed objects)
        return itrs_with_obstime.transform_to(itrs_frame)


# Create loopback transformations through ITRS
# These allow transformations like AltAz -> AltAz and HADec -> HADec
# to go through ITRS rather than through ICRS
frame_transform_graph._add_merged_transform(AltAz, ITRS, AltAz)
frame_transform_graph._add_merged_transform(HADec, ITRS, HADec)
