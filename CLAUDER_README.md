# Clauder — Neuro SAN Studio PoC

Privacy-preserving, proximity-aware developer matchmaker. Hardcoded mock
data throughout — built for a hackathon demo, not production.

## What's in here

```
registries/
  clauder.hocon                 <- the agent network definition
coded_tools/clauder/
  profile_reader_tool.py        <- reads mock global.md, returns tags only
  proximity_tool.py             <- simulates nearby-dev lookup, returns buckets only
  compatibility_scoring_tool.py <- deterministic tag-overlap scoring
mock_data/
  profiles/dev00X_global.md     <- 4 mock developer profile files
  locations.json                <- 4 mock floor/building/lat/lon entries
docs/
  output_schema.md              <- JSON schema + a worked example
```

## Installing into neuro-san-studio

1. Clone `cognizant-ai-lab/neuro-san-studio` and set up its virtualenv per
   its own README.
2. Copy this repo's `registries/clauder.hocon` into that project's
   `registries/` folder.
3. Copy this repo's `coded_tools/clauder/` folder into that project's
   `coded_tools/` folder (so the final path is
   `coded_tools/clauder/*.py`).
4. Copy this repo's `mock_data/` folder into that project's root (the
   coded tools locate it relative to their own file location — see the
   `MOCK_PROFILE_DIR` / `LOCATIONS_PATH` constants if you move things
   around).
5. Add `"clauder.hocon": true` to `registries/manifest.hocon` alongside the other
   registered networks.
6. Run the all-in-one launcher (`python -m run` or your project's
   equivalent) and open NSFlow at `http://127.0.0.1:4173`. Select
   `clauder` from the network list.
7. Try one of the canned demo prompts:
   - *"I'm dev001, who should I collaborate with nearby?"*
   - *"Find a local collaborator for dev002 and explain the match as JSON."*
   - *"I'm dev004, show me the best nearby developer match without exposing private profile text."*

## Known gaps to flag to judges up front (don't let them find these first)

- **`allow` block syntax**: the `sly_data` allow blocks in the HOCON follow
  the documented pattern (agents declare which sly_data keys may cross a
  boundary), but the exact field names should be checked against whatever
  neuro-san version you install — that detail was the one part of this
  config not confirmed against a live install.
- **No real embeddings**: tag extraction is a hardcoded keyword list, not
  a real semantic model. Fine for a PoC; call it out proactively as the
  first thing you'd swap for a production version.
- **No real location signal**: `locations.json` stands in for a future
  WiFi-AP / badge-swipe / calendar-room feed.

