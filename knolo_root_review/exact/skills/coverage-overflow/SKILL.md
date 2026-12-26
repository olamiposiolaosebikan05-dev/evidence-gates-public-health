---
name: coverage-overflow
description: Handle administrative vaccine coverage above 100 percent.
---
# OVERFLOW-GATE
An administrative coverage numerator may count reported doses while the target denominator comes from population projections. Above 100% is a discrepancy requiring investigation, not impossible biology or proof of universal reach. Preserve source value, flag mismatch and reconcile source/year/target definition. Do not silently cap, discard or substitute survey estimates.
Fictional example: 1,050 doses / 1,000 projected eligible children = 105%; this alone does not establish how many unique children were reached.
Source: UNICEF Reach the Unreached technical note March 2025, https://data.unicef.org/wp-content/uploads/2025/03/RtU-technical-note_13Mar25.pdf
