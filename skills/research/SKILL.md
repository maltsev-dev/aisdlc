---
name: research
description: Collect the facts about the current system. Runs the agent researcher.
disable-model-invocation: true
argument-hint: "<TASK-ID>"
---

# Research

This phase runs in a clean context. The agent does not know the goal of the feature.

## Purpose

Produce facts about the current system. Produce no opinions about the solution.

## The contract

Read `${CLAUDE_PLUGIN_ROOT}/docs/phase-contract.md`. It holds the task id, the gate, the red gate, and the reply format.

## The contract

Read `${CLAUDE_PLUGIN_ROOT}/docs/phase-contract.md`. It holds the task id, the gate, the red gate, and the reply format.

## Steps

1. Read `00-enrich.md`. Extract the questions about the current system.
2. Write `01-questions.md`. Keep only the questions about the current code.
3. Launch the agent `aisdlc:researcher`. Give it the questions, the domain, and the constraints. Give it no target architecture.
4. Read `02-research.md`. Check that every fact carries a `path:line` link.
5. Run `python ${CLAUDE_PLUGIN_ROOT}/scripts/validate-artifacts.py`. It checks the links.
6. Move the task: `python ${CLAUDE_PLUGIN_ROOT}/scripts/advance-state.py <TASK-ID> design in_progress --actor <name>`.

## Rules

- The researcher must not recommend a solution.
- The live code wins over the wiki. Record the difference as a task.
- The researcher must not copy the degraded patterns of the code. It reports them.
- The artifact holds the facts, the constraints, and the risks.
- Skip the phases that the routing marks as skipped.

## Reply

The contract in `docs/phase-contract.md` holds the format of the reply. The next phase is ``.
