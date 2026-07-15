# Reference Base Review Manifest

Research cut-off: 2026-07-14.

Verification completed: 2026-07-14.

## Scope

This manifest records the targeted review of the reference-base additions produced after the
original 53-project review. It does not repeat the full discovery sweep. Every high-risk status,
capacity boundary, and source attribution in the four post-manifest import files was checked.

The following decision ledger remains excluded because it is research documentation rather than
an import file:

- `reports/Uncovered_Operators_Research_2026-07.csv`

## Baseline and verified result

| Metric | Reviewed baseline | Verified result | Change |
| --- | ---: | ---: | ---: |
| Projects | 53 | 68 | +15 |
| Sources | 71 | 92 | +21 |
| Claims | 889 | 1,146 | +257 |
| Aliases | 65 | 82 | +17 |
| Operators | 25 | 34 | +9 |

Hermes reported 14 project entries. The verified database contains 15 additional physical
projects because the submitted `DataOne Isère AI Supercomputer` entry combined two separate
operational sites, Eybens and Villefontaine. Assigning the shared 15 MW portfolio figure to either
site would have created a false site-level capacity, so the entry was split and neither site was
given a numeric capacity.

### Reviewed CSV files

1. `reports/France Regional Operator Deep Sweep 2026-07.csv` — 2 rows, 1 project.
2. `reports/France Equinix Deep Sweep 2026-07.csv` — 2 rows, 1 project.
3. `reports/France Regional Reverse Sweep Projects 2026-07.csv` — 16 rows, 12 projects after
   splitting DataOne into two physical sites.
4. `reports/France MRAe Sweep Additions 2026-07.csv` — 2 rows, 2 projects.

## Verified projects

| # | Project | Operator | Municipality | Status | Stored power |
| ---: | --- | --- | --- | --- | --- |
| 1 | Thésée Aubergenville Data Center | Thésée DataCenter | Aubergenville | `operational` | 50 MW IT expansion |
| 2 | Equinix PA13x Meudon | Equinix | Meudon | `operational` | 28.8 MW IT |
| 3 | Nebius Béthune AI Data Center | Nebius Group | Béthune | `under_construction` | 240 MW total |
| 4 | Icade Rungis Data Center | Icade | Rungis | `permitted` | 84 MW IT; 130 MW grid |
| 5 | Data Hills Aulnay-sous-Bois Data Center | SNC Data Hills | Aulnay-sous-Bois | `planning` | 240 MW IT |
| 6 | Segro Bonneuil-sur-Marne Data Center | Segro France | Bonneuil-sur-Marne | `permitted` | 70 MW total |
| 7 | Segro Le Bourget Data Center | Segro France | Le Bourget | `paused` | 75 MW total |
| 8 | GazelEnergie Saint-Avold Data Center | GazelEnergie | Saint-Avold | `announced` | 300 MW total ceiling |
| 9 | BXIA Bordeaux-Lac AI Campus | NFU Digital | Bordeaux | `planning` | 250 MW IT |
| 10 | Telehouse Cezanne Les Pennes-Mirabeau Campus | Telehouse | Les Pennes-Mirabeau | `permitted` | 50 MW total |
| 11 | DataOne Eybens Data Center | DataOne | Eybens | `operational` | Unknown |
| 12 | DataOne Villefontaine Data Center | DataOne | Villefontaine | `operational` | Unknown |
| 13 | Datavest Mâcon Data Center | Datavest Capital | Mâcon | `planning` | 40 MW total |
| 14 | Sesterce Valence AI Data Center | Sesterce | Alixan | `paused` | 80 MW total |
| 15 | Penta Infra Saint-Priest Data Center | Penta Infra | Saint-Priest | `planning` | 23 MW grid minimum |

## Reviewer corrections

| Submitted claim | Disposition | Correction |
| --- | --- | --- |
| Thésée expansion supported by a mismatched DCD date and URL | Corrected | The source date and URL now point to the 2025-11-27 article. The 50 MW IT expansion is stored; the separate 33 MW secured-land figure remains in notes. |
| Equinix PA13x facility page supports 28.8 MW IT | Corrected | The official Equinix release supports commissioning and EUR 350 million. The 28.8 MW IT figure is attributed separately to Data Center Dynamics. |
| Nebius Béthune has EUR 8 billion investment and is operational | Corrected | Financial terms were undisclosed. The site is retained as a 240 MW retrofit under active delivery, with `under_construction` selected until exact commissioning evidence is available. |
| Icade Rungis is only planning | Corrected | The 2025-10-29 prefectural environmental authorization supports `permitted`. The MRAe record separates 84 MW IT from 130 MW grid capacity. |
| Data Hills Aulnay is permitted at 227.43 MW | Corrected | The MRAe record supports 240 MW for IT rooms and 227.43 MW for UPS equipment. No final authorization was verified, so the status is `planning`. |
| Segro Bonneuil is only planning | Corrected | The 2025-09-17 prefectural authorization supports `permitted`; 70 MW is total/grid capacity. |
| Segro Le Bourget remains an active permitted project | Corrected | The new mayor invalidated the permit; the status is `paused`. The 75 MW figure is total/grid capacity. |
| GazelEnergie is converting Saint-Avold | Corrected | The parties were in discussions. The 300 MW value is an eventual site ceiling and the status remains `announced`. |
| Telehouse has EUR 1 billion site investment | Removed from site fields | EUR 1 billion describes a broader France programme. The Cezanne site has a 50 MW total target and a 2026-04-27 environmental authorization. |
| DataOne Isère is one 15 MW project | Split | Eybens and Villefontaine are distinct operational retrofit sites. The shared 15 MW portfolio figure is notes-only; neither site receives it as site capacity. |
| Datavest Mâcon has 20 MW total | Corrected boundary | 20 MW is the first phase; 40 MW is the eventual physical-site total. |
| Sesterce Valence is under construction in Valence | Corrected | The physical site is in Alixan at Rovaltain. The older planned start did not prove works began, and the permit has since been suspended; status is `paused`. |
| Penta Infra Saint-Priest is permitted | Corrected | Public consultation was still open through 2026-08-28. The project remains `planning`; 23 MW is a minimum grid feed, not IT load. |

## Capacity boundary ledger

| Project or programme | Stored numeric value | Boundary decision |
| --- | ---: | --- |
| Thésée Aubergenville | 50 MW IT | Additional campus IT capacity. The separate 33 MW secured-land figure is not added. |
| Equinix PA13x | 28.8 MW IT | Physical building IT capacity. |
| Nebius Béthune | 240 MW total | Eventual physical-site capacity, not a commissioned-load claim. |
| Icade Rungis | 84 MW IT; 130 MW grid | IT and grid boundaries are stored separately; the initial 15–20 MW Enedis phase remains in notes. |
| Data Hills Aulnay | 240 MW IT | IT-room capacity. The 227.43 MW UPS aggregate is not treated as a competing site capacity. |
| Segro Bonneuil | 70 MW total | Grid/site capacity, not IT load. |
| Segro Le Bourget | 75 MW total | Grid/site capacity, not IT load. |
| GazelEnergie Saint-Avold | 300 MW total | Eventual ceiling discussed for the physical site. |
| BXIA Bordeaux-Lac | 250 MW IT | Eventual campus IT target. The 380 MW connection context remains separate. |
| Telehouse Cezanne | 50 MW total | Eventual physical-campus target. |
| DataOne Eybens and Villefontaine | None | The 15 MW value applies to the two-site portfolio and is not allocated to either site. The 200 MW and 400 MW figures are wider programme targets. |
| Datavest Mâcon | 40 MW total | Eventual site total. The 20 MW first phase remains in notes. |
| Sesterce Valence | 80 MW total | Eventual site target. The 40 MW initial phase remains in notes. |
| Penta Infra Saint-Priest | 23 MW total | Minimum grid feed; no IT figure is inferred. |

## Deterministic 10% sample

The 15 new canonical names sorted alphabetically are:

1. BXIA Bordeaux-Lac AI Campus
2. Data Hills Aulnay-sous-Bois Data Center
3. DataOne Eybens Data Center
4. DataOne Villefontaine Data Center
5. Datavest Mâcon Data Center
6. Equinix PA13x Meudon
7. GazelEnergie Saint-Avold Data Center
8. Icade Rungis Data Center
9. Nebius Béthune AI Data Center
10. Penta Infra Saint-Priest Data Center
11. Segro Bonneuil-sur-Marne Data Center
12. Segro Le Bourget Data Center
13. Sesterce Valence AI Data Center
14. Telehouse Cezanne Les Pennes-Mirabeau Campus
15. Thésée Aubergenville Data Center

Using every tenth item starting at position 1, the independently inspected sample is:

- BXIA Bordeaux-Lac AI Campus — the evidence supports a 250 MW IT campus target, EUR 3 billion
  investment, and a separate 380 MW connection context; `planning` is retained.
- Segro Bonneuil-sur-Marne Data Center — the MRAe record supports a 70 MW grid boundary and the
  prefectural authorization supports `permitted`.

## Remaining high-risk claims

| Risk | Project | Evidence boundary | Required follow-up |
| --- | --- | --- | --- |
| HIGH | Nebius Béthune | Active delivery is documented, but the reported July commissioning milestone has no exact acceptance record. | Obtain operator or administrative commissioning confirmation before changing to `operational`. |
| HIGH | Data Hills Aulnay | The MRAe opinion supports capacity but not a final authorization. | Monitor prefectural authorization and construction records. |
| HIGH | Segro Le Bourget | The permit invalidation is reported locally and may lead to a redesigned submission. | Monitor a replacement permit or formal abandonment. |
| HIGH | GazelEnergie Saint-Avold | The 300 MW value is a development ceiling while discussions continue. | Obtain a named developer, land agreement, grid filing, or permit. |
| HIGH | BXIA Bordeaux-Lac | Capacity and investment remain development targets. | Obtain final land, permit, and grid milestones. |
| HIGH | DataOne Eybens and Villefontaine | Public capacity is portfolio-level rather than site-level. | Obtain a per-site capacity allocation. |
| HIGH | Sesterce Valence | The permit is suspended and the eventual legal outcome is unknown. | Monitor the merits decision and any revised authorization. |
| MEDIUM | Penta Infra Saint-Priest | The public consultation is active and 23 MW is only a minimum grid feed. | Monitor the final environmental authorization and exact IT design. |

## Verification results

- All eleven imported evidence CSV files pass strict dry-run validation.
- Reimporting the four newly reviewed datasets creates zero projects, sources, aliases, or claims.
- Database counts match the verified result above.
- Generated Markdown, JSON, and CSV exports contain 68 projects.
- No placeholder exact dates are used for quarter-only or year-only targets.
- `uv sync`: passed.
- `uv run pytest`: 13 passed.
- `uv run ruff check .`: passed.
- `uv run fcw init`: passed.
