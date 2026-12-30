from __future__ import annotations

import csv
import subprocess
from pathlib import Path

import collect_metrics


def test_read_repo_list_skips_comments_and_blank_lines(tmp_path: Path) -> None:
    repo_list = tmp_path / "repos.txt"
    repo_list.write_text(
        "\n".join(
            [
                "# comment",
                "",
                "colinstiles/cts-code-metrics",
                "  tin-and-topo/tt-template  ",
                "# another comment",
            ]
        )
        + "\n",
        encoding="utf-8",
    )

    assert collect_metrics.read_repo_list(repo_list) == [
        "colinstiles/cts-code-metrics",
        "tin-and-topo/tt-template",
    ]


def test_safe_repo_dir_name_replaces_slash() -> None:
    assert collect_metrics.safe_repo_dir_name("owner/repo") == "owner__repo"


def test_write_csv_round_trip(tmp_path: Path) -> None:
    path = tmp_path / "out.csv"
    rows = [{"repo": "owner/repo", "code": 12}]
    collect_metrics.write_csv(path, rows, ["repo", "code"])

    with path.open(newline="", encoding="utf-8") as csvfile:
        written = list(csv.DictReader(csvfile))

    assert written == [{"repo": "owner/repo", "code": "12"}]


def test_append_or_replace_csv_replaces_matching_keys(tmp_path: Path) -> None:
    path = tmp_path / "history.csv"
    fieldnames = ["run_date", "repo", "commits"]
    collect_metrics.write_csv(
        path,
        [
            {"run_date": "2026-01-01", "repo": "owner/a", "commits": 1},
            {"run_date": "2026-01-08", "repo": "owner/a", "commits": 2},
        ],
        fieldnames,
    )

    collect_metrics.append_or_replace_csv(
        path,
        [{"run_date": "2026-01-08", "repo": "owner/a", "commits": 9}],
        fieldnames,
        key_fields=["run_date", "repo"],
    )

    with path.open(newline="", encoding="utf-8") as csvfile:
        rows = list(csv.DictReader(csvfile))

    assert rows == [
        {"run_date": "2026-01-01", "repo": "owner/a", "commits": "1"},
        {"run_date": "2026-01-08", "repo": "owner/a", "commits": "9"},
    ]


def test_summarize_current_loc_by_repo() -> None:
    summary = collect_metrics.summarize_current_loc_by_repo(
        ["owner/a"],
        [
            {"repo": "owner/a", "files": 2, "code": 10},
            {"repo": "owner/a", "files": 3, "code": 5},
        ],
    )

    assert summary["owner/a"] == {"current_files": 5, "current_code_lines": 15}


def test_collect_commit_activity_counts_author_lines(tmp_path: Path) -> None:
    repo_dir = tmp_path / "repo"
    repo_dir.mkdir()
    subprocess.run(["git", "init"], cwd=repo_dir, check=True, capture_output=True)
    subprocess.run(
        ["git", "config", "user.name", "Colin"],
        cwd=repo_dir,
        check=True,
        capture_output=True,
    )
    subprocess.run(
        ["git", "config", "user.email", "colin@example.com"],
        cwd=repo_dir,
        check=True,
        capture_output=True,
    )

    tracked = repo_dir / "hello.py"
    tracked.write_text("print('one')\nprint('two')\n", encoding="utf-8")
    subprocess.run(["git", "add", "hello.py"], cwd=repo_dir, check=True, capture_output=True)
    subprocess.run(
        ["git", "commit", "-m", "add hello"],
        cwd=repo_dir,
        check=True,
        capture_output=True,
    )

    rows = collect_metrics.collect_commit_activity(
        repo="owner/repo",
        repo_dir=repo_dir,
        run_date="2026-12-30",
        author_emails={"colin@example.com"},
        since=None,
    )

    assert len(rows) == 1
    assert rows[0]["repo"] == "owner/repo"
    assert rows[0]["author_email"] == "colin@example.com"
    assert rows[0]["commits"] == 1
    assert rows[0]["added"] == 2
    assert rows[0]["deleted"] == 0
    assert rows[0]["net"] == 2
