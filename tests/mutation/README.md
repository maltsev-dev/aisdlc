# The mutation testing

The harness changes one place of the source at a time and runs the checks of
the repository against the change. A change that no check sees is a surviving
mutant. The surviving mutant names a weak place of the coverage.

## The run

```bash
bash tests/mutation/run-mutation.sh
```

The script measures the lines that every check executes. Then it runs the
mutants of the core of the plugin. The script fails when the score of the
mutation sits under the limit.

The pipeline does not run the harness. The run holds 1524 mutants and runs the
checks of the repository 1524 times. The run takes hours. The developer runs
the harness when the coverage of the checks needs a new look.

The variable `JOBS` sets the number of workers. The first argument sets the
folder of the work. The default is a new temporary folder.

## The files

| The file | The role |
|---|---|
| `run.py` | The driver. It copies the repository, applies the mutants, and runs the checks. |
| `mutate.py` | The operators. The script parses the source into a tree and changes one node at a time. |
| `measure_coverage.py` | The lines that every check executes. |
| `trace.py` | The tracer. It runs as the site customization of every process of the checks. |
| `summary.py` | The report of a run. |
| `context.py` | The source around every surviving mutant. |
| `verify_mutant.py` | The check of one mutant by hand. |

## The selection

The harness keeps only the mutants that stand on a covered line. A mutant on a
line that no check runs shows a gap of the coverage. The report of the coverage
names that gap.

The harness gives every mutant the checks that ran its line. A check that
never runs the line of a mutant cannot see the change.

The run holds two passes. The first pass gives every mutant its cheapest
check. The second pass gives every check that ran the line to every mutant
that survived the first pass.

## The report

The report of the run of the 2026-12-09 sits in `docs/audit/2026-12-09-mutation-audit.md`.
