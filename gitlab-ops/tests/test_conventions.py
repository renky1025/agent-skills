"""规范校验的回归测试。运行: python3 -m unittest discover -s tests -v"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

from glops import conventions as cv  # noqa: E402


def codes(findings):
    return [f.code for f in findings]


class CommitTests(unittest.TestCase):
    def test_valid_simple(self):
        self.assertEqual(codes(cv.validate_commit("fix: 修复空指针")), [])

    def test_valid_with_scope_and_breaking(self):
        self.assertEqual(codes(cv.validate_commit("feat(qa)!: 移除旧 preset")), [])

    def test_rejects_free_form(self):
        self.assertIn("E_FORMAT", codes(cv.validate_commit("修复了一些问题。")))

    def test_rejects_unknown_type(self):
        self.assertIn("E_TYPE", codes(cv.validate_commit("update: 改点东西")))

    def test_rejects_empty(self):
        self.assertIn("E_EMPTY", codes(cv.validate_commit("   ")))

    def test_rejects_header_too_long(self):
        msg = "feat: " + "很长的描述" * 20
        self.assertIn("E_HEADER_LEN", codes(cv.validate_commit(msg)))

    def test_rejects_trailing_dot(self):
        self.assertIn("E_SUBJECT_DOT", codes(cv.validate_commit("fix: 修正判据。")))

    def test_requires_blank_line_before_body(self):
        msg = "fix: 修正判据\n直接接正文"
        self.assertIn("E_BODY_GAP", codes(cv.validate_commit(msg)))

    def test_accepts_body_after_blank_line(self):
        msg = "fix(qa): 修正判据\n\n原因: 容差过严。\n\nCloses #12"
        self.assertEqual(codes(cv.validate_commit(msg)), [])

    def test_merge_message_allowed_by_default(self):
        msg = "Merge branch 'feat/x' into 'main'"
        self.assertEqual(codes(cv.validate_commit(msg)), [])

    def test_merge_message_rejected_when_disallowed(self):
        msg = "Merge branch 'feat/x' into 'main'"
        self.assertIn("E_AUTO", codes(cv.validate_commit(msg, allow_merge=False)))

    def test_require_issue_ref(self):
        findings = cv.validate_commit("fix: 修正判据", require_issue_ref=True)
        self.assertIn("E_ISSUE_REF", codes(findings))

    def test_require_issue_ref_satisfied(self):
        findings = cv.validate_commit("fix: 修正判据\n\nCloses #7", require_issue_ref=True)
        self.assertEqual(codes(findings), [])

    def test_bad_scope(self):
        self.assertIn("E_SCOPE", codes(cv.validate_commit("feat(QA Qa): x")))

    def test_extract_issue_refs(self):
        self.assertEqual(
            cv.extract_issue_refs("fix: x\n\nCloses #12\nRefs #34"),
            [12, 34],
        )


class BranchTests(unittest.TestCase):
    def test_valid(self):
        self.assertEqual(codes(cv.validate_branch("feat/qa-453-tolerance")), [])

    def test_valid_with_issue_prefix(self):
        self.assertEqual(codes(cv.validate_branch("fix/12-restart-race")), [])

    def test_rejects_protected(self):
        self.assertIn("E_PROTECTED", codes(cv.validate_branch("main")))

    def test_allows_protected_when_asked(self):
        self.assertEqual(codes(cv.validate_branch("main", allow_protected=True)), [])

    def test_rejects_chinese(self):
        self.assertIn("E_BRANCH_CHARSET", codes(cv.validate_branch("feat/修正判据")))

    def test_rejects_single_segment(self):
        self.assertIn("E_BRANCH_SHAPE", codes(cv.validate_branch("mybranch")))

    def test_rejects_bad_prefix(self):
        self.assertIn("E_BRANCH_PREFIX", codes(cv.validate_branch("wip/some-slug")))

    def test_rejects_bad_slug(self):
        self.assertIn("E_BRANCH_SLUG", codes(cv.validate_branch("feat/Some_Slug")))

    def test_rejects_too_many_segments(self):
        self.assertIn("E_BRANCH_SHAPE", codes(cv.validate_branch("feat/a/b")))


class SlugTests(unittest.TestCase):
    def test_slugify_ascii(self):
        self.assertEqual(cv.slugify("Fix Restart Race!!"), "fix-restart-race")

    def test_slugify_chinese_returns_empty(self):
        self.assertEqual(cv.slugify("修正重启竞态"), "")

    def test_suggest_branch_with_issue(self):
        self.assertEqual(
            cv.suggest_branch("Fix Restart Race", issue=12), "feat/12-fix-restart-race"
        )

    def test_suggest_branch_chinese_falls_back_to_issue(self):
        self.assertEqual(cv.suggest_branch("修正重启竞态", issue=12), "feat/12")

    def test_suggest_branch_no_title(self):
        self.assertEqual(cv.suggest_branch("   ", issue=7, kind="fix"), "fix/7")

    def test_suggest_commit(self):
        self.assertEqual(cv.suggest_commit("fix", "qa", "修正判据。"), "fix(qa): 修正判据")


class WidthTests(unittest.TestCase):
    def test_cjk_width(self):
        self.assertEqual(cv.display_width("中文"), 4)
        self.assertEqual(cv.display_width("ab"), 2)


if __name__ == "__main__":
    unittest.main()
