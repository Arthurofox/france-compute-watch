# French Source Strategy

France Compute Watch will use a layered collection strategy rather than treating any single source
as complete.

1. Discover candidates through public announcements, operator publications, and specialized press.
2. Enrich candidates through permits, public inquiries, and planning documents.
3. Localize sites through cadastral references and local government documents.
4. Validate important assertions against administrative, regulatory, grid, and authority records.
5. Monitor construction through dated official updates and carefully attributed observations.
6. Add satellite evidence later, preserving provider, acquisition date, asset, method, and human
   review.

SDES/SITADEL is useful for enrichment and partial discovery, but administrative descriptions may
classify data center work under multiple building uses or project labels. A simple `data center`
keyword search cannot be assumed to produce a complete or accurate corpus. Source access methods
and endpoints must be verified before automation.

The source registry in `data/config/source_registry.yaml` is a discovery taxonomy, not a claim that
every listed category contains every project. Documents still require project-level review,
citations, and collection dates.

## National public-inventory layer

The national coverage pass starts with three complementary government surfaces:

- Cerema EnRezo provides consolidated geocoded leads across France. Its original source and
  geolocation-confidence fields must be retained because the layer is not an operational register.
- DRIEAT provides a more authoritative but regional Île-de-France layer with lifecycle, power-band,
  and ICPE context.
- data.gouv.fr is monitored as a catalog of possible new datasets and APIs. Catalog membership does
  not establish that a dataset contains physical sites or that any site is active.

Use the official data.gouv MCP for interactive source discovery when available. Use the stable
data.gouv REST API in collectors so requests, pagination, raw bytes, and result hashes remain
auditable without depending on an AI-tool session.

Completeness is measured through explicit gap queues and cross-source review, never by declaring
one directory exhaustive. Administrative sources such as MRAe opinions, ICPE, SITADEL, cadastral
data, and planning documents remain necessary to validate projects and lifecycle claims.
