---
name: suppression-bounds
description: Preserve numeric intervals and missing values instead of invented counts.
---
# CENSOR-GATE
A source value greater than 99% exposes an interval, not a precise 99.5% or 100%; a dash may denote missing data according to its source codebook. Do not turn absent/suppressed values into zeros. Use the published interval and label uncertainty; consult the specific source codebook.
Fictional example: if population is 20,000 and coverage is greater than 99% up to 100%, modeled unserved count is 0 to less than 200. If coverage is unknown, do not report that interval unless the source supports it.
Source background: WHO/UNICEF JMP data downloads and definitions, https://washdata.org/data/downloads
