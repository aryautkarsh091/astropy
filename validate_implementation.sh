#!/bin/bash
# Validation script for ITRS to Observed transformations implementation

echo "=========================================="
echo "Validating ITRS to Observed Implementation"
echo "=========================================="
echo ""

# Check if files exist
echo "Checking if all required files exist..."
files=(
    "astropy/coordinates/builtin_frames/itrs_observed_transforms.py"
    "astropy/coordinates/tests/test_itrs_observed_transforms.py"
    "ITRS_OBSERVED_TRANSFORMS_README.md"
    "example_itrs_observed.py"
    "IMPLEMENTATION_SUMMARY.md"
)

all_exist=true
for file in "${files[@]}"; do
    if [ -f "$file" ]; then
        echo "  ✓ $file"
    else
        echo "  ✗ $file (MISSING)"
        all_exist=false
    fi
done
echo ""

# Check Python syntax
echo "Checking Python syntax..."
python_files=(
    "astropy/coordinates/builtin_frames/itrs_observed_transforms.py"
    "astropy/coordinates/tests/test_itrs_observed_transforms.py"
    "example_itrs_observed.py"
)

all_valid=true
for file in "${python_files[@]}"; do
    if python -m py_compile "$file" 2>/dev/null; then
        echo "  ✓ $file"
    else
        echo "  ✗ $file (SYNTAX ERROR)"
        all_valid=false
    fi
done
echo ""

# Check if import was added to __init__.py
echo "Checking if itrs_observed_transforms is imported in __init__.py..."
if grep -q "from . import itrs_observed_transforms" astropy/coordinates/builtin_frames/__init__.py; then
    echo "  ✓ Import found in __init__.py"
else
    echo "  ✗ Import NOT found in __init__.py"
    all_valid=false
fi
echo ""

# Count lines of code
echo "Lines of code:"
for file in "${python_files[@]}"; do
    lines=$(wc -l < "$file")
    echo "  $file: $lines lines"
done
echo ""

# Check for required imports
echo "Checking required imports in transformation module..."
required_imports=(
    "import numpy"
    "from astropy import units"
    "from astropy.coordinates.baseframe import frame_transform_graph"
    "from astropy.coordinates.transformations import FunctionTransformWithFiniteDifference"
    "from astropy.coordinates.matrix_utilities import rotation_matrix, matrix_transpose"
    "from .altaz import AltAz"
    "from .hadec import HADec"
    "from .itrs import ITRS"
    "from .utils import PIOVER2"
)

for import_line in "${required_imports[@]}"; do
    if grep -q "$import_line" astropy/coordinates/builtin_frames/itrs_observed_transforms.py; then
        echo "  ✓ $import_line"
    else
        echo "  ✗ $import_line (MISSING)"
        all_valid=false
    fi
done
echo ""

# Summary
echo "=========================================="
if [ "$all_exist" = true ] && [ "$all_valid" = true ]; then
    echo "✓ All validation checks passed!"
    echo "=========================================="
    exit 0
else
    echo "✗ Some validation checks failed"
    echo "=========================================="
    exit 1
fi
