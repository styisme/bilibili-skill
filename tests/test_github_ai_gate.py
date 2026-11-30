"""github_ai_gate 的离线测试：只测路径、尺寸和 review 绑定，不访问 GitHub。"""

import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "scripts"))
import github_ai_gate as gate  # noqa: E402


class GateTest(unittest.TestCase):
    def test_workflow_is_protected(self):
        self.assertTrue(gate.path_is_protected(".github/workflows/ci.yml"))

    def test_automation_scripts_are_protected(self):
        self.assertTrue(gate.path_is_protected("scripts/github_ai_gate.py"))
        self.assertTrue(gate.path_is_protected("scripts/upstream_sync.py"))

    def test_normal_code_is_allowed(self):
        ok, blocked = gate.safe_paths(["README.md", "scripts/bili.py", "tests/test_helpers.py"])
        self.assertTrue(ok)
        self.assertEqual(blocked, [])

    def test_mixed_protected_path_is_rejected(self):
        ok, blocked = gate.safe_paths(["README.md", ".github/workflows/ci.yml"])
        self.assertFalse(ok)
        self.assertEqual(blocked, [".github/workflows/ci.yml"])

    def test_review_must_match_head(self):
        pr = {"number": 7, "headRefOid": "abc"}
        ok, reasons = gate.check_review({"pr": 7, "head_sha": "def", "decision": "approve"}, pr)
        self.assertFalse(ok)
        self.assertIn("review.head_sha 与当前 head 不一致", reasons)

    def test_size_limit(self):
        self.assertTrue(gate.size_ok({"changedFiles": 2, "additions": 10, "deletions": 5}))
        self.assertFalse(gate.size_ok({"changedFiles": 20, "additions": 10, "deletions": 5}))


if __name__ == "__main__":
    unittest.main()
