"""
ProximityTool (mock / PoC version)

Simulates finding developers who are physically near the requester (same
floor / same building / same tech park). Raw lat/lon coordinates are read
from mock_data/locations.json and kept in sly_data only. The function
result returned to the agent (and therefore visible to the LLM) contains
only a coarse distance bucket -- never exact coordinates.

Swap _load_locations() for a real badge-swipe, WiFi-AP, or calendar-room
signal post-hackathon; the rest of the agent network does not need to
change.
"""

import json
import os
from typing import Any, Dict, List

from neuro_san.interfaces.coded_tool import CodedTool

LOCATIONS_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.dirname(__file__))),
    "mock_data",
    "locations.json",
)


class ProximityTool(CodedTool):
    """Finds nearby developers from mock location data."""

    def invoke(self, args: Dict[str, Any], sly_data: Dict[str, Any]) -> Any:
        requester_id: str = args.get("requester_id", "")
        locations = self._load_locations()

        # Raw coordinates/floor data live in sly_data only.
        sly_data["locations"] = locations

        requester_loc = locations.get(requester_id)
        if requester_loc is None:
            return {"requester_id": requester_id, "nearby_developers": []}

        nearby: List[Dict[str, Any]] = []
        for dev_id, loc in locations.items():
            if dev_id == requester_id:
                continue
            bucket = self._bucket_for(requester_loc, loc)
            if bucket is not None:
                nearby.append({"developer_id": dev_id, "proximity": bucket})

        return {
            "requester_id": requester_id,
            "nearby_developers": nearby,
        }

    async def async_invoke(self, args: Dict[str, Any], sly_data: Dict[str, Any]) -> Any:
        return self.invoke(args, sly_data)

    @staticmethod
    def _load_locations() -> Dict[str, Any]:
        if not os.path.exists(LOCATIONS_PATH):
            return {}
        with open(LOCATIONS_PATH, "r", encoding="utf-8") as handle:
            data = json.load(handle)
        data.pop("_comment", None)
        return data

    @staticmethod
    def _bucket_for(requester_loc: Dict[str, Any], other_loc: Dict[str, Any]) -> str:
        if requester_loc["building"] != other_loc["building"]:
            return None  # out of scope for this PoC: different tech park
        if requester_loc["floor"] == other_loc["floor"]:
            return "same_floor"
        return "same_building"
