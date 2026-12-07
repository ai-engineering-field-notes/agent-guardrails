# 05: Sandboxed tools with a network allowlist

**Problem.** The agent's file, network and shell tools reach anything the host can: SSH keys, cloud credentials in the environment, any server on the internet.

**Business pain.** A single prompt injection in a file the agent reads becomes a credential leak.

**Fix.** `after/sandbox.py` resolves every path (following `..` and symlinks) and refuses anything outside the workspace; allows HTTPS to an exact list of hosts, with no credentials in URLs; runs only listed commands, without a shell, in the workspace, with a minimal environment. Use it inside an OS-level sandbox as well.

**Proof.** `uv run pytest demos/05-sandbox-allowlist`. Before: the agent reads `~/.ssh/id_ed25519`, reaches an attacker's host and sees the AWS key in its environment. After: the path, a symlink to the key, `pypi.org.evil.example`, `pypi.org@evil.example`, plain HTTP and `curl` are all refused; the subprocess sees no AWS key; `pypi.org` still works.
