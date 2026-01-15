"""
Tests for SkyCoord subclasses with properties that access non-existent attributes.

This tests the fix for the issue where accessing a property on a SkyCoord subclass
that tries to access a non-existent attribute would give a misleading error message
saying the property doesn't exist, rather than the actual missing attribute.
"""
import pytest
from astropy.coordinates import SkyCoord


class CustomCoord(SkyCoord):
    """A SkyCoord subclass with a property that accesses a non-existent attribute."""

    @property
    def prop(self):
        """Property that tries to access a non-existent attribute."""
        return self.random_attr


def test_subclass_property_attribute_error():
    """
    Test that when a property on a SkyCoord subclass raises AttributeError,
    the error message correctly identifies the missing attribute (random_attr),
    not the property name (prop).
    """
    c = CustomCoord('00h42m30s', '+41d12m00s', frame='icrs')

    with pytest.raises(AttributeError, match="random_attr"):
        # This should raise AttributeError about 'random_attr' not existing,
        # not about 'prop' not existing
        c.prop


def test_subclass_property_works():
    """
    Test that properties on SkyCoord subclasses work correctly when they
    access existing attributes.
    """
    class CustomCoordWithValidProperty(SkyCoord):
        @property
        def ra_in_hours(self):
            return self.ra.hour

    c = CustomCoordWithValidProperty('00h42m30s', '+41d12m00s', frame='icrs')
    # This should work fine
    assert c.ra_in_hours == pytest.approx(0.708333, abs=1e-5)


def test_actual_missing_property():
    """
    Test that accessing a truly non-existent attribute still gives the right error.
    """
    c = SkyCoord('00h42m30s', '+41d12m00s', frame='icrs')

    with pytest.raises(AttributeError, match="nonexistent"):
        c.nonexistent
