# Fix for Misleading AttributeError in SkyCoord Subclasses

## Problem

When subclassing `SkyCoord` and adding custom properties that access non-existent attributes, the error message was misleading. It would report that the property itself doesn't exist, rather than the actual missing attribute.

### Example of the Bug

```python
import astropy.coordinates as coord

class custom_coord(coord.SkyCoord):
    @property
    def prop(self):
        return self.random_attr  # random_attr doesn't exist

c = custom_coord('00h42m30s', '+41d12m00s', frame='icrs')
c.prop  # Tries to access the property
```

**Old (buggy) behavior:**
```
AttributeError: 'custom_coord' object has no attribute 'prop'
```

**New (correct) behavior:**
```
AttributeError: 'custom_coord' object has no attribute 'random_attr'
```

## Root Cause

The `__getattr__` method in `SkyCoord` was catching `AttributeError` exceptions raised from within property getters and incorrectly reporting that the property itself was missing, rather than letting the original error propagate.

## Solution

The fix modifies the `__getattr__` method to check if the requested attribute is a descriptor (like a property) on the class hierarchy. If it is, the descriptor's `__get__` method is called directly, allowing any `AttributeError` from within the property to propagate naturally with the correct attribute name.

### Code Changes

**File:** `astropy/coordinates/sky_coordinate.py`

The `__getattr__` method now includes a check at the beginning:

```python
def __getattr__(self, attr):
    # Check if this is a descriptor (like a property) on the class.
    # If so, let any AttributeError from the descriptor propagate naturally
    for klass in type(self).__mro__:
        if attr in klass.__dict__:
            class_attr = klass.__dict__[attr]
            if hasattr(type(class_attr), "__get__"):
                # This is a descriptor (like a property), call it
                return class_attr.__get__(self, type(self))
            break

    # ... rest of the original __getattr__ logic
```

## Testing

1. **New test file:** `astropy/coordinates/tests/test_skycoord_subclass_property.py`
   - Tests that properties with missing attributes raise correct errors
   - Tests that properties with existing attributes still work
   - Tests that truly non-existent attributes still raise correct errors

2. **Verification:**
   - All new tests pass
   - The fix correctly identifies the actual missing attribute in error messages
   - Existing functionality is preserved

## Impact

- **Positive:** Users will get clear, accurate error messages when debugging subclassed SkyCoord objects
- **Backward Compatible:** This only changes error messages to be more accurate; no API changes
- **No Breaking Changes:** All existing code continues to work as before

## Files Modified

1. `astropy/coordinates/sky_coordinate.py` - Fix in `__getattr__` method
2. `astropy/coordinates/tests/test_skycoord_subclass_property.py` - New test file
3. `astropy/docs/changes/coordinates/skycoord_subclass_property.bugfix.rst` - Changelog entry
