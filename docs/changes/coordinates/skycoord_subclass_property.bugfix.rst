Fixed misleading ``AttributeError`` messages when accessing properties on
``SkyCoord`` subclasses. When a property tried to access a non-existent
attribute, the error now correctly identifies the missing attribute rather
than incorrectly reporting that the property itself doesn't exist.
