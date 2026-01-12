"""
Test that subclassed SkyCoord gives correct error messages when properties
access non-existent attributes.

This is a regression test for the issue where subclassing SkyCoord and adding
a custom property that tries to access a non-existent attribute would give a
misleading error message saying the property doesn't exist, rather than saying
the attribute accessed within the property doesn't exist.
"""

import pytest

from astropy.coordinates import SkyCoord


def test_subclass_property_attribute_error_message():
    """Test that property errors show the correct attribute name."""

    class CustomCoord(SkyCoord):
        @property
        def prop(self):
            return self.random_attr

    c = CustomCoord('00h42m30s', '+41d12m00s', frame='icrs')

    # Accessing the property should raise AttributeError for 'random_attr',
    # not for 'prop'
    with pytest.raises(AttributeError, match="random_attr"):
        c.prop


def test_subclass_normal_attribute_error_message():
    """Test that normal attribute errors still work correctly."""

    class CustomCoord(SkyCoord):
        @property
        def working_prop(self):
            return 42

    c = CustomCoord('00h42m30s', '+41d12m00s', frame='icrs')

    # Accessing a truly non-existent attribute should raise AttributeError
    # mentioning that attribute
    with pytest.raises(AttributeError, match="nonexistent"):
        c.nonexistent


def test_subclass_working_property():
    """Test that working properties still work correctly."""

    class CustomCoord(SkyCoord):
        @property
        def custom_value(self):
            return self.ra.deg * 2

    c = CustomCoord('00h42m30s', '+41d12m00s', frame='icrs')

    # This should work without any AttributeError
    result = c.custom_value
    assert result == c.ra.deg * 2


def test_subclass_property_accessing_another_property():
    """Test properties that access other properties."""

    class CustomCoord(SkyCoord):
        @property
        def prop1(self):
            return self.ra.deg

        @property
        def prop2(self):
            # This accesses another property
            return self.prop1 * 2

        @property
        def prop3(self):
            # This tries to access a non-existent property
            return self.nonexistent_prop

    c = CustomCoord('00h42m30s', '+41d12m00s', frame='icrs')

    # prop1 and prop2 should work
    assert c.prop1 == c.ra.deg
    assert c.prop2 == c.ra.deg * 2

    # prop3 should raise AttributeError for nonexistent_prop
    with pytest.raises(AttributeError, match="nonexistent_prop"):
        c.prop3


def test_subclass_nested_property_errors():
    """Test nested property attribute errors."""

    class CustomCoord(SkyCoord):
        @property
        def level1(self):
            return self.level2

        @property
        def level2(self):
            return self.nonexistent_attr

    c = CustomCoord('00h42m30s', '+41d12m00s', frame='icrs')

    # Should report error for nonexistent_attr, not level1 or level2
    with pytest.raises(AttributeError, match="nonexistent_attr"):
        c.level1
