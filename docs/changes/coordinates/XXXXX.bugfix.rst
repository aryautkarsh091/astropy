Fixed misleading ``AttributeError`` messages in ``SkyCoord`` subclasses. When a
property in a subclass raised an ``AttributeError`` internally, the error message
now correctly identifies the actual missing attribute instead of incorrectly
claiming the property itself doesn't exist.
