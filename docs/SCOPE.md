# Editorial Scope

## Project definition

A project is a planned or executed construction activity that materially changes compute
infrastructure. It may represent a new campus, a new building on a campus, an expansion, a
retrofit, or an unknown scope awaiting verification.

A campus is the overall site. A building is one physical facility within it. A phase is a bounded
development step that may include one or more buildings. Editors must identify the scope of each
capacity claim so a campus total is not summed with one of its phases. The MVP stores projects
separately but does not yet model parent-child campus relationships.

## Inclusion

- Projects in France with at least 10 MW of announced or estimated IT capacity are the priority.
- Important projects with unknown capacity remain in scope.
- New construction and significant capacity expansions are included.
- Statuses range from rumor and announcement through planning, construction, operation, pause,
  or cancellation. `unknown` is appropriate when evidence is insufficient.

## Exclusion

- Ownership changes without construction work.
- Small enterprise server rooms.
- Purely speculative entries with no attributable source.

## Power terminology

`announced_it_mw` records an explicit IT-load figure. `announced_total_mw` records total electrical
capacity. `estimated_it_mw` records an analytical estimate and must preserve its assumptions in
evidence or analyst notes. Total power must never be automatically converted into IT power.

Unknown capacity is not zero. It is retained as missing data and explicitly reported.

