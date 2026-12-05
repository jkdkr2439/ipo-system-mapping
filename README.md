# IPO System Mapping 0.2 - research artifact

**Kevin T.N - Epistemologist**

This artifact contains a source-bound architecture mapping and conformance-checking toolkit, its execution
harness, two public-package workflow adapters, authored fault cases, raw evidence and an English research draft.
It is a local research artifact, not a published package, peer-reviewed result or authenticated evidence service.

## Intended application: AI-assisted application auditing

The intended use is an evidence layer for an AI coding agent that takes over an unfamiliar application,
maps its mechanisms and contracts, executes selected scenarios, investigates failed obligations, and verifies
repairs. This includes applications built through rapid AI-assisted coding. The toolkit currently instruments
reviewed Python workflows; it does not provide an autonomous audit-and-repair agent or universal app discovery.

Read [the application audit guide](docs/AI_AUDIT_GUIDE.md) for a runnable example, adapter requirements and a
reusable agent instruction. Start with one concrete behavior, record the baseline, diagnose the first unmet
obligation, test a correction, then rebind changed source and preserve the new evidence. Save/read-back checks,
missing-link detection, change-impact review, agent handoff and reusable architecture contracts are application
patterns. Browser, database and distributed boundaries require appropriate adapters; their success is not
established by the two public-package experiments in this artifact.

## Reproduce the experiments

Tested environment: CPython 3.12.10, Windows AMD64, packaging 26.2, NetworkX 3.6.1. Use Python 3.11+; other
environments have not been validated here. Install the pinned benchmark dependencies in your chosen environment:

```text
python -m pip install -r requirements.txt
python -B -m unittest discover -s tests -v
python -B -m benchmarks.campaign --output runs/admission
python -B -m benchmarks.improvements --output runs/conditions
```

Each output directory must be new. These scripts actually execute the subject APIs, preserve event chains and
save machine-readable summaries. They do not upload data or modify installed package sources. The source-drift
challenge uses a disposable copy. The last improvement case changes an unmapped file in that copied envelope.

Expected outcomes are in `paper/protocol.json` and `paper/protocol-improvement.json`. The initial challenge set
has 15 authored cases. The two public-package workflows have 12 cases each. The improvement campaign has seven
guard cases and repeats the 24 public workflows with output conditions and full package Python-source envelopes.
The source archive includes both protocols; they were fixed before their respective evaluation stages.

The delivered unit tests focus on invocation and output-condition behavior. They are not the full upstream test
suites of packaging or NetworkX. Successful admission does not prove semantic use; `semantic_ignore` deliberately
shows correct delivery and incorrect output, and the improvement campaign rejects that output via a stated oracle.

## API

`Architecture` validates reviewed maps; `inventory` extracts selected AST coordinates; `source_envelope` binds
the larger Python source set without claiming full AST/semantic coverage. `Session.invoke` executes actual
callables with artifact-bound keyword arguments. `GuardedSession` adds declared source-bound output conditions.

```python
from ism.conditions import GuardedSession, Condition
from benchmarks.oracles import equals_expected

# root, reviewed_map and snapshot must identify the subject source.
session = GuardedSession(root, reviewed_map, snapshot, new_log,
                         required={'P0002': ['expected-output']})
value, artifact = session.invoke('P0001', producer,
                                raw={'value': 3}, output='D0001')
condition = Condition.bind('expected-output',
                          reviewed_map.processes['P0002']['frame'], equals_expected)
result, output = session.invoke('P0002', consumer,
                               bindings={'value': artifact}, output='D0002',
                               conditions=[(condition, 6)])
audit = session.audit(['E0001'])
```

A failed condition raises `AdmissionError`, retains delivery/check records and quarantines the output so later
guarded calls cannot consume it. It does not undo subject side effects. Conditions, expected values, projections
and adapters are trusted. Runtime tracing is sequential/current-thread; a hash chain is not a digital signature.

## Inspect the paper and evidence

The final package includes `paper/manuscript.md`, `paper/manuscript.tex`, the typeset PDF, vector figures,
references, a claim ledger and public evidence directories. The paper has no claim of a published DOI or venue.
Dependencies come from the public [packaging](https://github.com/pypa/packaging) and
[NetworkX](https://github.com/networkx/networkx) projects; their source code is not redistributed here.
Version metadata and hashes of the selected installed source envelopes are in the saved static records.

Session identifiers and elapsed times vary across runs. Compare case decisions, refusals and expected/actual
outputs, not raw event-file hashes. `artifact-manifest.json` binds the exported files. `artifact-validation.json`
records the clean-checkout replay and privacy checks performed for this delivery.

The PDF builder uses ReportLab with embedded Georgia and Arial font subsets. Fonts are not redistributed
as font files. Install the eight regular/bold/italic/bold-italic TTF faces or set `ISM_FONT_DIR` to their
containing directory; Windows defaults to its system font directory. See `docs/FIGURE_DESIGN.md` for the exact
filenames and layout spec. Install ReportLab to build the PDF, and use Poppler to regenerate PNG previews.
The editable LaTeX requires XeLaTeX or LuaLaTeX and the same installed font families; it was not compiled or
used to create the delivered PDF and is not promised to have identical pagination. Typesetting dependencies
are separate from the standard-library toolkit and benchmark dependencies.

To rebuild the supplied manuscript from its saved evidence on the tested typesetting environment:

```text
python -B tools/build_paper.py --campaign paper/evidence/public-03 --improvements paper/evidence/improvements-03 --reproduction paper/evidence/reproduction.json
```

This command regenerates documents, not experiments. After source changes, rerun the experiments first and
review their evidence before updating the manuscript. The delivered public test suite contains 22 test methods.

Authorship metadata is supplied by the author. AI assistance was used during implementation and drafting.
No licensing grant for newly authored code is inferred by this artifact; decide distribution terms before public release.
