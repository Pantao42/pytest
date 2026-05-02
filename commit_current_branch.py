#!/usr/bin/env python3
"""
Legt einen neuen Feature-Branch an, committed alle Änderungen dort und erstellt
einen Pull Request gegen den Branch, auf dem du vorher warst.

Nutzung:
    python commit_current_branch.py "Deine Commit-Message"

Voraussetzungen: Git, GitHub-Remote „origin“, GitHub CLI (gh) installiert und angemeldet.
"""

from __future__ import annotations

import re
import subprocess
import sys
from datetime import datetime


def run_git_command(*args: str) -> subprocess.CompletedProcess[str]:
    """Führt einen Git-Befehl aus und gibt das CompletedProcess-Objekt zurück."""
    return subprocess.run(
        ["git", *args],
        capture_output=True,
        text=True,
        check=False,
    )


def run_command(argv: list[str]) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        argv,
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


def branch_exists_local(name: str) -> bool:
    result = run_git_command("rev-parse", "--verify", f"refs/heads/{name}")
    return result.returncode == 0


def slugify_for_branch(text: str, max_len: int = 48) -> str:
    line = text.split("\n", 1)[0].strip().lower()
    line = re.sub(r"[^\w\s\-äöüß]", "", line, flags=re.UNICODE)
    line = re.sub(r"[\s_]+", "-", line)
    line = re.sub(r"-+", "-", line).strip("-")
    return (line[:max_len]).rstrip("-") if line else ""


def unique_feature_branch_name(commit_message: str) -> str:
    slug = slugify_for_branch(commit_message)
    if not slug:
        slug = datetime.now().strftime("update-%Y%m%d-%H%M%S")
    base = f"feature/{slug}"
    if not branch_exists_local(base):
        return base
    for i in range(2, 1000):
        candidate = f"{base}-{i}"
        if not branch_exists_local(candidate):
            return candidate
    raise RuntimeError("Konnte keinen freien lokalen Branch-Namen finden.")


def commit_all_changes(message: str) -> str:
    add_result = run_git_command("add", "-A")
    if add_result.returncode != 0:
        raise RuntimeError(f"Änderungen konnten nicht gestaged werden: {add_result.stderr.strip()}")

    commit_result = run_git_command("commit", "-m", message)
    if commit_result.returncode != 0:
        raise RuntimeError(f"Commit fehlgeschlagen: {commit_result.stderr.strip()}")
    return commit_result.stdout.strip()


def create_pull_request(title: str, body: str, base_branch: str) -> str:
    gh = run_command(
        [
            "gh",
            "pr",
            "create",
            "--base",
            base_branch,
            "--title",
            title,
            "--body",
            body,
        ]
    )
    if gh.returncode != 0:
        err = (gh.stderr or gh.stdout or "").strip()
        raise RuntimeError(f"Pull Request konnte nicht erstellt werden (gh): {err}")
    return gh.stdout.strip()


def main() -> int:
    if len(sys.argv) < 2:
        print(
            'Fehler: Bitte eine Commit-Message angeben, z. B. '
            '"python commit_current_branch.py \\"Fix bug\\"".'
        )
        return 1

    commit_message = " ".join(sys.argv[1:]).strip()
    if not commit_message:
        print("Fehler: Commit-Message darf nicht leer sein.")
        return 1

    try:
        ensure_git_repository()
        base_branch = get_current_branch()

        if not has_changes():
            print(f"Keine Änderungen zum Committen (Basis-Branch: '{base_branch}').")
            return 0

        feature_branch = unique_feature_branch_name(commit_message)

        switch = run_git_command("switch", "-c", feature_branch)
        if switch.returncode != 0:
            raise RuntimeError(
                f"Feature-Branch konnte nicht angelegt werden: {switch.stderr.strip()}"
            )

        output = commit_all_changes(commit_message)
        print(f"Commit erfolgreich auf Feature-Branch '{feature_branch}' (Basis war '{base_branch}').")
        if output:
            print(output)

        push = run_git_command("push", "-u", "origin", feature_branch)
        if push.returncode != 0:
            raise RuntimeError(
                f"Push nach origin fehlgeschlagen: {push.stderr.strip() or push.stdout.strip()}"
            )

        title = commit_message.split("\n", 1)[0].strip()
        body = (
            f"Automatisch erstellt mit `commit_current_branch.py`.\n\n"
            f"Basis-Branch (PR-Ziel): `{base_branch}`"
        )
        pr_url = create_pull_request(title, body, base_branch)
        print(f"Pull Request: {pr_url}")
        return 0
    except RuntimeError as error:
        print(f"Fehler: {error}")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
