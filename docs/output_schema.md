# Clauder output schema and worked example

## Final structured output

`compatibility_recommendation_agent` returns only this JSON object:

```json
{
  "query_developer": "string",
  "matches": [
    {
      "developer_id": "string",
      "proximity": "same_floor | same_building",
      "compatibility_score": 0,
      "shared_interests": ["string"],
      "rationale": "string",
      "collaboration": {
        "github": "string",
        "in_person": "string"
      }
    }
  ],
  "reveal_on_consent": ["contact_handle", "desk_location"]
}
```

- `compatibility_score` is a deterministic Jaccard similarity over extracted tags, scaled to an integer from 0 to 100 by `CompatibilityScoringTool`.
- `shared_interests` also comes from `CompatibilityScoringTool`; the LLM may explain those overlaps, but it must not invent them.
- `proximity` only ever takes the values produced by `ProximityTool`: `same_floor` or `same_building`.
- No raw profile text, raw coordinates, contact handles, names, or exact desk/floor values appear in the output. Identifying fields are represented only by the consent-gated `reveal_on_consent` list.

## Worked example with the bundled mock data

Requester: `dev001` (React/TypeScript/GraphQL/accessibility, Tech Park A, floor 4).

1. `proximity_routing_agent` calls `ProximityTool` and finds `dev002` and `dev004` nearby; `dev003` is filtered out because it is in a different building.
2. `profile_scoping_agent` calls `ProfileReaderTool` only for `dev001`, `dev002`, and `dev004`, returning tags without raw markdown.
3. `compatibility_recommendation_agent` calls `CompatibilityScoringTool` for each nearby candidate, ranks by score, and writes grounded collaboration suggestions.

Expected shape of the result:

```json
{
  "query_developer": "dev001",
  "matches": [
    {
      "developer_id": "dev002",
      "proximity": "same_floor",
      "compatibility_score": 25,
      "shared_interests": ["graphql", "typescript"],
      "rationale": "The strongest overlap is around graphql and typescript work.",
      "collaboration": {
        "github": "Open a shared issue or PR review around the GraphQL API migration.",
        "in_person": "Use the same-floor proximity for a short pairing session."
      }
    },
    {
      "developer_id": "dev004",
      "proximity": "same_floor",
      "compatibility_score": 0,
      "shared_interests": [],
      "rationale": "No extracted interests overlap, so this is a weak nearby match.",
      "collaboration": {
        "github": "Defer GitHub collaboration until a concrete shared topic appears.",
        "in_person": "A brief intro could still uncover dashboard or data-pipeline needs."
      }
    }
  ],
  "reveal_on_consent": ["contact_handle", "desk_location"]
}
```

The exact recommendation wording may vary by LLM run. The developer IDs, proximity buckets, compatibility scores, and shared interests are deterministic given the bundled mock data.

## Demo talking point

Point judges at `coded_tools/clauder/profile_reader_tool.py` and `coded_tools/clauder/proximity_tool.py`: raw markdown and raw coordinates are written into `sly_data`, and only derived tags or proximity buckets are returned from `invoke()`.
