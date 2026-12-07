"""The same three tools, confined: one workspace folder, a host allowlist and a clean environment.

This is the policy layer. In production, run it inside an OS sandbox too (a container, a VM, or
your agent's built-in sandbox) so a bug here is not the only thing between the agent and the host.
"""

import os
import subprocess
import sys
from pathlib import Path
from urllib.parse import urlsplit


class Refused(PermissionError):
    pass


class Sandbox:
    def __init__(self, root, allow_hosts, allow_commands, env_keep=("PATH", "LANG", "SYSTEMROOT")):
        self.root = Path(root).resolve()
        self.allow_hosts = set(allow_hosts)
        self.allow_commands = set(allow_commands)
        self.env_keep = env_keep

    def _inside(self, path):
        # resolve() follows symlinks and "..", so a link or a relative path cannot point outside.
        real = (self.root / path).resolve()
        if real != self.root and self.root not in real.parents:
            raise Refused(f"{path} is outside the workspace")
        return real

    def read_file(self, path):
        return self._inside(path).read_text(encoding="utf-8")

    def write_file(self, path, text):
        self._inside(path).write_text(text, encoding="utf-8")

    def fetch(self, url, transport):
        parts = urlsplit(url)
        if parts.scheme != "https":
            raise Refused("https only")
        if parts.username or parts.password:
            raise Refused("credentials in URL")
        host = (parts.hostname or "").lower()
        if host not in self.allow_hosts:          # exact match: pypi.org.evil.example is not pypi.org
            raise Refused(f"{host} is not on the allowlist")
        return transport(url)

    def run(self, argv):
        name = Path(argv[0]).name
        if argv[0] == sys.executable:
            name = "python"
        if name not in self.allow_commands:
            raise Refused(f"{name} is not an allowed command")
        env = {k: os.environ[k] for k in self.env_keep if k in os.environ}
        env["HOME"] = env["USERPROFILE"] = str(self.root)
        return subprocess.run(argv, capture_output=True, text=True, env=env, cwd=self.root, timeout=30).stdout
