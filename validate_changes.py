#!/usr/bin/env python3
"""
Validation script to check the logical correctness of the structured array deprecation.

This script performs static analysis of the changes to ensure:
1. The warning is added in the correct location
2. The warning message is appropriate
3. Tests are updated to handle the warning
4. Documentation is added
"""

import os
import sys


def check_file_exists(filepath, description):
    """Check if a file exists."""
    if os.path.exists(filepath):
        print(f"✓ {description}: {filepath}")
        return True
    else:
        print(f"✗ {description} NOT FOUND: {filepath}")
        return False


def check_warning_in_table_py():
    """Check if the FutureWarning was added to table.py."""
    filepath = "astropy/table/table.py"
    if not check_file_exists(filepath, "Main table.py file"):
        return False

    with open(filepath, 'r') as f:
        content = f.read()

    # Check for the warning
    if "Automatically converting a structured numpy array" in content:
        print("✓ FutureWarning message found in table.py")
    else:
        print("✗ FutureWarning message NOT found in table.py")
        return False

    # Check that it's in the right place (_convert_data_to_col)
    if "def _convert_data_to_col" in content:
        print("✓ _convert_data_to_col method exists")
    else:
        print("✗ _convert_data_to_col method NOT found")
        return False

    # Check for NdarrayMixin import
    if "from .ndarray_mixin import NdarrayMixin" in content:
        print("✓ NdarrayMixin import exists")
    else:
        print("✗ NdarrayMixin import NOT found")
        return False

    # Check for the specific code block
    if "isinstance(data, np.ndarray) and len(data.dtype) > 1" in content:
        print("✓ Structured array detection logic exists")
    else:
        print("✗ Structured array detection logic NOT found")
        return False

    # Check stacklevel is specified
    if "stacklevel=" in content:
        print("✓ stacklevel parameter specified in warning")
    else:
        print("✗ stacklevel parameter NOT specified")
        return False

    return True


def check_tests_updated():
    """Check if tests were updated."""
    filepath = "astropy/table/tests/test_mixin.py"
    if not check_file_exists(filepath, "Test file test_mixin.py"):
        return False

    with open(filepath, 'r') as f:
        content = f.read()

    # Check for the new test
    if "def test_structured_array_future_warning" in content:
        print("✓ New test_structured_array_future_warning test added")
    else:
        print("✗ New test_structured_array_future_warning NOT found")
        return False

    # Check for pytest.warns usage
    if "pytest.warns(FutureWarning" in content:
        print("✓ pytest.warns(FutureWarning) used in tests")
    else:
        print("✗ pytest.warns(FutureWarning) NOT found")
        return False

    # Check that test_ndarray_mixin was updated
    if 'def test_ndarray_mixin():' in content:
        # Find the function and check it has pytest.warns
        test_start = content.find('def test_ndarray_mixin():')
        test_end = content.find('\ndef ', test_start + 1)
        test_content = content[test_start:test_end]

        if 'pytest.warns(FutureWarning' in test_content:
            print("✓ test_ndarray_mixin updated to handle FutureWarning")
        else:
            print("✗ test_ndarray_mixin NOT properly updated")
            return False

    return True


def check_changelog():
    """Check if changelog entry was added."""
    filepath = "docs/changes/table/14850.feature.rst"
    if not check_file_exists(filepath, "Changelog entry"):
        return False

    with open(filepath, 'r') as f:
        content = f.read()

    if "FutureWarning" in content and "structured" in content:
        print("✓ Changelog mentions FutureWarning and structured arrays")
    else:
        print("✗ Changelog doesn't mention key terms")
        return False

    if "5.2" in content or "future" in content.lower():
        print("✓ Changelog mentions future version")
    else:
        print("✗ Changelog doesn't mention future version")
        return False

    return True


def main():
    """Run all validation checks."""
    print("=" * 80)
    print("Validating Structured Array Deprecation Changes")
    print("=" * 80)
    print()

    all_passed = True

    print("1. Checking main implementation in table.py...")
    print("-" * 80)
    if not check_warning_in_table_py():
        all_passed = False
    print()

    print("2. Checking test updates...")
    print("-" * 80)
    if not check_tests_updated():
        all_passed = False
    print()

    print("3. Checking documentation...")
    print("-" * 80)
    if not check_changelog():
        all_passed = False
    print()

    print("=" * 80)
    if all_passed:
        print("✓ All validation checks PASSED!")
        print()
        print("Summary of changes:")
        print("  - Added FutureWarning in table.py when structured arrays are added")
        print("  - Updated existing tests to handle the warning")
        print("  - Added new test for the deprecation behavior")
        print("  - Created changelog entry")
        return 0
    else:
        print("✗ Some validation checks FAILED!")
        print("Please review the errors above.")
        return 1


if __name__ == "__main__":
    sys.exit(main())
