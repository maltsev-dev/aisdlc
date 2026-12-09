---
name: research
description: Collect the facts about the current system. Runs the agent researcher.
argument-hint: "<TASK-ID>"
---

# Research

This phase runs in a clean context. The agent does not know the goal of the feature.

## Purpose

Produce facts about the current system. Produce no opinions about the solution.

## The contract

Read `${CLAUDE_PLUGIN_ROOT}/docs/phase-contract.md`. It holds the task id, the gate, the red gate, and the reply format.

## Steps

1. Read `00-context.md` when the phase `enrich` ran. The file holds the description of the user. Read `00-enrich.md` when the phase `enrich` ran. Extract the questions about the current system. The contract holds the rule of the skipped phases.
2. Write `aisdlc/docs/tasks/<TASK-ID>/01-questions.md`. Keep only the questions about the current code. Write the file from scratch. The file holds no marker of the template.
3. Launch the agent `aisdlc:researcher`. Give it the questions, the domain, and the constraints. Give it the path `aisdlc/docs/tasks/<TASK-ID>/02-research.md`. Give it no target architecture. The agent holds the four stages and the rules of the exploration. It holds the sections of the report in its own instructions.
4. Read `02-research.md`. Check that every fact carries a `path:line` link. Check that every section of the contract holds a result.
5. Run `python ${CLAUDE_PLUGIN_ROOT}/scripts/validate-artifacts.py`. It checks the links. Fix every error that names the artifact of the phase.
6. Close the phase: `python ${CLAUDE_PLUGIN_ROOT}/scripts/advance-state.py <TASK-ID> research completed --actor <name> --arm-next`. The flag arms the next phase.
7. Start the next phase: run `python ${CLAUDE_PLUGIN_ROOT}/scripts/reply.py <TASK-ID>` and read the line `Next`. The line holds the command of the next phase of the routing. Call the tool `Skill` with that command. Stop when the line holds no phase. The routing ends at the phase `research` for the type `spike`.

## The artifact

The artifact `01-questions.md` holds the section `## Questions`.

The artifact `02-research.md` holds these sections: `## Executive summary`, `## Repository map`, `## Conventions`, `## End-to-end trace`, `## Facts`, `## Constraints`, `## Risks`.

## Rules

- The researcher must not recommend a solution.
- The live code wins over the wiki. Record the difference as a task.
- The researcher must not copy the degraded patterns of the code. It reports them.
- The artifact holds the sections of the contract.
- The phase starts the next phase of the routing by itself. The routing leaves out the phases that the task does not need.
- Skip the phases that the routing marks as skipped.

## Reply

The contract in `docs/phase-contract.md` holds the format of the reply. Run `python ${CLAUDE_PLUGIN_ROOT}/scripts/reply.py <TASK-ID>` and paste the two lines of the output.
