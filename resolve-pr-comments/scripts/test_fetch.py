import contextlib
import io
import subprocess
import sys
import unittest
from unittest.mock import patch

import fetch


def page(nodes, cursor=None):
    return {"nodes": nodes, "pageInfo": {"hasNextPage": cursor is not None, "endCursor": cursor}}


class FetchTests(unittest.TestCase):
    @patch("fetch.gh")
    def test_nested_and_thread_pagination(self, gh):
        gh.side_effect = [
            {"number": 7, "url": "https://github.com/owner/repo/pull/7", "headRefOid": "abc"},
            {"data": {"repository": {"pullRequest": {"reviewThreads": page([
                {"id": "t1", "comments": page([{"id": "c1"}], "cc")}
            ], "tc")}}}},
            {"data": {"node": {"comments": page([{"id": "c2"}])}}},
            {"data": {"repository": {"pullRequest": {"reviewThreads": page([
                {"id": "t2", "comments": page([])}
            ])}}}},
            [[{"id": 1}], [{"id": 2}]], [[{"id": 3}]],
        ]
        result = fetch.fetch("7", "owner/repo")
        self.assertEqual([c["id"] for c in result["threads"][0]["comments"]], ["c1", "c2"])
        self.assertEqual(len(result["threads"]), 2)
        self.assertEqual(result["issueComments"], [{"id": 1}, {"id": 2}])
        self.assertEqual(result["reviews"], [{"id": 3}])
        self.assertIn("cursor=cc", gh.call_args_list[2].args)
        self.assertIn("cursor=tc", gh.call_args_list[3].args)

    @patch("fetch.subprocess.run")
    def test_graphql_errors_fail(self, run):
        run.return_value.stdout = '{"errors": [{"message": "denied"}]}'
        with self.assertRaisesRegex(ValueError, "denied"):
            fetch.gh("api", "graphql")

    @patch("fetch.fetch", side_effect=subprocess.CalledProcessError(1, "gh", stderr="denied"))
    def test_failure_has_no_stdout(self, _fetch):
        out, err = io.StringIO(), io.StringIO()
        with patch.object(sys, "argv", ["fetch.py"]), contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            self.assertEqual(fetch.main(), 1)
        self.assertEqual(out.getvalue(), "")
        self.assertIn("denied", err.getvalue())


if __name__ == "__main__":
    unittest.main()
