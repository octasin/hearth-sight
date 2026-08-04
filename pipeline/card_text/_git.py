import shutil
import subprocess
from pathlib import Path

from src.infra.paths import paths

CARDTEXT_CS = paths.root() / "artifacts" / "card_text_cs"
_GIT_TIMEOUT = 30


def git_init(tracker):
    """Initialize git repo in artifacts/card_text_cs/."""
    result = subprocess.run(
        ["git", "init"], cwd=str(CARDTEXT_CS), capture_output=True, text=True,
        timeout=_GIT_TIMEOUT,
    )
    if result.returncode != 0:
        tracker.fatal(f"git init failed: {result.stderr}", "Git 初始化失败")

    for key in ["user.name", "user.email"]:
        result = subprocess.run(
            ["git", "config", key],
            cwd=str(CARDTEXT_CS), capture_output=True, text=True,
            timeout=_GIT_TIMEOUT,
        )
        if not result.stdout.strip():
            result = subprocess.run(
                ["git", "config", "--global", key],
                capture_output=True, text=True, timeout=_GIT_TIMEOUT,
            )
            if not result.stdout.strip():
                tracker.fatal(
                    f"git {key} not configured", "Git 身份未配置",
                    f"请先配置 git {key}",
                )

    tracker.info("Git repo initialized in artifacts/card_text_cs/")
    return True


def git_check(tracker, version_name):
    """Git diff against baseline. Returns (has_changes, diff_details)."""
    git_dir = CARDTEXT_CS / ".git"
    is_first_run = not git_dir.exists()

    if not is_first_run:
        head_ok = subprocess.run(
            ["git", "rev-parse", "--verify", "HEAD"],
            cwd=str(CARDTEXT_CS), capture_output=True, text=True,
            timeout=_GIT_TIMEOUT,
        )
        if head_ok.returncode != 0:
            shutil.rmtree(git_dir)
            is_first_run = True

    if is_first_run:
        git_init(tracker)
        subprocess.run(
            ["git", "add", "-A"],
            cwd=str(CARDTEXT_CS), capture_output=True, timeout=_GIT_TIMEOUT,
        )
        result = subprocess.run(
            ["git", "commit", "-m", version_name],
            cwd=str(CARDTEXT_CS), capture_output=True, text=True,
            timeout=_GIT_TIMEOUT,
        )
        if result.returncode != 0:
            tracker.fatal(
                f"git commit failed: {result.stderr}", "Git 提交失败",
                f"首次运行 git commit 失败: {result.stderr}",
            )
        tracker.info("Baseline committed — first run")
        return False, None

    # Stage version file so it doesn't pollute the diff
    subprocess.run(
        ["git", "add", "version"],
        cwd=str(CARDTEXT_CS), capture_output=True, timeout=_GIT_TIMEOUT,
    )

    # Check for .cs file changes: modified tracked files + new untracked .cs files
    diff_result = subprocess.run(
        ["git", "diff", "HEAD", "--", "*.cs"],
        cwd=str(CARDTEXT_CS), capture_output=True, text=True,
        timeout=_GIT_TIMEOUT,
    )
    untracked_result = subprocess.run(
        ["git", "ls-files", "--others", "--exclude-standard", "--", "*.cs"],
        cwd=str(CARDTEXT_CS), capture_output=True, text=True,
        timeout=_GIT_TIMEOUT,
    )
    has_diff = bool(diff_result.stdout.strip())
    has_untracked = bool(untracked_result.stdout.strip())

    if not has_diff and not has_untracked:
        tracker.info("No changes in builder .cs files")
        return False, None

    # Changes detected
    details = []
    if has_diff:
        stat_result = subprocess.run(
            ["git", "diff", "--stat", "HEAD", "--", "*.cs"],
            cwd=str(CARDTEXT_CS), capture_output=True, text=True,
            timeout=_GIT_TIMEOUT,
        )
        details.append(f"=== git diff --stat ===\n{stat_result.stdout.strip()}")
        details.append(f"=== git diff ===\n{diff_result.stdout[:2000]}")
    if has_untracked:
        details.append(f"=== new files ===\n{untracked_result.stdout.strip()}")

    cs_diff = "\n\n".join(details)
    tracker.info("Builder .cs files changed — codegen will update Python renderer")
    return True, cs_diff


def git_clean(tracker):
    """Reset working tree before copying new .cs files."""
    git_dir = CARDTEXT_CS / ".git"
    if not git_dir.exists():
        return

    # Verify this is a valid git repo
    result = subprocess.run(
        ["git", "rev-parse", "--git-dir"],
        cwd=str(CARDTEXT_CS), capture_output=True, text=True,
        timeout=_GIT_TIMEOUT,
    )
    if result.returncode != 0:
        tracker.error(f"Not a valid git repo — skipping git_clean: {result.stderr.strip()}")
        return

    # Verify HEAD exists
    result = subprocess.run(
        ["git", "rev-parse", "--verify", "HEAD"],
        cwd=str(CARDTEXT_CS), capture_output=True, text=True,
        timeout=_GIT_TIMEOUT,
    )
    if result.returncode != 0:
        tracker.info("No commits yet — skipping git_clean")
        return

    # Reset tracked files to HEAD; untracked files (if any) are codegen artifacts
    # that get overwritten by the subsequent copy step, so clean is unnecessary.
    result = subprocess.run(
        ["git", "reset", "--hard", "HEAD"],
        cwd=str(CARDTEXT_CS), capture_output=True, text=True,
        timeout=_GIT_TIMEOUT,
    )
    if result.returncode != 0:
        tracker.error(f"git reset --hard HEAD failed: {result.stderr.strip()}")
