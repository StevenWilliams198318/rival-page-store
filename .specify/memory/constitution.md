# Price-check Agent Constitution

## Core Principles

### I. Never a Wrong Match
The system MUST call "match" only when the evidence proves it. Anything unproven MUST be a hold. A hold
costs minutes; copying one fake deal can cost tens of thousands of dollars.

### II. No Link Goes Missing
Every link given MUST have exactly one row in every output, whatever happened to it. A failure MUST be
marked as failed and MUST carry a reason. Every run MUST end by comparing links given with rows written.

### III. Saved Pages Are Evidence
Page text MUST be stored exactly as received, because quotes are checked against it word for word. A new
run MUST NOT change an earlier capture, and copies from different dates MUST be kept apart.

### IV. Prove Which Product a Page Shows
A link and a page MUST be paired only when both the retailer and the retailer's item number agree. A shared
`link_id`, product name or similar URL MUST NOT be treated as proof. The page's own title MUST also fit the
product we expect, because an item number in our list can belong to something else.

### V. Keys Stay Out of the Repo
Keys MUST be read from the environment. They MUST NOT be committed, printed or written to a file by the code.

## Technology Constraints

Python, run with uv. Firecrawl fetches pages and Tenacity retries rate limits. Later stages use OpenRouter,
LangGraph, Pydantic and Streamlit. New dependencies MUST be needed by a requirement in a spec.

## Development Workflow

Each stage goes through Spec Kit: specify, plan, tasks, implement, converge. The tests MUST pass before a
push. Any rule that prevents a wrong match MUST have a test that fails without it.

## Governance

This constitution overrides other practices in this repo. An amendment MUST be made in this file with a new
version: major for removing or redefining a principle, minor for adding one, patch for wording. Every plan
MUST include a check against these principles.

**Version**: 1.1.0 | **Ratified**: 2026-12-31 | **Last Amended**: 2027-01-01
