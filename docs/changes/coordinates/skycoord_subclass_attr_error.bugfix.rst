Fixed misleading error messages when accessing properties in subclassed ``SkyCoord``.
When a property in a ``SkyCoord`` subclass tried to access a non-existent attribute,
the error message would incorrectly report that the property itself didn't exist,
rather than the actual missing attribute. This has been fixed so that the error
message now correctly identifies the attribute that couldn't be found.
