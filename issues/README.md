# Issues

Local issue tracker and work log, one markdown file per issue. Issues are logs: they may go stale and are never maintained after closing. Anything that must stay current and readable belongs in `docs/` (users) or `dev/` (contributors).

Location is the only state: anything outside a `closed/` folder is open.

## Issues and backlog

Both hold open work, and neither is a commitment: making a file promises nothing. A backlog line is an issue small enough for one line; give it a file once it needs room for evidence, a log or a plan. Each backlog line starts with its type in bold, from the table below. `backlog.md` opens with a Next list, the next few issues in order, files and lines together; nothing else is ordered. A known limit is not an issue: it goes in the docstring of the API it affects, or in `dev/facts.md`. Records (decisions, grills, designs, spike findings) are exhaust kept for the record: close them the day they are settled.

## Naming

`YYYY-MM-DD_<type>_<topic>.md`. The date is the day the issue was opened.

| Type | Meaning |
| --- | --- |
| `bug` | something is broken |
| `feature` | changes what the code does |
| `refactor` | changes only how the code is written, including speedups |
| `idea` | not committed to, may never be done |
| `spike` | throwaway experiment, its output is findings |
| `design` | how something will be built, reviewed before building |
| `spec` | what will be built, with user stories, broken into slices |
| `decision` | a choice and its reasons, a record that is closed from the start |
| `grill` | questions and answers from a design interview, a record |

A spec with slice issues is a folder `YYYY-MM-DD_<topic>/` holding `spec.md`, optionally `design.md`, and numbered slices (`1-<title>.md`, ...). Inside the folder the file name is the type.

## Closing

- Move the file into the nearest `closed/`, keeping its name. A finished slice moves into its spec folder's `closed/`; once only `spec.md` and `design.md` are left outside it, the whole spec folder moves into `issues/closed/`.
- Deferred slice: move it out to a standalone issue in `issues/` and note in the spec where it went.
- Won't fix: add a line in the body saying why, then close it.
- A decision is filed into `closed/` once made; until then it is open like any other issue.
