Fixed misleading ``AttributeError`` messages when a property in a ``SkyCoord``
subclass tries to access a non-existent attribute. The error message now
correctly identifies the missing attribute rather than incorrectly claiming
the property itself doesn't exist.
