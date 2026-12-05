# Using the harness to audit an application with an AI agent

ISM is intended to give an AI coding agent a persistent, evidence-bound view of an application: what its
mechanisms promise, where they are implemented, what actually ran, which values reached which consumers,
and which output checks passed. This is useful when taking over rapidly generated or repeatedly modified code.
It is not a command that automatically understands and repairs an arbitrary repository.

## What exists and what you must supply

| Responsibility | Current support |
|---|---|
| Validate reviewed mechanism/data identities and dependencies | `ism.model.Architecture` |
| Bind selected Python source regions and a larger source envelope | `ism.static`, `ism.envelope` |
| Execute calls with artifact-bound keyword arguments | `ism.invocation.Session` |
| Check supplied output predicates and quarantine failed outputs | `ism.conditions.GuardedSession` |
| Define product requirements, semantic decomposition and independent oracles | Agent/developer responsibility |
| Observe browser, database, service or other-language boundaries | Application-specific adapters required |
| Choose hypotheses, edit subject code and orchestrate a repair loop | External agent workflow; not built into ISM |

The published experiments exercise authored fixtures and two selected Python-package workflows. They do not
demonstrate whole-app recovery, browser integration, concurrency correctness or autonomous repair performance.

## 1. Define one behavior before mapping code

Choose a bounded user-visible scenario. Record its input, expected output, applicable conditions, side effects,
and at least one failure case. A button appearing on screen is not evidence that its underlying transaction works.
For a save action, distinguish request validation, persistence and a later independent read. State whether the
scenario covers the backend alone or also covers the UI and network boundaries.

Create a case record containing:

- Scenario identifier, user goal and target source revision.
- Input fixtures, expected outcomes and the source of those expectations.
- Mechanisms and typed data/state/control edges in scope.
- Required observations, projections and explicit exclusions.
- Run directory, timeout/termination conditions, and adapter assumptions.

Do not invent requirements from implementation alone. If a requirement is ambiguous, retain an open obligation
until an authoritative requirement, experiment or review establishes the intended behavior.

## 2. Build a reviewed map and adapter

Identify mechanisms by their jobs, not merely by filenames. A mechanism can span functions; a function can
contain several mechanisms. Give each mechanism a goal, inputs, outputs, frame, invariants and reviewed source
references. Keep containment separate from data, state and control dependencies. Equal values or Python types
do not establish a common data identity.

Use `inventory` and `bind_ref` for selected Python regions. Use `source_envelope` when more files must remain
fixed than those assigned semantic roles. The envelope hashes source; it does not automatically discover every
dependency. Expected values and projections need review, particularly when an object contains mutable state.

An adapter must call the actual subject functions and pass the retained producer artifact into the actual
consumer. Record mocks as mocks. Do not produce a successful integration claim by fabricating witness values.
Treat an uninstrumented browser, remote service or native worker as an unobserved boundary until an appropriate
adapter provides evidence. The local runner is not a sandbox for hostile code.

## 3. Run a first audit

Run the following complete example from the repository or exported artifact root. It uses the existing authored
fixture to demonstrate the API, not a real application. The `pair` helper is a benchmark convenience; real
applications need a reviewed map of their own. Use a new run directory each time.

```python
from pathlib import Path
import json
from ism.static import inventory
from ism.conditions import Condition, GuardedSession
from ism.invocation import AdmissionError
from benchmarks.profiles import pair
from benchmarks.oracles import equals_expected
from benchmarks.subjects.workflow import produce, consume

root = Path.cwd()
run = root / 'runs' / 'first-audit'
run.mkdir(parents=True, exist_ok=False)
source = 'benchmarks/subjects/workflow.py'
snapshot = inventory(root, (source,))
architecture = pair(
    snapshot, name='Reviewed integer example', frame='integer-record/1',
    first=('Produce record', (source, 'produce')),
    second=('Double the record value', (source, 'consume')),
    meaning='Integer record from this producer invocation',
    data_type='dict', projection='canonical-json',
)
condition = Condition.bind('expected-output', 'integer-record/1', equals_expected)

def check(name, ignore_input):
    session = GuardedSession(root, architecture, snapshot, run / (name + '.jsonl'),
                             required={'P0002': ['expected-output']})
    _, artifact = session.invoke('P0001', produce, raw={'value': 3}, output='D0001')
    refusal = None
    try:
        session.invoke('P0002', consume, bindings={'value': artifact},
                       raw={'ignore': ignore_input}, output='D0002',
                       conditions=[(condition, 6)])
    except AdmissionError as error:
        refusal = str(error)
    audit = session.audit(['E0001'])
    (run / (name + '-audit.json')).write_text(json.dumps(audit, indent=2), encoding='utf-8')
    return {'case': name, 'status': audit['status'],
            'delivery': audit['delivery']['status'],
            'functional': audit['functional'], 'refusal': refusal}

rows = [check('valid', False), check('ignored-input', True)]
assert rows[0]['status'] == 'SATISFIED'
assert rows[1]['delivery'] == 'SATISFIED'
assert rows[1]['functional'] == 'FAILED'
assert rows[1]['refusal'] == 'OUTPUT_CONDITION_FAILED'
print(json.dumps(rows, indent=2))
```

The valid case passes. The second case delivers the right artifact but returns the wrong result, so its
functional condition fails and its output is quarantined. This illustrates why delivery and correctness must
be reported separately. Passing a supplied predicate still does not prove every unstated requirement.

## 4. Investigate and verify a repair

Preserve the baseline before editing the app. Find the first unmet obligation in the selected scenario, then
write competing explanations and the observations that would distinguish them. An OPEN result can mean missing
observations, stale bindings, an incomplete call or a wrong oracle; it is not automatically an application bug.

For a confirmed subject defect, make the correction in a separate working copy. Keep the original failing input
and independent expectation. Run the failure case, a valid case, and a relevant negative control. Refresh source
bindings after an edit; old runtime evidence does not become evidence for the new revision. Use declared impact
queries to select downstream scenarios, while keeping unmapped dependencies as an explicit coverage limit.

Stop the bounded audit when its declared obligations have current evidence or when a concrete missing
requirement/adapter prevents evaluation. Do not extend a narrow pass into a claim that the entire app is correct.
Do not weaken an expected outcome just to make a failure disappear. Failed conditions do not roll back side effects.

## 5. Preserve an actionable handoff

Deliver a reviewed map, source/envelope identifiers, the scenario manifest, actual run commands, raw records,
case summaries, accepted/rejected explanations, correction details, rerun results and unresolved obligations.
Every claim should point to an observation or be marked as a reviewed assumption or untested proposal.
Maps and reusable contracts are context-dependent; a new app must be bound and tested independently.

Suggested agent instruction:

```text
Audit the selected application behavior using ISM as an evidence layer.
First record the user goal, source revision, expected outcomes and boundaries.
Create a reviewed mechanism/data map and adapters for the actual subject calls.
Keep declared architecture, observed delivery and output correctness distinct.
Preserve a baseline and all failed observations. Diagnose the first unmet obligation.
For each proposed repair, state a falsifiable explanation, preserve the failing input,
refresh changed source bindings and run positive and relevant negative cases.
Return evidence-linked findings, verified changes and explicit unresolved obligations.
Do not claim unobserved boundaries, complete architecture recovery or autonomous repair success.
```

## Application examples requiring further adaptation

Save/read-back checks need persistence evidence; dashboard audits need actual API-to-view bindings; retry checks
need a defined duplicate-effect oracle and observations across attempts. Change-impact audits use a reviewed
dependency graph, not a complete automatically recovered call graph. These are intended deployment patterns,
not additional evaluated subjects in the current paper.
