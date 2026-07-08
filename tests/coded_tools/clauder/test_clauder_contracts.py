import ast
import json
import re
import sys
import types
import unittest
from pathlib import Path

try:
    from neuro_san.interfaces.coded_tool import CodedTool as _CodedTool
except ModuleNotFoundError:
    neuro_san_module = types.ModuleType("neuro_san")
    interfaces_module = types.ModuleType("neuro_san.interfaces")
    coded_tool_module = types.ModuleType("neuro_san.interfaces.coded_tool")

    class _CodedTool:
        pass

    coded_tool_module.CodedTool = _CodedTool
    sys.modules["neuro_san"] = neuro_san_module
    sys.modules["neuro_san.interfaces"] = interfaces_module
    sys.modules["neuro_san.interfaces.coded_tool"] = coded_tool_module

from coded_tools.clauder.compatibility_scoring_tool import CompatibilityScoringTool
from coded_tools.clauder.profile_reader_tool import ProfileReaderTool
from coded_tools.clauder.proximity_tool import ProximityTool


ROOT = Path(__file__).resolve().parents[3]
CLAUDER_HOCON = ROOT / "registries" / "clauder.hocon"
PROFILES_DIR = ROOT / "mock_data" / "profiles"
LOCATIONS_PATH = ROOT / "mock_data" / "locations.json"


def _clauder_text():
    return CLAUDER_HOCON.read_text(encoding="utf-8")


def _tool_block(name):
    text = _clauder_text()
    name_index = text.index(f'"name": "{name}"')
    start = text.rfind("{", 0, name_index)
    depth = 0
    in_string = False
    escaped = False
    for index in range(start, len(text)):
        char = text[index]
        if in_string:
            if escaped:
                escaped = False
            elif char == "\\":
                escaped = True
            elif char == '"':
                in_string = False
            continue
        if char == '"':
            in_string = True
        elif char == "{":
            depth += 1
        elif char == "}":
            depth -= 1
            if depth == 0:
                return text[start : index + 1]
    raise ValueError(f"No complete tool block for {name}")


def _required_args(tool_block):
    required_index = tool_block.index('"required"')
    start = tool_block.index("[", required_index)
    end = tool_block.index("]", start)
    required_text = tool_block[start:end]
    return set(re.findall(r'"([^"]+)"', required_text))


def _args_get_names(module_path):
    tree = ast.parse(module_path.read_text(encoding="utf-8"))
    names = set()
    for node in ast.walk(tree):
        if not isinstance(node, ast.Call):
            continue
        if not isinstance(node.func, ast.Attribute) or node.func.attr != "get":
            continue
        if not isinstance(node.func.value, ast.Name) or node.func.value.id != "args":
            continue
        if node.args and isinstance(node.args[0], ast.Constant):
            names.add(node.args[0].value)
    return names


class TestClauderContracts(unittest.TestCase):
    def test_profile_reader_returns_tags_only_and_keeps_raw_profile_in_sly_data(self):
        sly_data = {}

        result = ProfileReaderTool().invoke({"developer_id": "dev001"}, sly_data)

        self.assertEqual(result["developer_id"], "dev001")
        self.assertIn("tags", result)
        self.assertIn("raw_profiles", sly_data)
        self.assertIn("Alex Kumar", sly_data["raw_profiles"]["dev001"])
        result_text = json.dumps(result).lower()
        self.assertNotIn("alex kumar", result_text)
        self.assertNotIn("display_name", result_text)
        self.assertNotIn("current focus", result_text)

    def test_proximity_returns_only_ids_and_buckets_and_keeps_locations_in_sly_data(self):
        sly_data = {}

        result = ProximityTool().invoke({"requester_id": "dev001"}, sly_data)

        self.assertEqual(result["requester_id"], "dev001")
        self.assertTrue(result["nearby_developers"])
        self.assertIn("locations", sly_data)
        self.assertEqual(sly_data["locations"]["dev001"]["lat"], 12.9716)
        for candidate in result["nearby_developers"]:
            self.assertEqual(set(candidate), {"developer_id", "proximity"})
            self.assertIn(candidate["proximity"], {"same_floor", "same_building"})
        result_text = json.dumps(result).lower()
        self.assertNotIn("lat", result_text)
        self.assertNotIn("lon", result_text)
        self.assertNotIn("tech park", result_text)
        self.assertNotIn("building", result_text)

    def test_compatibility_score_is_bounded_integer_with_shared_interests(self):
        result = CompatibilityScoringTool().invoke(
            {
                "profile_a_tags": ["react", "typescript", "graphql", "accessibility", "design systems"],
                "profile_b_tags": ["node.js", "typescript", "graphql", "postgresql", "api design"],
            },
            {},
        )

        self.assertEqual(
            result,
            {
                "compatibility_score": 25,
                "shared_interests": ["graphql", "typescript"],
            },
        )
        self.assertIsInstance(result["compatibility_score"], int)
        self.assertGreaterEqual(result["compatibility_score"], 0)
        self.assertLessEqual(result["compatibility_score"], 100)

    def test_frontman_contract_keeps_proximity_before_profile_scoping(self):
        instructions = _tool_block("clauder_frontman")

        self.assertLess(
            instructions.index("call proximity_routing_agent"),
            instructions.index("call profile_scoping_agent"),
        )
        self.assertIn("never ask for or repeat raw profile file text", instructions)

    def test_hocon_schema_matches_coded_tool_arg_keys(self):
        expected_modules = {
            "ProfileReaderTool": ROOT / "coded_tools" / "clauder" / "profile_reader_tool.py",
            "ProximityTool": ROOT / "coded_tools" / "clauder" / "proximity_tool.py",
            "CompatibilityScoringTool": ROOT / "coded_tools" / "clauder" / "compatibility_scoring_tool.py",
        }

        for tool_name, module_path in expected_modules.items():
            with self.subTest(tool_name=tool_name):
                tool_block = _tool_block(tool_name)
                required = _required_args(tool_block)
                args_get_names = _args_get_names(module_path)
                self.assertEqual(required, args_get_names)
                for required_name in required:
                    self.assertIn(f'"{required_name}"', tool_block)

    def test_hocon_class_paths_include_clauder_package(self):
        expected_class_paths = {
            "ProfileReaderTool": "clauder.profile_reader_tool.ProfileReaderTool",
            "ProximityTool": "clauder.proximity_tool.ProximityTool",
            "CompatibilityScoringTool": "clauder.compatibility_scoring_tool.CompatibilityScoringTool",
        }

        for tool_name, class_path in expected_class_paths.items():
            with self.subTest(tool_name=tool_name):
                self.assertIn(f'"class": "{class_path}"', _tool_block(tool_name))

    def test_clauder_metadata_contains_demo_sample_queries(self):
        text = _clauder_text()

        self.assertIn('"metadata"', text)
        self.assertIn('"privacy"', text)
        self.assertIn('"sample_queries"', text)
        self.assertGreaterEqual(text.count("who should I collaborate"), 1)
        self.assertIn("dev001", text)

    def test_final_schema_terms_are_present_in_compatibility_agent(self):
        instructions = _tool_block("compatibility_recommendation_agent")

        for term in ["compatibility_score", "shared_interests", "collaboration", "reveal_on_consent"]:
            self.assertIn(term, instructions)
        for forbidden in ["raw profile text", "raw coordinates", "contact handles"]:
            self.assertIn(forbidden, instructions)

    def test_mock_profile_ids_match_location_ids(self):
        locations = json.loads(LOCATIONS_PATH.read_text(encoding="utf-8"))
        locations.pop("_comment", None)
        location_ids = set(locations)
        profile_ids = {path.name.removesuffix("_global.md") for path in PROFILES_DIR.glob("*_global.md")}

        self.assertEqual(profile_ids, location_ids)
        for path in PROFILES_DIR.glob("*_global.md"):
            developer_id = path.name.removesuffix("_global.md")
            profile_text = path.read_text(encoding="utf-8")
            self.assertIn(f"developer_id: {developer_id}", profile_text)
