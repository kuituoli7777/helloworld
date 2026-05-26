# Agent Research Workflow

Minimal viable research workflow for running a human-in-the-loop loop:

1. Input research direction
2. Search papers
3. Download only legally available open papers
4. Parse and summarize papers into a fixed evidence schema
5. Generate a gap matrix
6. Stop for human confirmation of the research question
7. Design a minimal simulation experiment
8. Stop for human confirmation of the experiment plan
9. Run simulation scripts
10. Analyze data
11. Generate result report and manuscript draft

## Current Status

This repository currently contains the MVP scaffold, source policy, search plan, report templates, log files, and stage scripts. The workflow must stop here until the research direction and search scope are confirmed.

## Directory Layout

```text
agent-research-workflow/
├── config/
├── data/raw_papers/
├── data/parsed_papers/
├── data/simulations/
├── data/processed/
├── data/figures/
├── reports/
├── scripts/
└── logs/
```

## Evidence And Download Rules

- Do not bypass paywalls.
- Download only open access PDFs, arXiv papers, author public versions, institutional repository copies, or files explicitly provided with permission.
- For papers that cannot be legally downloaded, record title, authors, year, DOI or URL, source, and reason for manual retrieval.
- Every downloaded paper must record title, authors, year, DOI or URL, source, and download time.
- Each parsed paper must use exactly these 10 fields:
  - `title`
  - `year`
  - `authors`
  - `doi_or_url`
  - `research_problem`
  - `method`
  - `data_or_simulation`
  - `main_results`
  - `limitations`
  - `possible_gap`
- Every gap must cite at least 2 related papers as evidence. If evidence is insufficient, mark it as `需要人工核查`.
- The manuscript draft may only use saved literature evidence and saved experiment results.

## Human Approval Gates

- After generating `reports/gap_matrix.md`, stop and wait for the user to choose a research question.
- After generating `reports/experiment_plan.md`, stop and wait for the user to approve the experiment.
- Before running any simulation, show parameters, command, input files, and estimated runtime.

## Preferred Integrations

- `paper-search-mcp`: paper search, legal open PDF discovery and download, full-text reading.
- `semantic-scholar-mcp`: citation graph, related papers, BibTeX metadata.
- Scientific Agent Skills: install only skills relevant to the confirmed research direction.

## First Run

1. Edit `config/project.yaml` and set `research_direction`.
2. Review `config/sources.yaml`.
3. Confirm or revise `reports/search_plan.md`.
4. Only then start implementing and running the search scripts.

## Script Stages

The scripts are intentionally conservative scaffold scripts. They create logs and placeholder outputs, but do not perform external searches, downloads, parsing, or simulations until the research direction and approvals are provided.

```text
scripts/01_search_papers.py
scripts/02_download_papers.py
scripts/03_parse_and_summarize.py
scripts/04_build_gap_matrix.py
scripts/05_design_experiment.py
scripts/06_run_simulation.py
scripts/07_analyze_results.py
scripts/08_write_draft.py
```
