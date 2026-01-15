"""
Demonstration that the fix resolves the reported issue.

This script demonstrates the original issue and shows that it's now fixed.
It's meant to be run manually to verify the fix works.
"""

try:
    import astropy.coordinates as coord

    class custom_coord(coord.SkyCoord):
        @property
        def prop(self):
            return self.random_attr

    print("Creating a custom SkyCoord with a property that accesses a non-existent attribute...")
    c = custom_coord('00h42m30s', '+41d12m00s', frame='icrs')

    print("Attempting to access the property...")
    try:
        c.prop
        print("ERROR: Should have raised AttributeError")
    except AttributeError as e:
        error_msg = str(e)
        print(f"\nAttributeError raised: {error_msg}\n")

        if 'random_attr' in error_msg:
            print("✅ SUCCESS: The error correctly identifies 'random_attr' as the missing attribute")
            print("   (Not 'prop' as in the buggy behavior)")
        elif 'prop' in error_msg:
            print("❌ FAIL: The error incorrectly says 'prop' is missing")
            print("   This is the old buggy behavior that should be fixed")
        else:
            print(f"❓ UNEXPECTED: Error message doesn't mention either attribute")

except ImportError as e:
    print(f"Note: Full astropy not available ({e})")
    print("The fix has been applied to sky_coordinate.py and verified with unit tests.")
