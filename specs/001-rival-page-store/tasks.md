# Tasks: Rival Page Store

**Input**: [spec.md](./spec.md), [plan.md](./plan.md), [research.md](./research.md), [data-model.md](./data-model.md)

## Phase 1: Setup

- [x] T001 Create the uv project in pyproject.toml
- [x] T002 [P] Add .env.example, and ignore .env in .gitignore

## Phase 2: Foundational

- [x] T003 Read links, retailers and item numbers in page_store/links.py (data-model.md `link_id`, `rival`, `url`)
- [x] T004 Write snapshots in page_store/store.py (data-model.md, all columns)

## Phase 3: User Story 1 - Fetch every rival page (P1)

**Independent Test**: `uv run pytest`, then a 5-link live run

- [x] T005 [US1] Fetch one page with retries and error-page checks in page_store/fetcher.py
- [x] T006 [US1] Fetch all links with progress and a final check in page_store/fetch_all.py
- [x] T007 [US1] Test retries, failures, early stops and row counts in tests/test_store.py
- [x] T008 [P] [US1] Write the fetcher prompt in prompts/page_fetcher.md
- [x] T009 [US1] Run 5 links with a real key (all five returned HTTP 404, see research.md)
- [x] T010 [US1] Run all 40 links and push the new folder in store/ (no usable pages, see research.md)
- [x] T019 [US1] Reject pages for an unrelated product in page_store/fetcher.py (data-model.md `product`)

## Phase 4: User Story 2 - Use the supplied November copies (P2)

**Independent Test**: a copy that only shares a link ID is not paired

- [x] T011 [US2] Find why the links and copies won't pair, in research.md
- [x] T012 [US2] Pair by retailer and item number in page_store/import_copies.py
- [x] T013 [US2] Test that a shared ID never pairs a different product in tests/test_store.py
- [x] T014 [US2] Load the copies into store/capture-2026-11-16/
- [x] T017 [US2] Compare every link with every copy by content, in research.md
- [ ] T018 [US2] Apply the seven proposed content matches, if they are accepted

## Phase 5: User Story 3 - Retry only what failed (P3)

**Independent Test**: only failed rows change

- [x] T015 [US3] Add --rerun-failed to page_store/fetch_all.py and test it in tests/test_store.py

## Phase 6: Polish

- [x] T016 Write how to run it, the wait choice and the rule for later stages in README.md

## Dependencies

Phases 1 and 2 come first. The stories are then independent, except that T010 needs T009, and both need a
Firecrawl key on the analyst's computer.
