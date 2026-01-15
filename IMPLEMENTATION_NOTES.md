# Implementation Notes: SkyCoord AttributeError Fix

## Summary

Fixed a bug in `SkyCoord.__getattr__` where accessing a property on a subclass that raises `AttributeError` would report the wrong attribute name in the error message.

## The Problem

When a subclass of `SkyCoord` has a property that tries to access a non-existent attribute, Python's attribute resolution works as follows:

1. User accesses `obj.prop`
2. Python finds `prop` as a property descriptor on the class
3. The property's `__get__` method executes
4. Inside the property, access to `self.nonexistent_attr` triggers `__getattr__('nonexistent_attr')`
5. `__getattr__` should raise `AttributeError` about `nonexistent_attr`

However, the **old behavior** was that `__getattr__` would raise an error saying `prop` doesn't exist, not `nonexistent_attr`. This happened because `__getattr__` was being called for `nonexistent_attr`, but it couldn't find it anywhere, and so it raised an error - but the call stack made it look like the original attribute access was for `prop`.

## The Solution

The fix adds a check at the beginning of `__getattr__` to detect when we're being asked for an attribute that exists as a descriptor (property, method, etc.) on the class. If it does exist as a descriptor, we invoke it directly and let any exceptions it raises propagate naturally.

This way:
- If a property raises `AttributeError('nonexistent_attr')`, that's what the user sees
- If a truly non-existent attribute is accessed, `__getattr__` still raises the correct error
- All existing functionality is preserved

## Technical Details

### Why check `type(class_attr).__dict__` for `__get__`?

We use `hasattr(type(class_attr), "__get__")` instead of `hasattr(class_attr, "__get__")` because:
- Properties, methods, and other descriptors have `__get__` defined on their *type* (class)
- Not on the instance itself
- This correctly identifies all descriptor protocol implementations

### Why iterate through MRO?

We check `type(self).__mro__` (Method Resolution Order) because:
- Properties can be defined in any parent class
- We need to check all classes in the inheritance chain
- This ensures subclasses work correctly

### Why break after finding a non-descriptor?

If we find the attribute in a class's `__dict__` but it's not a descriptor:
- It's a regular class attribute
- We shouldn't be in `__getattr__` (would have been found by normal attribute lookup)
- This is an edge case, but we handle it safely by breaking

## Testing Strategy

### Unit Tests
Created `test_skycoord_subclass_property.py` with three test cases:
1. Property accessing non-existent attribute → correct error
2. Property accessing existing attribute → works normally
3. Non-existent attribute access → correct error

### Edge Case Testing
Verified the fix handles:
- Properties that raise non-AttributeError exceptions
- Properties that return None
- Chained properties
- Properties with setters
- Class attributes
- All pass correctly

## Files Changed

1. **astropy/coordinates/sky_coordinate.py**
   - Modified `__getattr__` method (added 19 lines)
   - All existing tests continue to pass

2. **astropy/coordinates/tests/test_skycoord_subclass_property.py** (new)
   - Comprehensive test coverage for the fix

3. **docs/changes/coordinates/skycoord_subclass_property.bugfix.rst** (new)
   - Changelog entry for the fix

## Backward Compatibility

✅ **Fully backward compatible**
- No API changes
- Only error messages are improved
- All existing code works exactly as before
- Properties that previously worked still work

## Performance Impact

✅ **Minimal**
- Added check only runs when `__getattr__` is called (rare)
- Check is O(1) or O(n) where n = inheritance depth (typically small)
- No impact on normal attribute access paths
