# Search Plan v0.1

## Purpose

Build a minimal, auditable literature set for a confirmed research direction, then generate a gap matrix and stop for human selection of the research question.

## Current Missing Input

The research direction has not been provided yet. Before running search, fill in:

- Research direction
- 5 to 10 core keywords
- Optional seed papers or authors
- Target field or journal family
- Preferred year range

## Planned Search Workflow

1. Convert the research direction into keyword groups:
   - domain terms
   - method terms
   - application terms
   - performance or mechanism terms
2. Search metadata across configured sources:
   - Semantic Scholar for citation graph, related papers, and BibTeX
   - arXiv for open preprints
   - Crossref for DOI validation
   - OpenAlex and Unpaywall for open access status
3. Deduplicate papers by DOI first, then normalized title.
4. Rank candidate papers by relevance, recency, citation context, and availability of legal full text.
5. Download only legal open PDFs:
   - open access publisher PDFs
   - arXiv PDFs
   - author public versions
   - institutional repository versions
   - user-provided PDFs with explicit permission
6. For paywalled or unavailable papers, add entries to the manual retrieval queue with title, authors, year, DOI or URL, source, and reason.
7. Parse each available paper into exactly 10 fields:
   - title
   - year
   - authors
   - doi_or_url
   - research_problem
   - method
   - data_or_simulation
   - main_results
   - limitations
   - possible_gap
8. Build `reports/gap_matrix.md`.
9. Stop and wait for user selection of the research question.

## Initial Search Scope

Default scope after the research direction is confirmed:

- Years: 2019 to 2026
- Target set size: 20 to 40 candidate papers
- Full-text parsed set: 8 to 15 legally available papers
- Manual download queue: all high-value papers that cannot be legally downloaded automatically

## Inclusion Criteria

- Directly related to the confirmed research direction.
- Contains clear method, model, experiment, dataset, or simulation details.
- Has DOI, arXiv ID, or stable URL.
- Preference for review papers, highly cited research papers, recent papers, and papers with available full text.

## Exclusion Criteria

- No stable bibliographic identifier.
- Not related to the confirmed direction after title and abstract screening.
- Full text requires paywall bypass or unauthorized access.
- Pure opinion or news content unless explicitly requested.

## Gap Matrix Rule

Each gap must cite at least 2 related papers as evidence. If fewer than 2 papers support the gap, mark it as `需要人工核查`.

## Stop Condition

The workflow must stop immediately after `reports/gap_matrix.md` is generated. No experiment design, simulation, analysis, report, or manuscript draft should be created until the user confirms the research question.
