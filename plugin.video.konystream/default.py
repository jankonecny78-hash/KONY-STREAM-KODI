# -*- coding: utf-8 -*-
"""KONY STREAM Kodi plug-in entry point."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "resources", "lib"))

from plugin import run  # noqa: E402

if __name__ == "__main__":
    run(sys.argv)
