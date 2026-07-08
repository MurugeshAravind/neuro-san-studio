"""
CompatibilityScoringTool (mock / PoC version)

Deterministically scores compatibility between two developers based on
overlap of their extracted skill/interest tags (Jaccard similarity). This
keeps the actual score reproducible and testable -- the LLM's job is only
to turn the (compatibility_score, shared_interests) result into a
human-readable suggestion, not to invent the number itself.
"""

from typing import Any, Dict, List

from neuro_san.interfaces.coded_tool import CodedTool


class CompatibilityScoringTool(CodedTool):
    """Scores tag overlap between two developer profiles."""

    def invoke(self, args: Dict[str, Any], sly_data: Dict[str, Any]) -> Any:
        tags_a: List[str] = [t.lower() for t in args.get("profile_a_tags", [])]
        tags_b: List[str] = [t.lower() for t in args.get("profile_b_tags", [])]

        set_a, set_b = set(tags_a), set(tags_b)
        shared = sorted(set_a & set_b)
        union = set_a | set_b

        score = round((len(shared) / len(union)) * 100) if union else 0

        return {
            "compatibility_score": score,
            "shared_interests": shared,
        }

    async def async_invoke(self, args: Dict[str, Any], sly_data: Dict[str, Any]) -> Any:
        return self.invoke(args, sly_data)
