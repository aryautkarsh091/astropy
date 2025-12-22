Fixed misleading ``AttributeError`` messages when accessing properties on
subclassed ``SkyCoord`` objects. Previously, when a custom property raised an
``AttributeError`` while accessing a non-existent attribute internally, the
error message would incorrectly state that the property itself doesn't exist.
Now the error correctly identifies the actual missing attribute.
