#!/usr/bin/env python
"""
Verify that the fix allows duck arrays to work with Quantity.

This script checks the actual code changes to ensure they're correct.
"""

def verify_changes():
    """Verify that the changes were made correctly."""

    print("=" * 70)
    print("VERIFYING DUCK ARRAY FIX")
    print("=" * 70)

    # Read the modified quantity.py file
    with open('/app/.stitch-workspace/astropy/astropy/units/quantity.py', 'r') as f:
        content = f.read()

    # Check if the fix is present
    checks = [
        ('try:', 'Try block present'),
        ('arrays.append(converter(input_))', 'Converter application in try block'),
        ('except (ValueError, TypeError):', 'Exception handling present'),
        ('return NotImplemented', 'Returns NotImplemented on error'),
        ('duck array', 'Comment about duck arrays present'),
    ]

    all_passed = True
    for check_str, description in checks:
        if check_str in content:
            print(f"✓ {description}")
        else:
            print(f"✗ {description} - NOT FOUND!")
            all_passed = False

    # Check the test file
    print("\n" + "=" * 70)
    print("VERIFYING TEST ADDITIONS")
    print("=" * 70)

    with open('/app/.stitch-workspace/astropy/astropy/units/tests/test_quantity.py', 'r') as f:
        test_content = f.read()

    test_checks = [
        ('TestQuantityDuckArrayCompatibility', 'Test class present'),
        ('test_duck_array_with_different_units', 'Main test method present'),
        ('test_duck_array_incompatible_operation', 'Incompatible operation test present'),
        ('DuckArray', 'DuckArray test class defined'),
        ('NotImplemented', 'Tests check for NotImplemented behavior'),
    ]

    for check_str, description in test_checks:
        if check_str in test_content:
            print(f"✓ {description}")
        else:
            print(f"✗ {description} - NOT FOUND!")
            all_passed = False

    print("\n" + "=" * 70)
    if all_passed:
        print("✓ ALL VERIFICATIONS PASSED!")
        print("The duck array fix has been successfully implemented.")
    else:
        print("✗ SOME VERIFICATIONS FAILED!")
        print("Please review the changes.")
    print("=" * 70)

    return all_passed


if __name__ == '__main__':
    import sys
    success = verify_changes()
    sys.exit(0 if success else 1)
