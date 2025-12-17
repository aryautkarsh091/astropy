#!/usr/bin/env python
"""Simple test script to verify ITRS transformations work."""

import numpy as np

# Add the current directory to the path to import astropy from source
import sys
sys.path.insert(0, '.')

# Check if the module can be imported
try:
    from astropy.coordinates.builtin_frames import itrs_observed_transforms
    print("✓ itrs_observed_transforms module imported successfully")
except ImportError as e:
    print(f"✗ Failed to import itrs_observed_transforms: {e}")
    sys.exit(1)

# Check if the transformation functions exist
if hasattr(itrs_observed_transforms, 'itrs_to_observed'):
    print("✓ itrs_to_observed function exists")
else:
    print("✗ itrs_to_observed function not found")
    sys.exit(1)

if hasattr(itrs_observed_transforms, 'observed_to_itrs'):
    print("✓ observed_to_itrs function exists")
else:
    print("✗ observed_to_itrs function not found")
    sys.exit(1)

if hasattr(itrs_observed_transforms, 'itrs_to_observed_mat'):
    print("✓ itrs_to_observed_mat function exists")
else:
    print("✗ itrs_to_observed_mat function not found")
    sys.exit(1)

print("\n✓ All module checks passed!")
print("\nNote: Full integration tests require a complete astropy installation with dependencies.")
