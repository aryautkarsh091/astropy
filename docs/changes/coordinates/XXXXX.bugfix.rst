Fixed misleading ``AttributeError`` messages when subclassed ``SkyCoord`` properties
access non-existent attributes. The error now correctly reports the missing attribute
name instead of the property name.
