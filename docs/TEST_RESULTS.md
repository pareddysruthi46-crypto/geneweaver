# GeneWeaver Test Results

## Initial Test Run

Command:
`python -m unittest discover -s tests -v`

### Results

| Test | Result |
|---|---|
| SequenceInput stores guide and target | PASS |
| AlignmentResult stores sequences | PASS |
| Alignment fields default to None | PASS |

Total tests: 3

Passed: 3

Failed: 0

Status: All initial automated tests passed.

## Pending Tests
- DNA sequence validation
- Empty sequence rejection
- Invalid DNA character rejection
- Alignment algorithm output

## FASTA Parser Test Run

Command:
`python -m unittest discover -s tests -v`

### Results

| Test Area | Result |
|---|---|
| Single FASTA record parsing | PASS |
| Multiple FASTA records | PASS |
| Multiline sequence parsing | PASS |
| Lowercase to uppercase conversion | PASS |
| Invalid DNA characters rejected | PASS |
| Missing FASTA header rejected | PASS |
| Empty sequence rejected | PASS |
| Empty input rejected | PASS |
| FASTA file reading | PASS |

Total tests: 12

Passed: 12

Failed: 0

Status: All automated tests passed.

## Integration Regression Run — 2026-12-08

Command:
`python -m pytest -q`

| Metric | Result |
|---|---:|
| Passed | 227 |
| Failed | 0 |
| Subtests passed | 131 |
| Warnings | 1 |

Status: PASS. Full regression suite passed after integration synchronization.

Warning: AnyIO pytest plugin emits a PytestRemovedIn10Warning because it imports the deprecated `_pytest.python.CallSpec2` alias. This is a dependency deprecation warning, not a test failure.

Defect assessment: No test failures were observed. No new functional defects were identified by this regression run. This does not guarantee absence of defects.
