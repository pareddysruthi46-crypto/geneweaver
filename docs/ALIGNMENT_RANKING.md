# Alignment Candidate Ranking and Filtering

The alignment ranking module provides deterministic candidate ordering and filtering.

## Ranking criteria

1. Higher weighted alignment score first.
2. Fewer mismatches first when scores are equal.
3. Higher percentage identity next.
4. Earlier target start position breaks remaining ties.

## Filtering criteria

- minimum_score: Minimum required weighted alignment score.
- maximum_mismatches: Maximum allowed mismatch count.

When both are supplied, candidates must satisfy both conditions.
Filtered candidates are returned in ranking order.
