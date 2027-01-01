# Feature Specification: Price Fields Table

**Feature Branch**: `002-price-fields-table`

**Created**: 2027-01-01

**Status**: Approved on 2027-01-01. Built and tested with fake models; not yet run with a real key.

**Input**: User description: "Build the price fields table. It turns every rival page we saved into four
facts: the price, whether it's in stock, the pack size, and whether it's for members only. Every fact comes
with a quoted line from the page. Run on all 40 saved pages, with a column that says which file each row came
from."

## User Scenarios & Testing *(mandatory)*

### User Story 1 - See four proven facts for every page (Priority: P1)

An analyst opens one table on GitHub. Each row is one saved page, with its price, stock, pack size and
members-only answer, and the line on the page that proves each one.

**Why this priority**: The match or hold decision reads this table, so a wrong fact can become a wrong match.

**Independent Test**: Run it on the 40 November copies and compare the rows with the pages by eye.

**Acceptance Scenarios**:

1. **Given** a normal product page, **When** it is read, **Then** the row has four facts, each with a quote
   that is on that page word for word.
2. **Given** a quote that is not on the page, **When** the row is checked, **Then** that fact is left blank
   and the row is flagged.
3. **Given** a page that failed to load, **When** the table is built, **Then** its row is kept, with no facts,
   and marked failed with the reason.

---

### User Story 2 - Don't fall for a fake deal (Priority: P1)

An analyst can trust that the price column never holds a members-only price, an old price, a saving or a
price for one item out of a pack.

**Why this priority**: These are the traps found in the [saved pages](./fake-deal-traps.md).

**Independent Test**: Run the 12 trap pages and compare them with the answers in that list.

**Acceptance Scenarios**:

1. **Given** a page with a members-only price and an everyday price, **When** it is read, **Then** the price
   is the everyday one, members only is "yes", and its quote shows the members-only price.
2. **Given** a 2-pack that also shows a price each, **When** it is read, **Then** the price is for the whole
   pack and the pack size is 2.
3. **Given** a page that shows a price but is sold out, **When** it is read, **Then** in stock is "no".

---

### User Story 3 - Test small, then check the odd rows (Priority: P2)

An analyst tries 3 pages first, then runs all 40, and is told which rows to look at.

**Why this priority**: It finds mistakes before the full run, and saves the free daily requests.

**Independent Test**: Run 3 pages and get exactly 3 rows and a list of flagged ones.

**Acceptance Scenarios**:

1. **Given** 3 chosen pages, **When** the run ends, **Then** the table has 3 rows.
2. **Given** a full run, **When** it ends, **Then** it lists every flagged row with its reason, and 5 random
   rows to check by hand.

---

### User Story 4 - Keep going when a free limit runs out (Priority: P2)

An analyst's run carries on with the next service when one stops, without losing pages already read.

**Why this priority**: The morning price update can't wait for a limit to reset, but a full run normally fits in
one service's free limit.

**Independent Test**: Make the first service refuse partway through a run. All 40 rows are still written, and each
says which service and model read it.

**Acceptance Scenarios**:

1. **Given** a service's daily limit runs out after 2 batches, **When** the run continues, **Then** the first 10
   pages keep their rows and the next service reads the rest.
2. **Given** a service has no key, **When** its turn comes, **Then** it is skipped and the run says so.
3. **Given** a quote fails a check, **When** the row is written, **Then** it is flagged, and no other service is asked.

### Edge Cases

- The page doesn't state a fact: the fact is blank and the row is flagged. It is never guessed.
- The answers for two pages get swapped: the quotes won't be on the other page, so both are flagged.
- The model skips a page or returns one we didn't send: the missing page is flagged and the extra one dropped.
- The title and the page's own count disagree on pack size: the fact is blank and the row is flagged.
- The price is more than 50% below the old price: the fact is kept, and the row is flagged for a look.
- Every service has stopped: pages not read yet are marked failed, and can be run again later.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The table MUST have exactly one row for every page given, including pages that failed to load.
- **FR-002**: Every row MUST name the file it came from, and the page's own link and item number.
- **FR-003**: Each row MUST have price, in stock, pack size and members only, each with its own quote.
- **FR-004**: Every quote MUST be one complete line of that page, word for word. This MUST be checked by code,
  not by the model.
- **FR-005**: Each value MUST agree with its own quote. If not, the value and quote are blank and the row is
  flagged.
- **FR-006**: The price MUST be the total that any shopper pays today for the whole pack. It MUST NOT be a
  members-only price, an old price, a saving or a price each.
- **FR-007**: Members only MUST be "yes" when the page shows a members-only price, with that line as its quote.
  When it is "no", the quote is the everyday price line, and code MUST confirm that no membership wording
  appears anywhere on the page.
- **FR-008**: A fact the page doesn't state MUST be blank and flagged.
- **FR-009**: Users MUST be able to run chosen pages only, and to run only the flagged or failed rows again.
- **FR-010**: The run MUST end by comparing pages given with rows written, and list every row to check.
- **FR-011**: Keys MUST be read from the environment and never stored in the repo or printed.
- **FR-012**: Saved pages MUST NOT be changed.
- **FR-013**: When a service can't continue, the run MUST move to the next one in a fixed order, starting with the
  batch that failed, and MUST keep every page already read.
- **FR-014**: Every row read by a model MUST name the service and model that read it.
- **FR-015**: The same checks MUST apply to every model, and a failed check MUST NOT cause a switch.
- **FR-016**: Each switch MUST be printed with its reason.
- **FR-017**: A second key for the same service MUST be used only if the first is rejected, never to get past a limit.
- **FR-018**: Users MUST be able to choose one service for a run, to test it.

### Key Entities

- **Saved page**: one November copy, with its file name, link, item number and capture time.
- **Fact**: a value and the line that proves it.
- **Row**: one saved page, its four facts, and its status: `ok`, `check` or `failed`.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: 40 pages in gives 40 rows out.
- **SC-002**: Every quote in the table is found word for word in the file its row names.
- **SC-003**: All 12 trap pages match the answers in the trap list.
- **SC-004**: The 38 readable pages match an answer sheet written by reading them, or are flagged.
- **SC-005**: An analyst can find the page behind any row from its file name alone.
- **SC-006**: If one service stops partway, the run still gives 40 rows, and no finished page is read again.

## Assumptions

- "All 40 saved pages" means the 40 copies from 16 November 2026. The live run of 1 January 2027 has no usable
  page. Two of the 40 copies are error pages, so at most 38 rows can hold facts.
- Each row describes the page itself. The `RL-` number on a copy is only a label and is never used to join it
  to our links list, because 36 of the 40 labels point to a different product.
- This table doesn't compare with Amazon or call match or hold. That is the next stage. Only 4 of these pages
  are the same listing as one of our links, so that stage still needs an answer on which pages to use.
- The next stage must also check size, model, colour and seller. They are not among the four facts.
