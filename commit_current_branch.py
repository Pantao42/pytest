#!/usr/bin/env python3
"""
Committed alle aktuellen Änderungen auf dem momentan ausgecheckten Git-Branch.

Nutzung:
    python commit_current_branch.py "Deine Commit-Message"
"""

from __future__ import annotations

import subprocess
import sys


def run_git_command(*args: str) -> subprocess.CompletedProcess[str]:
    """Führt einen Git-Befehl aus und gibt das CompletedProcess-Objekt zurück."""
    return subprocess.run(
        ["git", *args],
        capture_output=True,
        text=True,
        check=False,
    )


def ensure_git_repository() -> None:
    result = run_git_command("rev-parse", "--is-inside-work-tree")
    if result.returncode != 0 or result.stdout.strip() != "true":
        raise RuntimeError("Aktuelles Verzeichnis ist kein Git-Repository.")


def get_current_branch() -> str:
    result = run_git_command("rev-parse", "--abbrev-ref", "HEAD")
    if result.returncode != 0:
        raise RuntimeError(f"Branch konnte nicht ermittelt werden: {result.stderr.strip()}")
    branch = result.stdout.strip()
    if branch == "HEAD":
        raise RuntimeError("Detached HEAD erkannt. Bitte zuerst einen Branch auschecken.")
    return branch


def has_changes() -> bool:
    result = run_git_command("status", "--porcelain")
    if result.returncode != 0:
        raise RuntimeError(f"Git-Status konnte nicht gelesen werden: {result.stderr.strip()}")
    return bool(result.stdout.strip())


def commit_all_changes(message: str) -> str:
    add_result = run_git_command("add", "-A")
    if add_result.returncode != 0:
        raise RuntimeError(f"Änderungen konnten nicht gestaged werden: {add_result.stderr.strip()}")

    commit_result = run_git_command("commit", "-m", message)
    if commit_result.returncode != 0:
        raise RuntimeError(f"Commit fehlgeschlagen: {commit_result.stderr.strip()}")
    return commit_result.stdout.strip()


def main() -> int:
    if len(sys.argv) < 2:
        print('Fehler: Bitte eine Commit-Message angeben, z. B. "python commit_current_branch.py \\"Fix bug\\"".')
        return 1

    commit_message = " ".join(sys.argv[1:]).strip()
    if not commit_message:
        print("Fehler: Commit-Message darf nicht leer sein.")
        return 1

    try:
        ensure_git_repository()
        branch = get_current_branch()

        if not has_changes():
            print(f"Keine Änderungen zum Committen auf Branch '{branch}'.")
            return 0

        output = commit_all_changes(commit_message)
        print(f"Commit erfolgreich auf Branch '{branch}'.")
        if output:
            print(output)
        return 0
    except RuntimeError as error:
        print(f"Fehler: {error}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
