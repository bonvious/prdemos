# Issues

Local issue tracker, one markdown file per issue. Location is the only state: anything outside a `closed/` folder is open.

- Name: `YYYY-MM-DD_<topic>.md`, with `date` frontmatter.
- A spec with slice issues is a folder `YYYY-MM-DD_<topic>/` holding `spec.md` and numbered slices (`1-<title>.md`, ...).
- Closing: move the file into the nearest `closed/`, keeping its name. A finished slice moves into its spec folder's `closed/`; once only `spec.md` is left outside it, the whole spec folder moves into `issues/closed/`.
- Deferred slice: move it out to a standalone issue in `issues/` and note in the spec where it went.
- Won't fix: add a line in the body saying why, then close it.
