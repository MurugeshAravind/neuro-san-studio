"""
ProfileReaderTool (mock / PoC version)

Reads a developer's local profile context file (global.md) and extracts a
small set of structured tags (skills + interests). The RAW markdown text is
stored in sly_data only -- it is never returned as part of the function
result, so it never enters the LLM prompt or the chat stream.

For the hackathon PoC, "reading global.md" is simulated by looking up a
dict of mock file contents instead of hitting a real filesystem/API. Swap
MOCK_PROFILE_DIR for a real file-system or vector lookup post-hackathon.
"""

import os
import re
from typing import Any, Dict, List

from neuro_san.interfaces.coded_tool import CodedTool

MOCK_PROFILE_DIR = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(__file__))),
    "mock_data",
    "profiles",
)

# A tiny hand-rolled taxonomy is enough for a PoC demo. Swap for an
# embedding-similarity lookup for anything beyond the demo.
SKILL_TAXONOMY = [
    "react", "typescript", "graphql", "node.js", "postgresql", "python",
    "pytorch", "nlp", "airflow", "dbt", "accessibility", "design systems",
    "mlops", "vector search", "data pipelines", "api design",
]


class ProfileReaderTool(CodedTool):
    """Reads a mock global.md file and returns structured tags only."""

    def invoke(self, args: Dict[str, Any], sly_data: Dict[str, Any]) -> Any:
        developer_id: str = args.get("developer_id", "")
        raw_text = self._load_mock_profile(developer_id)

        # Raw profile text goes ONLY into sly_data -- it is never returned
        # to the calling agent, so it never reaches an LLM prompt.
        raw_profiles = sly_data.setdefault("raw_profiles", {})
        raw_profiles[developer_id] = raw_text

        tags = self._extract_tags(raw_text)

        return {
            "developer_id": developer_id,
            "tags": tags,
        }

    async def async_invoke(self, args: Dict[str, Any], sly_data: Dict[str, Any]) -> Any:
        return self.invoke(args, sly_data)

    @staticmethod
    def _load_mock_profile(developer_id: str) -> str:
        path = os.path.join(MOCK_PROFILE_DIR, f"{developer_id}_global.md")
        if not os.path.exists(path):
            return ""
        with open(path, "r", encoding="utf-8") as handle:
            return handle.read()

    @staticmethod
    def _extract_tags(raw_text: str) -> List[str]:
        lowered = raw_text.lower()
        found = [skill for skill in SKILL_TAXONOMY if re.search(re.escape(skill), lowered)]
        return found
