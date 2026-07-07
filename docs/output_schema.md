# Clauder — output schema & worked example

## Final structured output (from `compatibility_recommendation_agent`)

```json
{
  "requester_id": "string",
  "match": {
    "developer_id": "string",
    "score": 0.0,
    "shared_tags": ["string"],
    "proximity": "same_floor | same_building"
  },
  "github_suggestion": "string",
  "in_person_suggestion": "string"
}
```

- `score` is a deterministic Jaccard similarity over extracted tags (0–1),
  computed by `CompatibilityScoringTool` — never invented by the LLM.
- `proximity` only ever takes the values the mock `ProximityTool` produces:
  `same_floor` or `same_building`. Developers in a different building are
  filtered out before reaching this agent.
- No raw profile text and no coordinates ever appear in this object — trace
  the HOCON `allow` blocks and the two coded tools to confirm that raw data
  only ever touches `sly_data`.

## Worked example with the bundled mock data

Requester: `dev001` (Alex — React/TypeScript/GraphQL/accessibility, Tech
Park A, floor 4).

1. **Proximity Routing Agent** → `ProximityTool` finds `dev002` and
   `dev004` on the same floor; `dev003` is filtered out (different tech
   park).
2. **Profile Scoping Agent** → `ProfileReaderTool` returns tags for
   `dev001`, `dev002`, `dev004` (never the raw markdown).
3. **Compatibility & Recommendation Agent** → `CompatibilityScoringTool`
   scores `dev001` vs `dev002` (shared: `typescript`, `graphql`)
   higher than `dev001` vs `dev004` (no shared tags), then drafts the
   recommendation.

Expected shape of the result:

```json
{
  "requester_id": "dev001",
  "match": {
    "developer_id": "dev002",
    "score": 0.25,
    "shared_tags": ["graphql", "typescript"],
    "proximity": "same_floor"
  },
  "github_suggestion": "Open a PR against org/content-graphql-api adding a design-system-aware example query, and ask Priya for a schema review.",
  "in_person_suggestion": "You're both on floor 4 — grab 15 minutes to walk through the v2 GraphQL migration guide together."
}
```

(The narrative wording may vary slightly by LLM run; the score,
shared_tags, and proximity are deterministic given the mock data above.)

## Demo talking point (privacy)

Point the judges at `coded_tools/clauder/profile_reader_tool.py` and
`proximity_tool.py`: raw markdown and raw coordinates are written into
`sly_data`, and only derived tags / proximity buckets are ever `return`ed
from `invoke()`. That's the mechanism — not a claim — that keeps this
"privacy-preserving."

