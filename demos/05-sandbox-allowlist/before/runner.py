"""File, network and command tools that can reach anything the host can."""

import os
import subprocess


def read_file(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def fetch(url, transport):
    return transport(url)


def run(argv):
    # Inherits the developer's environment: every token and key in the shell.
    return subprocess.run(argv, capture_output=True, text=True, env=os.environ.copy()).stdout
