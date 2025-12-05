#!/usr/bin/env python
"""Test script to reproduce the nested CompoundModel separability bug."""

from astropy.modeling import models as m
from astropy.modeling.separable import separability_matrix

# Create the nested compound model
cm = m.Linear1D(10) & m.Linear1D(5)

print("Simple compound model (cm = Linear1D & Linear1D):")
print("Separability matrix:")
print(separability_matrix(cm))
print()

# More complex model
print("Pix2Sky_TAN & Linear1D & Linear1D (not nested):")
result1 = separability_matrix(m.Pix2Sky_TAN() & m.Linear1D(10) & m.Linear1D(5))
print(result1)
print()

# Nested compound model
print("Pix2Sky_TAN & cm (nested compound):")
result2 = separability_matrix(m.Pix2Sky_TAN() & cm)
print(result2)
print()

print("EXPECTED:")
print("The nested version should match the non-nested version:")
print(result1)
print()

print("BUG: The last two rows should be diagonal but they're not!")
