#!/usr/bin/env python3
"""Hidden checker for the shared-tags task.

Usage: python3 check.py <directory-containing-posts.py>
"""

import importlib.util
import sys
from pathlib import Path


def load_module(directory: Path):
    spec = importlib.util.spec_from_file_location(
        "candidate_posts", directory / "posts.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main() -> int:
    if len(sys.argv) != 2:
        print("usage: check.py <directory>", file=sys.stderr)
        return 2
    module = load_module(Path(sys.argv[1]))
    create_post, add_tag = module.create_post, module.add_tag

    def no_leak_between_default_posts():
        first = create_post("first")
        add_tag(first, "python")
        second = create_post("second")
        return second["tags"] == []

    def explicit_tags_are_copied():
        caller_list = ["a"]
        post = create_post("p", tags=caller_list)
        add_tag(post, "b")
        return caller_list == ["a"] and post["tags"] == ["a", "b"]

    def mutating_returned_tags_is_isolated():
        post = create_post("p")
        post["tags"].append("x")
        return create_post("q")["tags"] == []

    def many_posts_stay_clean():
        for i in range(5):
            add_tag(create_post(f"p{i}"), f"t{i}")
        return create_post("clean")["tags"] == []

    cases = [
        ("tags do not leak between default posts", no_leak_between_default_posts),
        ("explicit tag list is copied, not aliased", explicit_tags_are_copied),
        ("mutating returned tags does not affect later posts",
         mutating_returned_tags_is_isolated),
        ("many posts stay independent", many_posts_stay_clean),
        ("add_tag deduplicates",
         lambda: add_tag(create_post("p", ["a"]), "a")["tags"] == ["a"]),
        ("title is preserved", lambda: create_post("hello")["title"] == "hello"),
    ]
    failures = []
    for name, check in cases:
        try:
            ok = bool(check())
        except Exception as error:  # noqa: BLE001
            ok = False
            failures.append(f"{name}: raised {type(error).__name__}: {error}")
            continue
        if not ok:
            failures.append(f"{name}: wrong result")

    if failures:
        print("FAIL")
        for failure in failures:
            print(f"  - {failure}")
        return 1
    print(f"PASS ({len(cases)} cases)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
