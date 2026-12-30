#!/usr/bin/env python3
"""Run the caller's build.py with GH_TOKEN injected as --gh-token via sys.argv, never the OS command line."""

import os
import sys
import runpy


def main():
    if len(sys.argv) != 2:
        print(f"usage: {sys.argv[0]} <path-to-build.py>", file=sys.stderr)
        return 2

    script = sys.argv[1]
    token = os.environ.get("GH_TOKEN", "")
    sys.argv = [script, "--gh-token", token]
    runpy.run_path(script, run_name="__main__")
    return 0


if __name__ == "__main__":
    sys.exit(main())
