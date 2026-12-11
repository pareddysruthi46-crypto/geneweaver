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

## Public Alignment API and Usage

GeneWeaver exposes supported interfaces from the alignment package.

### Single-target matching

```python
from alignment import match_guide_to_target

result = match_guide_to_target(guide_sequence="ACGT", target_sequence="TTACGTAA", target_id="target-1")
print(result.aligned_guide, result.aligned_target)
print(result.alignment_score, result.score)
print(result.start_position, result.end_position, result.summary)
```

### Multi-target matching

```python
from alignment import match_guide_to_targets

results = match_guide_to_targets(guide_sequence="ACGT", target_sequences=["TTACGTAA","ACGTGGGG"], target_ids=["target-1","target-2"])
for result in results:
    print(result.target_id, result.alignment_score, result.score)
```

### FASTA usage

```python
from alignment import read_fasta, parse_fasta

records = read_fasta("targets.fasta")
for record in records:
    print(record.record_id, record.description, record.sequence)
records_from_text = parse_fasta(">guide-1 example guide\nACGT\n")
```

`read_fasta()` supports `.fasta`, `.fa`, and `.fna`. `parse_fasta()` returns `FastaRecord` objects.

The package also exports alignment models, sequence validation and preprocessing helpers, and candidate ranking/filtering functions.
