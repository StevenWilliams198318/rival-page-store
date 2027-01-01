# Tasks: Price Fields Table

**Input**: [spec.md](./spec.md), [plan.md](./plan.md), [research.md](./research.md), [data-model.md](./data-model.md)

## Phase 1: Setup

- [x] T001 Add pydantic and httpx in pyproject.toml, and the key names in .env.example
- [x] T002 [P] List the fake deal traps in fake-deal-traps.md
- [x] T003 [P] Write prompts/field_extractor.md and prompts/read_page.md

## Phase 2: Foundational

- [x] T004 Write the 40 copies to store/copies-2026-11-16/ with price_table/pages.py
- [x] T005 Write the answer sheet by reading the pages, in tests/expected_price_fields.csv

## Phase 3: User Stories 1 and 2 - Four proven facts, no fake deals (P1)

**Independent Test**: `uv run pytest`, then the 3-page trial

- [x] T006 [US1] Define the form in price_table/models.py
- [x] T007 [US1] [US2] Check every quote and value in price_table/checks.py (data-model.md, checks)
- [x] T008 [US1] Write the table and its README in price_table/extract.py
- [x] T009 [US2] Test every trap and wrong quote in tests/test_price_table.py

## Phase 4: User Story 4 - Keep going when a limit runs out (P2)

**Independent Test**: a service that stops partway still gives 40 rows

- [x] T010 [US4] Switch services in order in price_table/models.py
- [x] T011 [US4] Test every reason to switch in tests/test_price_table.py

## Phase 5: User Story 3 - Test small, then check odd rows (P2)

**Independent Test**: 3 pages give 3 rows and leave the real table alone

- [x] T012 [US3] Add trial, flagged-only and resume runs in price_table/extract.py
- [x] T013 [US3] Compare a table with the answer sheet in price_table/compare.py
- [x] T014 [US3] Run the 3 trial pages with a real key (see research.md)
- [x] T016 [US4] Limit each answer to 90 seconds in price_table/models.py
- [x] T015 [US3] Run all 40, compare, check 5 random rows by hand, and push the table
- [x] T017 [US4] Drop Z.ai after its trial in price_table/models.py
