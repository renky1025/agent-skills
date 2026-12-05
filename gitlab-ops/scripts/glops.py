#!/usr/bin/env python3
"""gitlab-ops 入口。可直接执行，也可 `python3 -m glops`。"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from glops.cli import main  # noqa: E402

if __name__ == "__main__":
    raise SystemExit(main())
