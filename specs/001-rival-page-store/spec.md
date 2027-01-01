# Feature Specification: Rival Page Store

**Feature Branch**: `main`

**Created**: 2026-12-31

**Status**: Implemented

**Input**: User description: "One place that holds every Walmart and Target page we're watching. A page
fetcher grabs all 40 rival links. Each link sits right next to a saved copy of that page. If a page won't
load, we keep it anyway and mark that it failed."

This spec was written after the first version of the fetcher, when Spec Kit was added to the project.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Fetch every rival page (Priority: P1)

An analyst runs one command on the links list and gets a dated copy of every page, or a marked failure.

**Why this priority**: Every later stage reads from this store.

**Independent Test**: Run it on a list that mixes good, blocked and missing pages, then count the rows.

**Acceptance Scenarios**:

1. **Given** 40 links, **When** the run ends, **Then** the store has 40 rows, each saved or failed.
2. **Given** a site says "too many requests", **When** it clears within 4 retries, **Then** the page is saved.
3. **Given** a page won't load, **When** the run ends, **Then** its row is marked failed with the reason.

---

### User Story 2 - Use the supplied November copies (Priority: P2)

An analyst loads the copies captured on 16 November 2026 and sees which links they really belong to.

**Why this priority**: They are the only record of Black Friday prices, but a wrong pairing is dangerous.

**Independent Test**: Load a copy that shares a link's ID but shows another product. It must not be paired.

**Acceptance Scenarios**:

1. **Given** a copy of the same retailer and item, **When** loaded, **Then** it sits beside its link.
2. **Given** a copy that only shares the link ID, **When** loaded, **Then** the link is marked failed and
   the reason names the product the copy shows.

---

### User Story 3 - Retry only what failed (Priority: P3)

An analyst reruns the failed links of an earlier run without fetching the good ones again.

**Why this priority**: It saves time and Firecrawl credits, but a full rerun would also work.

**Independent Test**: Rerun a run with one failure. Only that row changes.

**Acceptance Scenarios**:

1. **Given** a run with failures, **When** they are rerun, **Then** saved rows keep their original copies.

### Edge Cases

- The page loads but is empty, an error page or a robot check: failed.
- The link leads to a different item: failed, and the reason says where it landed.
- The address is right but the page sells an unrelated product: failed, and the reason names it.
- The key is rejected or credits run out: fetching stops, and every remaining link is recorded as failed.
- The links list has a blank link: the row is kept and marked failed.
- Two rows share a link ID: the list is refused before anything is fetched.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The store MUST hold exactly one row for every link given.
- **FR-002**: Each saved row MUST point to a copy of the page, stored exactly as received.
- **FR-003**: Each failed row MUST carry a reason.
- **FR-004**: The fetcher MUST retry rate limits only, at most 4 times after the first try, waiting 2, 8, 16,
  then 24 seconds. No wait may be longer than 30 seconds.
- **FR-005**: Every live run MUST request a fresh page, not a cached one.
- **FR-006**: Every run MUST print its progress and waits, then compare links given with rows written and
  list the failures.
- **FR-007**: Users MUST be able to rerun only the failed links of an earlier run.
- **FR-008**: A copy MUST be paired with a link only when the retailer and item number both agree.
- **FR-011**: A page whose title is clearly for an unrelated product MUST be marked failed.
- **FR-009**: A new run MUST NOT overwrite an earlier one, and November copies MUST stay separate from live
  pages.
- **FR-010**: The key MUST be read from the environment and never stored in the repo.

### Key Entities

- **Link**: one row of the links list: its ID, retailer, web address and item number.
- **Page copy**: the text of a page and when it was captured.
- **Snapshot**: one dated set of rows and copies, from a live run or from supplied copies.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 40 links in always gives 40 rows out.
- **SC-002**: No link is ever paired with a different product's page.
- **SC-003**: Every failed row can be understood from its reason alone.
- **SC-004**: A person can run it from the README without editing code.

## Assumptions

- The links list is the authority on which 40 pages we watch, not the supplied copies.
- Deciding match or hold, and reading prices out of pages, belong to later stages.
- No demo mode is needed for people without a key.
