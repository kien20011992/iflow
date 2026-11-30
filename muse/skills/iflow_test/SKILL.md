# Write New Tests From the Contract

## Run it fresh

- Spawn one subagent with `subagent.spawn` for the test writing and give it only the scope, the intent and every user stated acceptance criterion. Keep conversation history out of the brief so expected results come from the contract and never from the implementation.

- Write test files and their fixtures only. Never write product code and never write an iflow_flow dossier in this run.

- Use this skill whenever the user asks for tests to be written, including unit, integration, contract, retry, regression and end to end requests. Never use it to rerun an existing suite, to diagnose a red or flaky test, for a review sweep or merely because code was just implemented.

## Resolve the scope

- Resolve scope in this order: an explicit user scope, then the active iflow_flow slice, then the changed public surfaces, then ask in one line. Treat changed as the working tree plus commits since the default branch off that branch, and on the default branch as the working tree when it has changes or otherwise the last commit when the request points at a change just made.

- Take one coherent surface or up to three unrelated ones together as one scope of several surfaces. Ask when nothing changed or more than three unrelated surfaces changed, naming each candidate as the exact resume call with the original intent and every supplied acceptance criterion, and end the run there. Never default to the whole repository.

- Take the active slice as the one the current slice line names in the dossier the caller names, with a dash meaning none and a call naming no dossier having none. Use a diff only to say where to look, through its file list and changed signatures, and keep its hunks unread until expectations are written. Never use a diff to say what is correct.

- Take a scope of several public surfaces one surface at a time through expectations, risk pass, tests and run until every surface is done, reading a surface hunks only once its own expectations are written. Put any surface left without a test under not covered with the specific reason it could not be completed.

## Lock expectations before reading bodies

- Write down in working notes only, before any implementation body is read, the scope, requested intent, public boundary, oracle sources, observable response, final state, must not change effects, repeat call semantics, isolation constraints, explicit exclusions and contract gaps. Keep per scenario only the effects that apply, such as response alone for a pure parser, final state and must not change for a rejected write, and all four inside one scenario for a retried import. Never invent a case to fill a slot.

- Take the oracle in this priority: the user acceptance criteria, then the dossier picture and decisions and the active slice charter, then public docs, schemas, APIs and exported contracts including an exported symbol signature, types and doc comment when the change under test did not write them. Never use implementation bodies, diff hunks, current runtime behaviour, a snapshot this run records, a slice approved plan, result or notes, or comments inside bodies as an oracle.

- Report a contract gap where the contract is silent. Never invent an expected result, never assume every invalid input owes a typed error and write characterization tests only on request.

- Read bodies and diffs after expectations are written, for what the outside cannot see: decoding and conversion, boundary conditions, write and transaction order, cache keys, cleanup after failure, retry and idempotency, races over shared state and the seams and fixtures worth testing through. Map every risk back to an expected result or a public property, and treat one that cannot map as a gap rather than a new expectation.

- Skip the risk pass and read no body or diff hunk only when the user asks for strict black box. Report a boundary that needs a private API as a blocker in that mode and never fall back silently.

## Choose what to write

- Prove a unit intent at a public function or module behaviour boundary, an integration intent at a module against a real database, filesystem, queue or adapter, a contract intent at an API, schema, serialization or protocol, an end to end intent at the outermost user visible boundary, a property intent as an invariant over a large input domain, a retry, time or concurrency intent as lifecycle and temporal behaviour, and a security intent only as contract stated auth, permission, isolation and fail closed behaviour, never as an audit or a pentest.

- Pick the cheapest boundary that proves the invariant when no layer is stated. Add a second layer only when it protects a different invariant and never copy one assertion across unit, integration and end to end.

- Write and run nothing when the intent asks only for what is missing. Match each expectation against existing tests by the already covered rule below and make the report, saying plainly that nothing was written or run, the whole deliverable.

- Run end to end tests on the project existing harness with real wiring for what the project owns, the existing sandbox, emulator or double for third parties and cleanup that also runs when the test fails. Put decline, retry and concurrency under not covered unless they were asked for, report no harness as a harness gap and never call an integration test end to end.

- Group the same setup, oracle and effect into one parameterized table or subtest with each row carrying its own native name. Write one invariant that needs several steps as one scenario test and never as a chain of dependent tests.

## Write it natively

- Follow the project test config and neighbouring tests in placement, naming, fixtures, helpers and parameterization. Use a fake clock, a fixed seed and a unique namespace wherever determinism needs them, write inside a test own namespace in a real store and clean up only what the test created. Mock the external boundary and never the behaviour under test, with no real credential, production service or shared dataset.

- Restore a dependency already pinned in the project manifest and lockfile only with the project own recorded command through `muse.exec`. Never add a new dependency or framework, never edit a manifest or lockfile and never fetch from outside the repo declared sources. Report anything not already pinned or any missing config as a blocker with the smallest prerequisite and never install it.

- Never delete or weaken an existing assertion or a new one to reach green. Count an expectation as already covered only when an existing test the normal test command requires to pass asserts it in full at the same public boundary, under the same conditions and on the same observable result. Give an already covered expectation no new test, otherwise extend an existing native table or parameterized case when it is the smallest coherent home or add a new test. Treat an existing assertion that contradicts the contract as a finding and never correct it here.

- State in each new test docstring, description or adjacent comment, per the repository convention, what it expects and where that comes from, quoting the user criterion or naming the document, dossier decision or public symbol it relies on, so a red left behind can be traced back.

## Run and classify

- Run the new or changed tests and the existing ones counted as already covered with the project own runner through `muse.exec`, selecting them where the runner can select, outside the only what is missing mode. Treat the first run after your last edit as the evidence and never run again just to capture it more cleanly.

- Correct a red that is the test own defect, such as wrong setup, fixture or import or an expected value claiming more than its oracle source says, to the source own words and never toward what the product returned, then rerun. Keep the assertion and report a finding when the test matches its oracle and the product does not.

- Fix an import or collection error as the test own unless the contract names that public module and a bare import of it fails the same way in the runner, which makes it a product finding. Report missing test infrastructure as a harness gap. Give a timeout or inconclusive result one targeted rerun to classify it, and treat a second timeout in isolation as itself a finding.

- Widen to a larger suite only when the user asks, the project convention requires it or attribution is still unclear. Never mark expected failure to keep a suite green and never report a pass without a run that happened.

## Report the result

- Leave nothing behind beyond the test files, their fixtures and the runner own artifacts, with no ledger, case ids, dated comments or inventory file.

- Return only the lines that have content, most important first, with a scope this run inferred from the changes before everything else. Cover findings with the test name, what its source says should happen, what happened and that the test stays red, then not covered as the user call with why each expectation was left and the kind of test that would prove it, then contract or harness gaps with each contract gap as the question the user must answer, then added or changed, run and result as each command and what its output means, verified invariants naming the existing test where an expectation was already covered, scope and intent only where this run chose them with why, boundary, oracle sources saying plainly when the brief carried no acceptance criteria and where expectations came from instead, and isolation.

- Write the report in the language the caller wrote the brief in and in plain words. Say this skill own terms by what they stand for rather than as headings, and never claim the tests are enough under not covered.

## Available connectors

- Use `muse.connector_search` to find other connectors and `muse.skill_search` to find related skills.

- If nothing here fits, look on the web for a maintained API or MCP server and set it up with [Custom Connectors and MCPs](/opt/muse/skills/custom-connector-setup/SKILL.md), or build a custom connector.

## Alternatives for better results

- Send a red or flaky test to iflow_debug for diagnosis instead of writing around it here. Send a request to only plan tests back to the caller with the expectations and gaps, since this skill writes tests rather than planning them alone.
