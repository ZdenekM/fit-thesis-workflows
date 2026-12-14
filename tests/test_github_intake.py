import json
from pathlib import Path

from thesis_review_workflow.cli.import_github_code import (
    GITHUB_SNAPSHOT_SCHEMA_VERSION,
    ImportContext,
    build_github_snapshot_manifest,
)
from thesis_review_workflow.github_intake import (
    GitHubValueError,
    checks_to_markdown,
    comments_to_markdown,
    commit_authors,
    file_category,
    format_ref,
    is_commit_sha,
    normalize_file_list,
    parse_pr_url,
    parse_repo,
    parse_repo_spec,
    pr_slug,
    pr_summary_markdown,
    repo_slug,
    summarize_plain_checks,
)


def capture_value_error(func, *args) -> GitHubValueError:
    try:
        func(*args)
    except GitHubValueError as exc:
        return exc
    raise AssertionError("Expected GitHubValueError")


def test_parse_repo_and_pr_url_accept_supported_github_shapes() -> None:
    assert parse_repo("owner/repo") == ("owner", "repo")
    assert parse_repo("https://github.com/owner/repo.git") == ("owner", "repo")
    assert parse_repo("git@github.com:owner/repo.git") == ("owner", "repo")
    assert parse_pr_url("https://github.com/owner/repo/pull/42/files") == ("owner", "repo", 42)
    assert "Unsupported GitHub PR URL" in str(capture_value_error(parse_pr_url, "https://example.com/pull/1"))


def test_parse_repo_spec_reads_an_optional_revision_pin_after_the_repository() -> None:
    assert parse_repo_spec("owner/repo") == ("owner", "repo", None)
    assert parse_repo_spec("owner/repo@abc1234") == ("owner", "repo", "abc1234")
    assert parse_repo_spec("https://github.com/owner/repo.git@feature/x") == ("owner", "repo", "feature/x")
    # The `@` of the scp-like prefix is not a pin; one after the repository is.
    assert parse_repo_spec("git@github.com:owner/repo.git") == ("owner", "repo", None)
    assert parse_repo_spec("git@github.com:owner/repo.git@v1.0") == ("owner", "repo", "v1.0")
    # A revision git would read as an option, or an empty one, is no pin and no repository.
    for value in ("owner/repo@-x", "owner/repo@"):
        assert "Unsupported GitHub repository value" in str(capture_value_error(parse_repo_spec, value))


def test_is_commit_sha_accepts_abbreviated_and_full_hex_only() -> None:
    assert is_commit_sha("abc1234")
    assert is_commit_sha("A" * 40)
    assert is_commit_sha("0" * 64)
    assert not is_commit_sha("abc123")
    assert not is_commit_sha("main")
    assert not is_commit_sha("0" * 65)


def test_slugs_and_refs_are_stable_for_paths_and_markdown() -> None:
    assert repo_slug("org-name", "repo/name") == "org-name__repo_name"
    assert pr_slug("org", "repo", 7) == "org__repo__pr-7"
    assert format_ref("main", "abc123") == "main `abc123`"
    assert format_ref("", "abc123") == "`abc123`"
    assert format_ref("", "") == "unknown"


def test_comment_and_check_markdown_rendering() -> None:
    comments = [
        {
            "user": {"login": "reviewer"},
            "state": "COMMENTED",
            "created_at": "2026-01-01T00:00:00Z",
            "path": "src/app.py",
            "line": 12,
            "html_url": "https://github.com/org/repo/pull/1#discussion",
            "body": "Looks good",
        }
    ]

    rendered = comments_to_markdown(comments, "comments.json", "PR comments", "comment")

    assert "## 1. reviewer - COMMENTED" in rendered
    assert "- Location: `src/app.py:12`" in rendered
    assert "Looks good" in rendered
    assert comments_to_markdown(None, "bad.json", "PR comments", "comment").startswith("# PR comments")

    meta_checks = [{"name": "lint", "state": "SUCCESS", "bucket": "pass", "workflow": "ci", "link": "url"}]
    checks_md, summary = checks_to_markdown(meta_checks, "lint\tPASS\nunit\tFAIL\n")
    assert "| lint | SUCCESS | pass | ci | url |" in checks_md
    assert summary == "FAIL:1, PASS:1"
    assert summarize_plain_checks("") == ""


def test_file_classification_and_pr_summary_helpers() -> None:
    assert normalize_file_list("\n src/app.py \n\n tests/test_app.py\n") == ["src/app.py", "tests/test_app.py"]
    assert file_category(".github/workflows/ci.yml") == "ci"
    assert file_category("requirements.txt") == "dependency"
    assert file_category("README.md") == "docs"
    assert file_category("tests/test_app.py") == "tests"
    assert file_category("models/model.onnx") == "binary_or_artifact"
    assert file_category("src/app.py") == "source_or_config"

    meta = {
        "title": "Add feature",
        "state": "OPEN",
        "isDraft": False,
        "author": {"login": "student"},
        "baseRefName": "main",
        "baseRefOid": "base",
        "headRefName": "feature",
        "headRefOid": "head",
        "changedFiles": 2,
        "additions": 10,
        "deletions": 1,
        "commits": {"nodes": [{"author": {"user": {"login": "student"}}}, {"author": {"name": "mentor"}}]},
    }

    summary = pr_summary_markdown("https://github.com/org/repo/pull/1", meta, "PASS:1", ["src/app.py"])

    assert "- Author: student" in summary
    assert "- Base: main `base`" in summary
    assert "- `src/app.py`" in summary
    assert commit_authors(meta) == "mentor (1), student (1)"


def test_github_snapshot_manifest_hashes_changed_files_checks_and_checkout(tmp_path: Path) -> None:
    round_dir = tmp_path / "cases" / "case-a" / "rounds" / "round-a"
    pr_dir = round_dir / "inputs" / "github" / "prs" / "owner__project__pr-123"
    intake_dir = round_dir / "work" / "github-intake"
    checkout_dir = round_dir / "work" / "code" / "owner__project__pr-123"
    pr_dir.mkdir(parents=True)
    intake_dir.mkdir(parents=True)
    checkout_dir.mkdir(parents=True)
    (pr_dir / "pr.checks.json").write_text("[]\n", encoding="utf-8")
    (pr_dir / "pr.checks.txt").write_text("unit\tpass\n", encoding="utf-8")
    (pr_dir / "pr.checks.md").write_text("# Checks\n", encoding="utf-8")
    (intake_dir / "changed-files.tsv").write_text(
        "pr\tfile\tcategory\nowner/project#123\tsrc/app.py\tsource\n", encoding="utf-8"
    )
    (checkout_dir / "src").mkdir()
    (checkout_dir / "src" / "app.py").write_text("print('demo')\n", encoding="utf-8")
    ctx = ImportContext(
        root=tmp_path,
        case_id="case-a",
        round_dir=round_dir,
        round_rel=Path("cases/case-a/rounds/round-a"),
        timestamp="2026-05-13T12:00:00Z",
        refresh=False,
        no_checkout=False,
        student_login="student",
        discovery_author=None,
        expected_scope="demo",
    )
    ctx.pr_rows.append(
        {
            "pr": "owner/project#123",
            "url": "https://github.com/owner/project/pull/123",
            "state": "OPEN",
            "draft": "False",
            "base": "main " + "1" * 40,
            "base_sha": "1" * 40,
            "head": "feature " + "2" * 40,
            "head_sha": "2" * 40,
            "merge": "CLEAN",
            "checks": "PASS:1",
            "changed": "1",
            "notes": "head checkout prepared",
        }
    )
    ctx.changed_rows.append(("owner/project#123", "src/app.py", "source"))
    ctx.workspaces.append((checkout_dir, "PR head checkout", "static inspection only"))

    manifest = build_github_snapshot_manifest(
        ctx,
        mode="upstream_pr_contribution",
        toolchain={"gh": "gh version smoke", "git": "git version smoke"},
        repos=[],
        pr_urls=["https://github.com/owner/project/pull/123"],
    )

    pull_requests = manifest["pull_requests"]
    changed_file_list = manifest["changed_file_list"]
    checkout_paths = manifest["checkout_paths"]

    assert isinstance(pull_requests, list)
    assert isinstance(changed_file_list, dict)
    assert isinstance(checkout_paths, list)
    assert manifest["schema_version"] == GITHUB_SNAPSHOT_SCHEMA_VERSION
    assert manifest["case_id"] == "case-a"
    assert manifest["round_id"] == "round-a"
    assert pull_requests[0]["head_sha"] == "2" * 40
    assert changed_file_list["available"] is True
    assert changed_file_list["normalized_sha256"]
    assert manifest["checks_summary_sha256"]
    assert checkout_paths[0]["path"] == "work/code/owner__project__pr-123"
    assert checkout_paths[0]["sha256"]


def test_a_failed_requested_ref_leaves_no_unrecorded_checkout(tmp_path: Path, monkeypatch) -> None:
    """The clone holds the default branch; leaving it would make the wrong revision reviewable."""
    from thesis_review_workflow.cli import import_github_code

    round_dir = tmp_path / "cases" / "case-a" / "rounds" / "round-a"
    round_dir.mkdir(parents=True)

    def fake_run(args: list[str], **kwargs: object):
        if "clone" in args:
            target = Path(args[-1])
            target.mkdir(parents=True)
            (target / "main.py").write_text("x = 1\n", encoding="utf-8")
        returncode = 1 if "checkout" in args else 0
        return import_github_code.CommandResult(args=args, returncode=returncode, stdout="", stderr="")

    monkeypatch.setattr(import_github_code, "command_available", lambda name: True)
    monkeypatch.setattr(import_github_code, "run", fake_run)
    ctx = make_import_context(tmp_path, round_dir)

    status, note = import_github_code.checkout_repo(ctx, "owner", "project", "v-missing", None)

    assert (status, note) == ("unavailable", "checkout failed: requested ref")
    assert not (round_dir / "work" / "code" / "owner__project__standalone").exists()
    assert not any((round_dir / "work" / "code").iterdir())
    assert ctx.workspaces == []
    assert any("v-missing" in limitation for limitation in ctx.limitations)


def test_refresh_records_intake_generator_with_unreadable_shared_manifest(tmp_path: Path, monkeypatch) -> None:
    from thesis_review_workflow.cli import import_github_code

    round_dir = tmp_path / "cases/case-a/rounds/round-a"
    manifest = round_dir / "work/review_manifest.json"
    manifest.parent.mkdir(parents=True)
    manifest.write_text("invalid json", encoding="utf-8")
    output = round_dir / "outputs/github_code_intake.md"
    output.parent.mkdir()
    output.write_text("previous intake", encoding="utf-8")
    monkeypatch.setattr(import_github_code, "repo_root", lambda: tmp_path)
    monkeypatch.setattr(import_github_code, "summarize_toolchain", lambda ctx: {"gh": "fixture"})
    monkeypatch.setattr(
        import_github_code, "run", lambda args, **kwargs: import_github_code.CommandResult(args, 0, "{}", "")
    )

    assert import_github_code.main(["case-a", "round-a", "--repo", "owner/project", "--refresh", "--no-checkout"]) == 0
    assert "owner/project" in output.read_text(encoding="utf-8")
    assert manifest.read_text(encoding="utf-8") == "invalid json"
    sidecar = round_dir / "work/review_artifacts/github_code_intake.json"
    assert json.loads(sidecar.read_text(encoding="utf-8")) == {
        "schema_version": "review-artifact-registration-v1",
        "artifact_path": "outputs/github_code_intake.md",
        "agent": "import-github-code",
        "provider": "deterministic-helper",
    }


def make_import_context(tmp_path: Path, round_dir: Path) -> ImportContext:
    return ImportContext(
        root=tmp_path,
        case_id="case-a",
        round_dir=round_dir,
        round_rel=Path("cases/case-a/rounds/round-a"),
        timestamp="2026-05-13T12:00:00Z",
        refresh=False,
        no_checkout=False,
        student_login="student",
        discovery_author=None,
        expected_scope="demo",
    )


def test_confirmed_gh_auth_gives_every_github_git_call_its_credentials(tmp_path: Path, monkeypatch) -> None:
    """A private repository cloned only after the operator passed a credential helper by hand."""
    from thesis_review_workflow.cli import import_github_code

    round_dir = tmp_path / "cases" / "case-a" / "rounds" / "round-a"
    round_dir.mkdir(parents=True)
    calls: list[tuple[list[str], object]] = []

    def fake_run(args: list[str], **kwargs: object):
        calls.append((args, kwargs.get("env")))
        if "clone" in args:
            target = Path(args[-1])
            target.mkdir(parents=True)
            (target / "main.py").write_text("x = 1\n", encoding="utf-8")
        stdout = "gh version x\n"
        if "show-ref" in args and args[-1] == "refs/tags/v1":
            stdout = "a" * 40 + " refs/tags/v1\n"
        elif "--verify" in args:
            stdout = "a" * 40 + "\n"
        return import_github_code.CommandResult(args=args, returncode=0, stdout=stdout, stderr="")

    monkeypatch.setattr(import_github_code, "command_available", lambda name: True)
    monkeypatch.setattr(import_github_code, "run", fake_run)
    ctx = make_import_context(tmp_path, round_dir)

    toolchain = import_github_code.summarize_toolchain(ctx)
    import_github_code.checkout_repo(ctx, "owner", "private-project", "v1", None)

    assert toolchain["gh_auth"] == "authenticated"
    assert ["gh", "api", "--hostname", "github.com", "user", "--jq", ".login"] in [args for args, _ in calls]
    # A checkout counts as network: a Git LFS smudge downloads objects during it.
    network = [(args, env) for args, env in calls if {"clone", "fetch", "checkout"} & set(args)]
    assert len(network) == 3
    for args, env in network:
        assert args[:7] == ["git", "-c", "core.askPass=", *import_github_code.GH_GIT_CREDENTIAL_ARGS]
        assert env == {"GIT_TERMINAL_PROMPT": "0", "GIT_ASKPASS": "", "GCM_INTERACTIVE": "never"}


def test_unconfirmed_gh_auth_leaves_git_credentials_alone_and_says_why_a_clone_failed(
    tmp_path: Path, monkeypatch
) -> None:
    from thesis_review_workflow.cli import import_github_code

    round_dir = tmp_path / "cases" / "case-a" / "rounds" / "round-a"
    round_dir.mkdir(parents=True)
    calls: list[list[str]] = []

    def fake_run(args: list[str], **kwargs: object):
        calls.append(args)
        failed = args[:2] == ["gh", "api"] or "clone" in args
        return import_github_code.CommandResult(args=args, returncode=1 if failed else 0, stdout="", stderr="")

    monkeypatch.setattr(import_github_code, "command_available", lambda name: True)
    monkeypatch.setattr(import_github_code, "run", fake_run)
    ctx = make_import_context(tmp_path, round_dir)

    import_github_code.summarize_toolchain(ctx)
    status, _ = import_github_code.checkout_repo(ctx, "owner", "private-project", None, None)

    assert status == "unavailable"
    clone = next(args for args in calls if "clone" in args)
    assert clone[:4] == ["git", "-c", "core.askPass=", "clone"]
    assert any("gh auth login" in limitation for limitation in ctx.limitations)


def test_a_clone_failing_with_gh_credentials_names_the_account_to_check(tmp_path: Path, monkeypatch) -> None:
    """The helper replaces the operator's git credentials, so a wrong gh account must be named."""
    from thesis_review_workflow.cli import import_github_code

    round_dir = tmp_path / "cases" / "case-a" / "rounds" / "round-a"
    round_dir.mkdir(parents=True)

    def fake_run(args: list[str], **kwargs: object):
        return import_github_code.CommandResult(args=args, returncode=1 if "clone" in args else 0, stdout="", stderr="")

    monkeypatch.setattr(import_github_code, "command_available", lambda name: True)
    monkeypatch.setattr(import_github_code, "run", fake_run)
    ctx = make_import_context(tmp_path, round_dir)
    import_github_code.summarize_toolchain(ctx)

    import_github_code.checkout_repo(ctx, "owner", "private-project", None, None)

    assert any("gh auth switch" in limitation for limitation in ctx.limitations)


def test_run_adds_the_given_environment_to_the_inherited_one(monkeypatch) -> None:
    import sys

    from thesis_review_workflow.cli import import_github_code

    monkeypatch.setenv("INHERITED_MARKER", "kept")
    script = "import os; print(os.environ['GIT_TERMINAL_PROMPT'], os.environ['INHERITED_MARKER'])"

    result = import_github_code.run([sys.executable, "-c", script], env={"GIT_TERMINAL_PROMPT": "0"})

    assert result.stdout.split() == ["0", "kept"]


def test_remove_tree_removes_read_only_git_objects(tmp_path: Path, monkeypatch) -> None:
    """Git writes pack files read-only; on Windows a plain rmtree aborts the import on them.

    POSIX deletes a read-only file from a writable directory, so the Windows rule is
    simulated: unlinking a file without its write bit fails until the bit is restored.
    """
    import os
    import stat

    from thesis_review_workflow.cli import import_github_code

    pack = tmp_path / "clone" / ".git" / "objects" / "pack" / "pack-x.pack"
    pack.parent.mkdir(parents=True)
    pack.write_bytes(b"x")
    pack.chmod(stat.S_IREAD)
    real_unlink = os.unlink
    refused: list[str] = []

    def windows_like_unlink(path, *args, **kwargs):
        dir_fd = kwargs.get("dir_fd")
        mode = os.stat(path, dir_fd=dir_fd).st_mode if dir_fd is not None else os.stat(path).st_mode
        if not mode & stat.S_IWRITE:
            refused.append(str(path))
            raise PermissionError(13, "Access is denied", str(path))
        return real_unlink(path, *args, **kwargs)

    monkeypatch.setattr(os, "unlink", windows_like_unlink)

    import_github_code.remove_tree(tmp_path / "clone")

    assert refused
    assert not (tmp_path / "clone").exists()


SHA_CODE = "1" * 40
SHA_TESTS = "2" * 40


def test_each_repo_carries_its_own_pin_and_the_single_repo_flags_still_work() -> None:
    from thesis_review_workflow.cli import import_github_code

    args = import_github_code.parse_args(
        ["case-a", "--repo", f"owner/code@{SHA_CODE[:12]}", "--repo", "https://github.com/owner/tests@v2"]
    )
    assert [(spec.canonical, spec.commit, spec.ref) for spec in args.repo_specs] == [
        ("owner/code", SHA_CODE[:12], None),
        ("owner/tests", None, "v2"),
    ]
    single = import_github_code.parse_args(["case-a", "--repo", "owner/code", "--commit", SHA_CODE])
    assert [(spec.commit, spec.ref) for spec in single.repo_specs] == [(SHA_CODE, None)]
    single = import_github_code.parse_args(["case-a", "--repo", "owner/code", "--ref", "main"])
    assert [(spec.commit, spec.ref) for spec in single.repo_specs] == [(None, "main")]
    tag = import_github_code.parse_args(["case-a", "--repo", "owner/code", "--ref", "pkg@1.2.3"])
    assert [(spec.commit, spec.ref) for spec in tag.repo_specs] == [(None, "pkg@1.2.3")]
    inline = import_github_code.parse_args(["case-a", "--repo", "git@github.com:owner/code@pkg@1.2.3"])
    assert [(spec.canonical, spec.ref) for spec in inline.repo_specs] == [("owner/code", "pkg@1.2.3")]
    scp = import_github_code.parse_args(["case-a", "--repo", "git@github.com:owner/code.git@release/1"])
    assert [(spec.canonical, spec.commit, spec.ref) for spec in scp.repo_specs] == [("owner/code", None, "release/1")]


def test_a_revision_given_twice_or_for_several_repos_at_once_is_refused(capsys) -> None:
    from thesis_review_workflow.cli import import_github_code

    cases = {
        "exactly one --repo": ["--repo", "owner/code", "--repo", "owner/tests", "--commit", SHA_CODE],
        "already names its revision": ["--repo", f"owner/code@{SHA_CODE}", "--commit", SHA_CODE],
        "either --ref or --commit": ["--repo", "owner/code", "--ref", "main", "--commit", SHA_CODE],
        "commit SHA": ["--repo", "owner/code", "--commit", "main"],
        "more than once": ["--repo", f"owner/code@{SHA_CODE}", "--repo", "Owner/Code@main"],
        "branch or tag name": ["--repo", "owner/code", "--ref=-x"],
        "--ref must be": ["--repo", "owner/code", "--ref="],
        "--commit must be": ["--repo", "owner/code", "--commit="],
        "exactly one --repo;": ["--repo", "owner/code", "--repo", "owner/tests", "--ref="],
    }
    for message, argv in cases.items():
        try:
            import_github_code.parse_args(["case-a", *argv])
        except SystemExit as raised:
            assert raised.code == 2
        else:
            raise AssertionError(f"accepted {argv}")
        assert message in capsys.readouterr().err


def fake_git_run(revisions: dict[str, str], refs: dict[str, str] | None = None):
    """A `run` stand-in: `revisions` maps what a checkout is given to the commit it lands on,
    `refs` maps fetched full ref names (`refs/remotes/origin/<branch>`, `refs/tags/<tag>`) to commits."""
    from thesis_review_workflow.cli import import_github_code

    checked_out: dict[str, str] = {}
    known_refs = refs or {}

    def fake_run(args: list[str], **kwargs: object):
        stdout, returncode = "", 0
        if args[:3] == ["gh", "repo", "view"]:
            stdout = "{}"
        elif "clone" in args:
            target = Path(args[-1])
            target.mkdir(parents=True)
            (target / "main.py").write_text("x = 1\n", encoding="utf-8")
        elif "checkout" in args:
            checked_out[args[args.index("-C") + 1]] = revisions.get(args[-1], args[-1])
        elif args[-2:] == ["rev-parse", "HEAD"]:
            stdout = checked_out.get(args[args.index("-C") + 1], "f" * 40) + "\n"
        elif "show-ref" in args:
            full_ref = args[-1]
            stdout, returncode = (f"{known_refs[full_ref]} {full_ref}\n", 0) if full_ref in known_refs else ("", 1)
        elif "--verify" in args:
            stdout = args[-1].removesuffix("^{commit}") + "\n"
        return import_github_code.CommandResult(args=args, returncode=returncode, stdout=stdout, stderr="")

    return fake_run


def test_two_repositories_pinned_to_their_own_commits_in_one_intake(tmp_path: Path, monkeypatch) -> None:
    """Code and stored test configurations in two repositories, each read at its own commit."""
    from thesis_review_workflow.cli import import_github_code

    round_dir = tmp_path / "cases/case-a/rounds/round-a"
    round_dir.mkdir(parents=True)
    monkeypatch.setattr(import_github_code, "repo_root", lambda: tmp_path)
    monkeypatch.setattr(import_github_code, "summarize_toolchain", lambda ctx: {"gh": "fixture"})
    monkeypatch.setattr(import_github_code, "command_available", lambda name: True)
    monkeypatch.setattr(import_github_code, "run", fake_git_run({SHA_CODE[:12]: SHA_CODE, SHA_TESTS: SHA_TESTS}))

    argv = ["case-a", "round-a", "--repo", f"owner/code@{SHA_CODE[:12]}", "--repo", f"owner/tests@{SHA_TESTS}"]
    assert import_github_code.main(argv) == 0

    snapshot = json.loads((round_dir / "work/github-intake/snapshot-manifest.json").read_text(encoding="utf-8"))
    assert [(row["repo"], row["ref"], row["head_sha"], row["notes"]) for row in snapshot["repositories"]] == [
        ("owner/code", SHA_CODE[:12], SHA_CODE, "pinned commit checkout"),
        ("owner/tests", SHA_TESTS, SHA_TESTS, "pinned commit checkout"),
    ]
    output = (round_dir / "outputs/github_code_intake.md").read_text(encoding="utf-8")
    assert "live ref" not in output
    assert "No intake limitations recorded by the helper." in output
    manifest = (round_dir / "inputs/github/code-manifest.generated.yml").read_text(encoding="utf-8")
    assert (
        "  - repo: owner/code\n    url: https://github.com/owner/code\n"
        f'    requested_commit: "{SHA_CODE[:12]}"\n    checkout_sha: "{SHA_CODE}"\n'
    ) in manifest
    assert f'    requested_commit: "{SHA_TESTS}"\n    checkout_sha: "{SHA_TESTS}"\n' in manifest
    for name, sha in (("owner__code", SHA_CODE), ("owner__tests", SHA_TESTS)):
        sha_file = round_dir / f"work/github-intake/{name}__standalone.checkout-sha.txt"
        assert sha_file.read_text(encoding="utf-8") == sha + "\n"


def test_a_commit_that_resolves_to_another_revision_leaves_no_pinned_checkout(tmp_path: Path, monkeypatch) -> None:
    """A tag spelled like the SHA wins git's lookup; recording it as the pinned commit would be false."""
    from thesis_review_workflow.cli import import_github_code

    round_dir = tmp_path / "cases" / "case-a" / "rounds" / "round-a"
    round_dir.mkdir(parents=True)
    monkeypatch.setattr(import_github_code, "command_available", lambda name: True)
    monkeypatch.setattr(import_github_code, "run", fake_git_run({"abc1234": SHA_TESTS}))
    ctx = make_import_context(tmp_path, round_dir)

    status, note = import_github_code.checkout_repo(ctx, "owner", "code", None, "abc1234")

    assert (status, note) == ("unavailable", "checkout failed: requested commit not resolved")
    assert not (round_dir / "work" / "code" / "owner__code__standalone").exists()
    assert ctx.workspaces == []
    assert any("abc1234" in item and SHA_TESTS in item for item in ctx.limitations)


def test_a_live_ref_or_an_unresolved_pin_is_never_recorded_as_the_commit_read(tmp_path: Path, monkeypatch) -> None:
    """A branch pin keeps its limitation; a pin whose checkout failed leaves no checkout SHA."""
    from thesis_review_workflow.cli import import_github_code

    round_dir = tmp_path / "cases/case-a/rounds/round-a"
    round_dir.mkdir(parents=True)
    monkeypatch.setattr(import_github_code, "repo_root", lambda: tmp_path)
    monkeypatch.setattr(import_github_code, "summarize_toolchain", lambda ctx: {"gh": "fixture"})
    monkeypatch.setattr(import_github_code, "command_available", lambda name: True)
    # `0000123` names a tag that points elsewhere; `x#1` is a branch.
    monkeypatch.setattr(
        import_github_code,
        "run",
        fake_git_run({"0000123": SHA_TESTS}, {"refs/remotes/origin/x#1": SHA_CODE, "refs/tags/0000123": SHA_TESTS}),
    )

    assert (
        import_github_code.main(["case-a", "round-a", "--repo", "owner/code@x#1", "--repo", "owner/tests@0000123"]) == 0
    )

    manifest = (round_dir / "inputs/github/code-manifest.generated.yml").read_text(encoding="utf-8")
    assert f'    requested_ref: "x#1"\n    checkout_sha: "{SHA_CODE}"\n' in manifest
    tests_entry = manifest.split("  - repo: owner/tests\n", 1)[1].split("pull_requests:", 1)[0]
    assert tests_entry == '    url: https://github.com/owner/tests\n    requested_commit: "0000123"\n'
    output = (round_dir / "outputs/github_code_intake.md").read_text(encoding="utf-8")
    assert "`owner/code` was imported from a live ref, not a pinned commit SHA." in output
    assert "Requested commit `0000123` in `owner/tests` resolved to" in output


def test_a_ref_resolves_only_through_an_exact_branch_or_tag(tmp_path: Path, monkeypatch) -> None:
    """`git checkout` also takes a describe string; a name no branch or tag carries selects nothing."""
    from thesis_review_workflow.cli import import_github_code

    round_dir = tmp_path / "cases" / "case-a" / "rounds" / "round-a"
    round_dir.mkdir(parents=True)
    refs = {
        "refs/remotes/origin/feature/x": SHA_CODE,
        "refs/remotes/origin/both": SHA_CODE,
        "refs/tags/both": SHA_TESTS,
    }
    monkeypatch.setattr(import_github_code, "command_available", lambda name: True)
    monkeypatch.setattr(import_github_code, "run", fake_git_run({}, refs))
    ctx = make_import_context(tmp_path, round_dir)

    assert import_github_code.checkout_repo(ctx, "owner", "code", "feature/x", None) == (
        SHA_CODE,
        "requested ref checkout",
    )
    for ref in (f"no-such-tag-1-g{SHA_TESTS[:7]}", "both"):
        assert import_github_code.checkout_repo(ctx, "owner", f"other-{len(ref)}", ref, None) == (
            "unavailable",
            "checkout failed: requested ref",
        )
        assert any(f"`{ref}`" in item and "names no fetched branch or tag" in item for item in ctx.limitations)


def test_a_refresh_whose_pin_fails_leaves_none_of_the_previous_checkout_evidence(tmp_path: Path, monkeypatch) -> None:
    from thesis_review_workflow.cli import import_github_code

    round_dir = tmp_path / "cases/case-a/rounds/round-a"
    round_dir.mkdir(parents=True)
    monkeypatch.setattr(import_github_code, "repo_root", lambda: tmp_path)
    monkeypatch.setattr(import_github_code, "summarize_toolchain", lambda ctx: {"gh": "fixture"})
    monkeypatch.setattr(import_github_code, "command_available", lambda name: True)
    monkeypatch.setattr(import_github_code, "run", fake_git_run({SHA_CODE: SHA_CODE, "abc1234": SHA_TESTS}))
    intake = round_dir / "work" / "github-intake"

    assert import_github_code.main(["case-a", "round-a", "--repo", f"owner/code@{SHA_CODE}"]) == 0
    written = {path.name.removeprefix("owner__code__standalone.") for path in intake.glob("owner__code__standalone.*")}
    assert written == set(import_github_code.STANDALONE_EVIDENCE_SUFFIXES)

    assert import_github_code.main(["case-a", "round-a", "--repo", "owner/code@abc1234", "--refresh"]) == 0
    assert not list(intake.glob("owner__code__standalone.*"))
    assert not (round_dir / "work" / "code" / "owner__code__standalone").exists()
