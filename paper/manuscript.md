# IPO System Mapping

## A Source-Bound Toolkit for Architecture Mapping and Conformance Checking

Kevin T.N | Epistemologist

Research manuscript | 5 December 2026

### Abstract

An architecture edge can be declared in a diagram, associated with source code, and observed near two executed
functions without establishing a particular producer-to-consumer handoff. IPO System Mapping (ISM) is a Python
toolkit that keeps these claims separate. Reviewed input-process-output contracts are bound to exact source
regions; invocation records identify producing calls, projected values, consumer argument bindings and completed
execution. Optional source-bound output conditions quarantine values that fail a functional predicate. The
execution component is a test harness; the broader artifact includes mapping, evidence admission, queries and
review tools. We evaluate a fixed, authored challenge set and narrow workflows from packaging 26.2 and NetworkX
3.6.1. Across 15 challenge cases, declaration-only and aggregate-execution ablations admit 11 and 7 unsupported
claims, respectively; invocation admission admits none under the specified oracle. All 24 public-package cases
satisfy both their handoff obligations and explicit expected outputs. These finite examples do not establish
general semantic understanding, complete architecture recovery or developer productivity. A deliberate
input-ignoring counterexample motivates a separate output-condition gate rather than a stronger claim for tracing.

![Figure 1. The toolkit relates three evidence layers. The model and its semantics are reviewed inputs; execution records do not certify those semantics.](figures/figure_architecture.svg)

Figure 1. The toolkit relates three evidence layers. The model and its semantics are reviewed inputs; execution records do not certify those semantics.



### 1. Introduction

Architecture descriptions need explicit links to implementation and observation. For an edge from version parsing
to selection, seeing both functions execute does not identify which parsed object reached which call. Even correct
delivery leaves open whether the consumer used the value correctly.

ISM separates reviewed mechanism contracts, static coordinates, invocation delivery and functional conditions.
A mechanism has a goal, frame, invariants and source references; it may span functions or occupy a region within one.

The contribution is an inspectable implementation of these distinctions, optional output quarantine, and a finite
evaluation with two public-package adapters. Architectural conformance, provenance and tracing have established
predecessors. This study does not evaluate LLM-assisted repair, semantic discovery, token savings or project-wide
completeness.


### 2. Positioning and related work

Software reflexion models already relate an engineer's high-level model to a source model and expose agreement
and disagreement [1]. This is the closest conceptual predecessor: the architectural description and mapping are
supplied, then compared with another representation. ISM does not claim that this comparison is new. Its present
scope is a different, smaller operational artifact: mechanism-region references and scenario-specific invocation
evidence, including open obligations when evidence is unavailable.

ArchUnit provides executable architectural rules over Java dependencies and related structures [2]. ISM's local
policies are not an implementation of ArchUnit and the experiments do not benchmark against it. The distinction
in this manuscript is between an authored delivery obligation and evidence available for a particular call.

W3C PROV-DM models entities, activities and their provenance relationships [3]. ISM likewise records producing
activities and retained artifacts, but its JSON format is not asserted to conform to PROV. OpenTelemetry uses
spans, context and links to describe execution structure [4]. ISM does not replace distributed tracing: it
supports trusted sequential calls in one Python thread and refuses unsupported evidence rather than attempting
distributed context propagation. These connections position ISM as an integration and tooling contribution;
establishing broader novelty would require a more comprehensive literature and implementation comparison.

The term *execution harness* describes the drivers, case preparation, instrumentation and checks used to run
selected subjects. Python's testing documentation distinguishes cases, suites, fixtures and runners [5]. The
entire ISM artifact is more accurately a mapping and conformance-checking toolkit because it also contains a
persistent model, source bindings, lineage records and navigation operations.



### 3. Representation and claim levels

Let M = (P, D, H, E, R) denote a reviewed map: mechanisms P, data identities D, containment H, typed dependencies E,
and source references R. H is acyclic; E may contain feedback. Levels permit nested views but do not require a
binary tree or a node for every function. Nested levels express reviewed functional decomposition.
Process identity survives relocation; reviewed splits and merges
record predecessor/successor IDs. IDs are scoped to a profile namespace.

| Object | Required interpretation |
| --- | --- |
| Mechanism | Name, operation, goal, frame, invariants, ports and reviewed source regions |
| Containment | Acyclic parent/child structure, separate from dependency edges |
| Dependency | Typed data/state/control edge with a stated condition; feedback allowed |
| Static binding | Relative file, qualified symbol, region, file hash and AST hash |
| Runtime claim | Per-invocation observations and projected artifact identity; never automatic semantics |

Data identity is the tuple (meaning, origin, version, frame, type). A shared Python type or equal payload does not
justify aliasing two data identities. Artifact identity additionally binds the session, producing invocation,
data ID, payload-projection digest and projection label. Two equal values produced by separate calls remain
distinct artifacts. Input values retained in memory are delivered to consumers; the recorded projection defines
which state is checked for mutation. The projection is reviewed and trusted, not a complete object serializer.

![Figure 2. Invocation admission and the optional output-condition gate. A delivery witness is retained even when a functional condition rejects its output.](figures/figure_protocol.svg)

Figure 2. Invocation admission and the optional output-condition gate. A delivery witness is retained even when a functional condition rejects its output.



### 4. Invocation admission and output conditions

The harness takes a reviewed map, a source snapshot, an actual callable and argument bindings. A producer is
executed under a bounded line trace. On completion, the harness checks source freshness and observed regions,
then records the produced artifact. A consumer receives the retained value through a named keyword argument.
Raw arguments can provide external configuration, but cannot override an artifact-bound argument; declared input
ports require artifact bindings. The session rejects foreign or forged handles and projected-state mutation.

An invocation witness is admitted only when the producing record precedes the consuming record, both belong to
the declared session, data identities agree, the edge exists, all mapped regions have observed lines, and the
consumer completes without trace truncation or admission failure. A region needs at least one executed line;
this is deliberately weaker than branch coverage. Each witness retains the producer and consumer invocation
IDs, artifact ID and consumer argument name. Replay checks chain consistency, record pairing and these bindings.

An edge obligation is scenario-specific. A missing witness is OPEN or UNOBSERVED, not proof that the implementation
cannot perform the handoff. A failing or interrupted call leaves a retained record and does not yield an admitted
completed handoff. The immutable-source requirement is conservative: even an irrelevant edit inside the declared
execution envelope forces review and fresh evidence. The source envelope may exceed the mapped AST files.

Delivery and functional conformance are separate claims. An optional Condition binds an identifier, frame,
predicate symbol and predicate-source hash. A guarded session checks declared conditions against supplied
expected values. Failed or exceptional checks quarantine the returned artifact, and subsequent guarded consumers
cannot receive it. The delivery record remains available; the aggregate functional state becomes FAILED and the
scenario is OPEN. A passing condition means CHECKED_ON_CASE, not universally correct. Expected values and
predicates remain trusted inputs whose adequacy must be reviewed.

This gate improves the operational response to an input-ignoring consumer: a stated doubling predicate rejects
the incorrect output and blocks onward propagation. It does not derive the predicate from the program, prove
dependence for arbitrary code, or roll back side effects already performed by the callable. A consumer could
satisfy a weak predicate while still violating an unstated requirement.



### 5. Intended use in AI-assisted application audits

The intended application is an evidence layer for an AI coding agent inspecting an unfamiliar application,
including software assembled through rapid AI-assisted coding. The agent starts from a user-visible behavior,
defines expected outcomes and failure conditions, and maps the mechanisms and boundaries involved. Instrumented
scenarios then distinguish declared connections, observed delivery and checked outputs. A failed obligation
provides a concrete investigation target; the agent must still distinguish a subject defect from an inadequate
adapter, projection or expected value.

For example, a save-and-reload workflow needs evidence that the submitted value reaches persistence and that
a later read returns the expected record. A retry workflow needs a stated condition for duplicate effects.
These are illustrative application contracts, not experiments reported here. Browser, database and distributed
boundaries require additional adapters and observation models; the current implementation supports selected,
trusted Python calls in one thread.

Other intended uses include identifying missing connections, selecting tests after source changes, retaining
evidence for another agent, and reusing reviewed architectural contracts. Repair remains an external workflow:
preserve the failing case, test competing explanations, modify the subject in a separate working copy, refresh
source bindings, and rerun affected positive and negative cases. This toolkit does not implement an autonomous
repair agent. The following experiments evaluate its evidence mechanisms, not agent productivity, app-wide
coverage, repair success or reduced effort.

### 6. Experimental protocol

The initial protocol was committed before the first public campaign. A subsequent extension, registered before
its execution, introduced output conditions, quarantine and the larger source envelope. Initial outcomes are
retained rather than rewritten. All cases are deterministic, authored examples; they are not independent samples
from a population of architectures. There is no training split, statistical significance claim or confidence
interval intended to generalize beyond the enumerated cases.

RQ1 compares three local admission policies on 15 controlled cases. Declaration-only admits the declared edge.
Aggregate-execution admits when source regions for both endpoints ran somewhere in the case, ignoring producer
identity, session, completion and freshness. Invocation-scoped admission applies Section 4. Some challenges
include unrelated or out-of-session execution expressly to test the aggregate rule. This is a designed stress
comparison of evidence policies, not a fair-performance contest with industrial analysis tools.

RQ2 executes two independently maintained public packages through authored adapters. Twelve packaging cases
parse a Version and pass that object to SpecifierSet.contains with prereleases explicitly false [6]. Twelve
NetworkX cases construct unweighted integer path graphs and pass each graph to shortest_path [7]. Expected paths
are computed as the inclusive increasing or decreasing integer sequence between endpoints. These are narrow
workflow demonstrations; they neither test all APIs nor establish the correctness of either package.



### 7. Results: delivery evidence

| Evidence policy | TP | TN | FP | FN |
| --- | --- | --- | --- | --- |
| Declaration only | 4 | 0 | 11 | 0 |
| Aggregate execution | 4 | 4 | 7 | 0 |
| Invocation scoped | 4 | 11 | 0 | 0 |

The strict policy agrees with all 15 authored admission expectations. Declaration-only produces 11 unsupported
admissions, and aggregate-execution produces 7. These counts should not be interpreted as field accuracy: the
challenge set is intentionally constructed around the admission requirements. Four cases require admission and
eleven require refusal or an open obligation. The positive set includes repeated consumption and equal values
with distinct producing calls, so stronger checking is also tested against valid reuse.

All 24 public-package cases satisfy their explicit expected outputs and required producer-to-consumer edge.
The graph includes only two mapped mechanisms per workflow; other called functions are not assigned semantic
roles. The selected source bindings therefore do not provide a complete architecture of packaging or NetworkX.
The observed success is evidence that the same generic invocation API can instrument these selected workflows.

![Figure 3. False admissions in the authored refusal subset. The counts describe these cases, not an estimated error rate for real applications.](figures/figure_results.svg)

Figure 3. False admissions in the authored refusal subset. The counts describe these cases, not an estimated error rate for real applications.



### 7.1 Case-level delivery ledger

| Controlled case | Expected delivery | Invocation decision |
| --- | --- | --- |
| valid | Admit | Admit |
| repeat consumer | Admit | Admit |
| equal independent outputs | Admit | Admit |
| producer only | Refuse / open | Refuse / open |
| raw replacement | Refuse / open | Refuse / open |
| foreign session | Refuse / open | Refuse / open |
| forged handle | Refuse / open | Refuse / open |
| wrong data port | Refuse / open | Refuse / open |
| mutated payload | Refuse / open | Refuse / open |
| argument override | Refuse / open | Refuse / open |
| stale after execution | Refuse / open | Refuse / open |
| unobserved consumer | Refuse / open | Refuse / open |
| consumer exception | Refuse / open | Refuse / open |
| truncated consumer | Refuse / open | Refuse / open |
| semantic ignore | Admit | Admit |

The semantic_ignore case has correct delivery but returns 0 where the stated doubling oracle expects 6. Its
handoff expectation is positive and its functional expectation is negative. Reporting it simply as a successful
program test would conflate two different claims. The next section evaluates an implemented response to that gap.



### 8. Improvement results and remaining boundaries

| Improvement case | Observed result |
| --- | --- |
| valid output | Accepted |
| ignored input | Output condition failed |
| wrong condition frame | Condition frame |
| changed condition source | Condition source changed |
| condition exception | Condition exception |
| downstream quarantine | Output condition failed + onward use blocked |
| unmapped dependency drift | Stale source |

The added output-condition layer checks the source and frame of the predicate, retains its case-specific result,
and prevents failed output from being consumed through the guarded interface. The extension also checks a source
change outside the mapped functions but inside the execution envelope. This addresses a concrete weakness of
binding only the two mapped files. Full package Python-source hashes are retained independently of the small
mechanism map; the interpreter and external runtime remain environment assumptions.

The design makes these failure modes actionable. A wrong frame requires another reviewed contract; a changed
predicate or dependency requires fresh source binding; a failed functional condition stops downstream guarded
delivery; a missing witness prompts another test or a revised obligation. The tool does not automatically repair
subject code. Nothing in these experiments establishes that a count of nodes, populated fields or passed cases
measures understanding.

Several limits remain after these improvements. The adapter, normalizer, output predicate and interpreter are
trusted. Hash chains detect inconsistent edits but do not authenticate an adversarial writer. Loaded code can be
monkey-patched in ways source-file hashes alone do not attest. Source projections can omit state outside their
declared frame. Current-process line tracing does not cover other threads, native code or arbitrary distributed
execution. Exceptions and failed conditions are recorded, but the harness does not transactionally undo effects.

Finally, functional predicates are finite and supplied. Rejecting the doubling counterexample demonstrates a
useful guard, not general semantic inference. An inadequate oracle can accept a wrong result. More expressive
dependency claims need appropriate analysis or interventions and a stated observation model; they cannot be
obtained by renaming the delivery status.



### 9. Reproducibility, integrity and threats to validity

The artifact contains the public protocols, reviewed profiles, raw invocation records, condition records,
source-hash manifests, tests, experiment drivers and this manuscript. Dependencies are pinned to packaging 26.2
and NetworkX 3.6.1. The recorded environment is CPython 3.12.10 on Windows AMD64. Case labels and inputs are
specified in protocol JSON; every run uses a new output directory. Session UUIDs and timings vary, so reproduction
compares decisions and functional outputs rather than raw-byte equality of event logs.

| Check | Recorded outcome |
| --- | --- |
| Public workflows | 24 cases; all expected outputs and delivery obligations satisfied |
| Guarded public workflows | 24 cases; all declared output conditions satisfied |
| Clean artifact replay | Both campaigns reproduced the same case decisions and outputs in the allowlisted artifact. |
| Randomness | Session identities only; case inputs and expected outputs fixed |
| Functional truth boundary | Expected values and predicates are supplied; no discovered oracle |

The package adapters were selected for availability, inspectable Python implementations, deterministic behavior
and simple expected outputs. This convenience selection limits external validity. Both adapters and all challenge
oracles were authored during tool development; no independent annotator agreement, blind architecture recovery
or human usability study was conducted. The two-call examples do not establish scaling to large applications.

Construct validity is also limited. A completed source region is an execution observation, not a semantic proof.
A required edge denotes a scenario obligation, not a universal dependency. Raw replacement is unsupported under
the declared artifact-identity policy even when it happens to carry the same number. A consumer exception may
receive an argument, but fails the completed-handoff contract. These choices are explicit to make the reported
confusion counts interpretable.

The public artifact is built from an explicit file allowlist and replayed in a separate child process without
the development checkout on its import path. The manuscript uses only the public protocols and their evidence.
No repository-wide Git archive is used. The artifact is provided locally; this draft claims no published archive,
DOI, venue acceptance or independent reproduction. AI assistance was used for implementation, experiment adapters
and manuscript preparation under author direction. All numerical claims are tied to saved executions.

### 10. Conclusion

ISM provides an executable way to keep reviewed architecture, source bindings, invocation delivery and
case-specific functional checks distinct. On the finite experiments reported here, stronger admission refuses
unsupported handoffs that weaker evidence policies admit, while retaining valid cases. Output conditions and
quarantine provide an operational response to an identified semantic counterexample. The remaining claim is
deliberately narrow: auditable conformance on declared, observed cases, with explicit residual uncertainty.



### References

[1] Gail C. Murphy, David Notkin, and Kevin Sullivan. Software Reflexion Models: Bridging the Gap Between Source and High-Level Models. Proceedings of the Third ACM SIGSOFT Symposium on Foundations of Software Engineering, pp. 18-28. 1995. https://www.cs.ubc.ca/~murphy/papers/rm/fse95.html

[2] ArchUnit project. ArchUnit User Guide. Official documentation. accessed 2026-12-05. https://www.archunit.org/userguide/html/000_Index.html

[3] Luc Moreau and Paolo Missier, editors. PROV-DM: The PROV Data Model. W3C Recommendation, 30 April 2013. 2013. https://www.w3.org/TR/2013/REC-prov-dm-20130430/

[4] OpenTelemetry Authors. Traces. OpenTelemetry documentation. accessed 2026-12-05. https://opentelemetry.io/docs/concepts/signals/traces/

[5] Python Software Foundation. unittest: Unit testing framework. Python documentation. accessed 2026-12-05. https://docs.python.org/3/library/unittest.html

[6] Python Packaging Authority. Specifiers. packaging documentation. accessed 2026-12-05. https://packaging.pypa.io/en/latest/specifiers.html

[7] NetworkX Developers. shortest_path. NetworkX 3.6.1 documentation. accessed 2026-12-05. https://networkx.org/documentation/networkx-3.6.1/reference/algorithms/generated/networkx.algorithms.shortest_paths.generic.shortest_path.html

### Artifact entry points

Run `python -B -m benchmarks.campaign --output runs/reproduction` for the fixed admission and public-package
workflows. Run the improvement campaign and the included unit tests as described in the artifact README. The
claim ledger maps manuscript claims to saved JSON and source definitions. Regeneration requires fresh evidence
after changing source or predicates. The typeset PDF is generated from the same structured manuscript as the
Markdown and LaTeX sources; the LaTeX is an alternative editable representation, not a claim about the PDF engine.

The implemented admission and output gates, experimental case definitions and recorded observations form the
executable research artifact. The application audit guide describes how an external agent can use these components.
Broader
comparisons, independent mapping review, larger workflows and human studies are future evaluation work.
