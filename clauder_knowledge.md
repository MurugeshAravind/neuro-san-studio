# Clauder — project knowledge doc

Privacy-preserving, agentic developer matchmaker. Internal corporate
hackathon PoC built on Cognizant's Neuro SAN Studio (multi-agent
orchestration, HOCON config, NSFlow UI). This doc is a self-contained
summary of everything decided so far — hand it to Claude Code as context
when working inside the `clauder_poc/` folder.

## 1. What Clauder does

Given a requesting developer's id, the system:
1. Finds other developers who are physically nearby (same floor / same
   building / same tech park).
2. Extracts each person's skills/interests from their local profile
   context file (`global.md`) — semantically, not just keyword-matching
   raw text into a prompt.
3. Scores compatibility between the requester and each nearby candidate.
4. Returns ranked matches with grounded rationale plus GitHub and in-person
   collaboration ideas.

## 2. Why this is a strong hackathon entry (judge's view)

- **Concept**: fresh angle — physical proximity + semantic profile
  matching — versus the usual "chatbot over docs" hackathon demo.
- **Platform fit**: genuinely uses Neuro SAN Studio's differentiator.
  `sly_data` is the mechanism that makes "privacy-preserving" a technical
  fact instead of a marketing claim: raw profile text and raw coordinates
  travel through `sly_data`, never through an LLM prompt. Only *derived*
  signals (tags, proximity buckets, a numeric score) ever reach the LLM.
- **Feasibility**: hardcoded mock data + a simulated location tool is the
  right scope for a PoC — it demos orchestration and reasoning, not infra.
- **Questions to expect from judges** (have answers ready):
  - What happens when a profile is sparse/vague? → return empty tags,
    don't guess.
  - Why multi-agent instead of one big prompt? → separation of concerns,
    each agent independently testable, `sly_data` boundaries only make
    sense per-agent.
  - How would proximity really be sourced in production? → WiFi AP, badge
    swipe, calendar room booking (not built, just have the answer ready).
  - What stops this from being creepy? → lead with the privacy
    architecture before they ask.

## 3. Agent network topology

```
                     ┌─────────────────────────┐
                     │   Frontman coordinator   │
                     │  routes & merges output  │
                     └────────────┬─────────────┘
                    ┌─────────────┴─────────────┐
        ┌───────────▼───────────┐   ┌───────────▼────────────┐
        │  Profile scoping      │   │  Proximity routing      │
        │  agent (tags only)    │   │  agent (buckets only)   │
        └───────────┬───────────┘   └───────────┬────────────┘
                    └─────────────┬─────────────┘
                     ┌────────────▼─────────────┐
                     │ Compatibility & match     │
                     │ agent (scores, drafts     │
                     │ recommendation)           │
                     └────────────┬─────────────┘
                                  │
                     ┌────────────▼─────────────┐
                     │ Recommended collab action │
                     └───────────────────────────┘
```

Four LLM-based agents, three coded tools:

| Agent | Calls | Coded tool | What the tool hides from the LLM |
|---|---|---|---|
| `clauder_frontman` | the 3 agents below | — | — |
| `profile_scoping_agent` | `ProfileReaderTool` | reads mock `global.md` | raw markdown text (kept in `sly_data`) |
| `proximity_routing_agent` | `ProximityTool` | reads mock `locations.json` | raw lat/lon coordinates (kept in `sly_data`) |
| `compatibility_recommendation_agent` | `CompatibilityScoringTool` | Jaccard tag overlap | nothing sensitive — but the *score* is deterministic, not LLM-guessed |

## 4. Repo layout (inside `clauder_poc.zip`)

```
registries/
  clauder.hocon                 <- the agent network definition
coded_tools/clauder/
  profile_reader_tool.py        <- reads mock global.md, returns tags only
  proximity_tool.py             <- simulates nearby-dev lookup, returns buckets only
  compatibility_scoring_tool.py <- deterministic tag-overlap scoring
mock_data/
  profiles/dev00X_global.md     <- 4 mock developer profile files
  locations.json                 <- 4 mock floor/building/lat/lon entries
docs/
  output_schema.md              <- JSON schema + worked example
README.md                        <- setup instructions
```

Mock personas (all fake):
- `dev001` Alex — React/TypeScript/GraphQL/accessibility, Tech Park A floor 4. **Requester in the demo.**
- `dev002` Priya — Node.js/GraphQL/PostgreSQL, Tech Park A floor 4. Shares `typescript` and `graphql` with Alex → best match.
- `dev003` Sam — Python/PyTorch/NLP, Tech Park B floor 9. Would be a decent semantic match but is filtered out by proximity (different building) — this is the demo's "look, proximity actually matters" moment.
- `dev004` Jordan — Python/Airflow/dbt, Tech Park A floor 4. Nearby but low tag overlap with Alex → lower score.

## 5. Output contract

`compatibility_recommendation_agent` must return exactly this JSON shape,
no extra prose:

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

`compatibility_score` is an integer from 0 to 100, and
`shared_interests` come from `CompatibilityScoringTool` (Jaccard
similarity scaled to 100), never invented by the LLM. `proximity` only ever
takes the values `ProximityTool` produces. Names, contact handles, exact
desk/floor values, raw profile text, and raw coordinates stay out of the
JSON.

## 6. Known gaps / things to flag proactively

- **`allow` / `sly_data` field names in the HOCON**: written from the
  documented pattern (agents declare which `sly_data` keys may cross a
  boundary — back to the client, or to a downstream agent), but the exact
  key names weren't verified against a live `neuro-san` install. Check
  this first if the network fails to load or behaves unexpectedly around
  `sly_data`.
- **Tag extraction is a hardcoded keyword list** (`SKILL_TAXONOMY` in
  `profile_reader_tool.py`), not a real embedding/semantic model. Fine for
  a PoC; call it out as the first thing to swap for production.
- **Location data is fully mocked** (`locations.json`). Stands in for a
  future WiFi-AP / badge-swipe / calendar-room feed.
- **No fourth agent existed in the original ask** — the
  `compatibility_recommendation_agent` was added on top of the
  originally-specified three (Frontman, Profile Scoping, Proximity
  Routing) to keep the Frontman a thin router instead of also doing
  scoring and copywriting.

## 7. Next steps not yet done

- Run the network for real in NSFlow and capture an actual trace/screenshot.
- Verify the `allow` block syntax against the installed `neuro-san` version's reference docs.
- Consider adding a `manifest.hocon` entry snippet (not yet written) —
  ask Claude Code to check the installed project's existing
  `registries/manifest.hocon` and add `"clauder"` to it in the same style
  as the other entries.

