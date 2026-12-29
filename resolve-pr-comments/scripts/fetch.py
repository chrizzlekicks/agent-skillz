#!/usr/bin/env python3
"""Fetch a read-only snapshot of pull request review discussion using gh."""
import argparse
import json
import subprocess
import sys
from urllib.parse import urlparse

COMMENT_FIELDS = "id databaseId body author { login } createdAt updatedAt url"
THREAD_QUERY = """query($owner: String!, $repo: String!, $number: Int!, $cursor: String) {
  repository(owner: $owner, name: $repo) {
    pullRequest(number: $number) {
      reviewThreads(first: 100, after: $cursor) {
        nodes { id path line originalLine isResolved isOutdated
          comments(first: 100) { nodes { %s } pageInfo { hasNextPage endCursor } }
        }
        pageInfo { hasNextPage endCursor }
      }
    }
  }
}""" % COMMENT_FIELDS
COMMENT_QUERY = """query($id: ID!, $cursor: String) {
  node(id: $id) { ... on PullRequestReviewThread {
    comments(first: 100, after: $cursor) {
      nodes { %s } pageInfo { hasNextPage endCursor }
    }
  } }
}""" % COMMENT_FIELDS


def gh(*args):
    result = subprocess.run(["gh", *args], check=True, capture_output=True, text=True)
    data = json.loads(result.stdout)
    if isinstance(data, dict) and data.get("errors"):
        raise ValueError("GraphQL errors: " + json.dumps(data["errors"]))
    return data


def next_cursor(page):
    info = page["pageInfo"]
    if not info["hasNextPage"]:
        return None
    if not info["endCursor"]:
        raise ValueError("Missing pagination cursor")
    return info["endCursor"]


def graphql(host, query, fields, cursor=None):
    args = ["api", "graphql", "--hostname", host, "-f", "query=" + query]
    for name, value in fields.items():
        args.extend(["-F" if name == "number" else "-f", f"{name}={value}"])
    if cursor is not None:
        args.extend(["-f", "cursor=" + cursor])
    return gh(*args)["data"]


def fetch(selector=None, repo=None):
    args = ["pr", "view"]
    if selector:
        args.append(selector)
    if repo:
        args.extend(["--repo", repo])
    pr = gh(*args, "--json", "number,url,headRefOid")
    url = urlparse(pr["url"])
    parts = url.path.strip("/").split("/")
    if url.scheme != "https" or not url.hostname or len(parts) != 4 or parts[2] != "pull" or parts[3] != str(pr["number"]):
        raise ValueError("Unexpected pull request URL")
    owner, name = parts[:2]
    if not owner or not name:
        raise ValueError("Unexpected pull request URL")
    fields = {"owner": owner, "repo": name, "number": pr["number"]}
    threads = []
    cursor = None
    while True:
        page = graphql(url.hostname, THREAD_QUERY, fields, cursor)["repository"]["pullRequest"]["reviewThreads"]
        for thread in page["nodes"]:
            comments = thread["comments"]
            items = comments["nodes"]
            comment_cursor = next_cursor(comments)
            while comment_cursor is not None:
                comments = graphql(url.hostname, COMMENT_QUERY, {"id": thread["id"]}, comment_cursor)["node"]["comments"]
                items.extend(comments["nodes"])
                new_cursor = next_cursor(comments)
                if new_cursor == comment_cursor:
                    raise ValueError("Repeated comments pagination cursor")
                comment_cursor = new_cursor
            thread["comments"] = items
            threads.append(thread)
        new_cursor = next_cursor(page)
        if new_cursor is None:
            break
        if new_cursor == cursor:
            raise ValueError("Repeated threads pagination cursor")
        cursor = new_cursor
    endpoint = f"repos/{owner}/{name}/issues/{pr['number']}/comments"
    issue_pages = gh("api", "--hostname", url.hostname, endpoint, "--paginate", "--slurp")
    endpoint = f"repos/{owner}/{name}/pulls/{pr['number']}/reviews"
    review_pages = gh("api", "--hostname", url.hostname, endpoint, "--paginate", "--slurp")
    return {"repo": f"{owner}/{name}", "number": pr["number"], "url": pr["url"],
            "headOid": pr["headRefOid"], "threads": threads,
            "issueComments": [item for page in issue_pages for item in page],
            "reviews": [item for page in review_pages for item in page]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("pr", nargs="?", help="pull request number or URL (default: current branch)")
    parser.add_argument("--repo", help="[HOST/]OWNER/REPO")
    args = parser.parse_args()
    try:
        snapshot = fetch(args.pr, args.repo)
        json.dump(snapshot, sys.stdout, ensure_ascii=False)
        print()
    except (subprocess.CalledProcessError, OSError, ValueError, KeyError, TypeError) as exc:
        detail = exc.stderr.strip() if isinstance(exc, subprocess.CalledProcessError) and exc.stderr else str(exc)
        print(f"fetch: {detail}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
