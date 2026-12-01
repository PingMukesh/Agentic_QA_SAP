"""Git / GitHub automation adapter for branching, committing healed code, and PR diffs."""

from __future__ import annotations

import subprocess
from dataclasses import dataclass
from pathlib import Path


@dataclass
class GitCommandResult:
    returncode: int
    stdout: str
    stderr: str


class GitAdapter:
    """Runs safe git operations for test framework versioning and self-healing PR branches."""

    def __init__(self, repo_path: Path) -> None:
        self.repo_path = repo_path

    def _run(self, *args: str, check: bool = True) -> GitCommandResult:
        proc = subprocess.run(
            ["git", *args],
            cwd=str(self.repo_path),
            capture_output=True,
            text=True,
            check=False,
        )
        res = GitCommandResult(proc.returncode, proc.stdout.strip(), proc.stderr.strip())
        if check and res.returncode != 0:
            raise RuntimeError(f"git {' '.join(args)} failed: {res.stderr or res.stdout}")
        return res

    def is_git_repo(self) -> bool:
        res = self._run("rev-parse", "--is-inside-work-tree", check=False)
        return res.returncode == 0 and res.stdout == "true"

    def current_branch(self) -> str:
        return self._run("rev-parse", "--abbrev-ref", "HEAD").stdout

    def status_porcelain(self) -> list[str]:
        out = self._run("status", "--porcelain").stdout
        return [line for line in out.splitlines() if line.strip()]

    def create_branch(self, branch_name: str) -> str:
        self._run("checkout", "-B", branch_name)
        return branch_name

    def stage_and_commit(self, paths: list[Path], message: str) -> str:
        rel_paths = [
            str(p.relative_to(self.repo_path)) if p.is_absolute() else str(p) for p in paths
        ]
        self._run("add", *rel_paths)
        self._run("commit", "-m", message)
        return self._run("rev-parse", "--short", "HEAD").stdout

    def diff_stat(self, base_ref: str = "HEAD~1") -> str:
        return self._run("diff", "--stat", base_ref, check=False).stdout
