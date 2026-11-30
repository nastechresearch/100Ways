"""Tests for fork-consistency: the branded snapshot must stay byte-faithful to
the nastech-agent fork (no feature loss, no whole-tree churn, no brand
violations on newly-added upstream lines), and fork-local files must be
preserved into the snapshot so the pushed PR never deletes them."""

import json
import os
import stat
import subprocess

from hundredways.forkcheck import (
    ForkCheckReport,
    fork_consistency,
    preserve_fork_files,
    retired_fork_files,
    scan_brand_violations,
    source_tree_delta,
    walk_files,
)
from hundredways.rules import BrandingRules
from hundredways.updates import STAGES, UpdateManager, brand_tree


def _tree(root, files):
    for rel, content in files.items():
        p = os.path.join(root, rel)
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p, "w", encoding="utf-8") as fh:
            fh.write(content)
    return root


def _hermes_repo(tmp_path):
    hermes = tmp_path / "hermes-agent"
    hermes.mkdir()
    subprocess.run(["git", "init", "-q", str(hermes)], check=True)
    subprocess.run(["git", "-C", str(hermes), "config", "user.email", "t@t"], check=True)
    subprocess.run(["git", "-C", str(hermes), "config", "user.name", "t"], check=True)
    cli = hermes / "hermes_cli"
    cli.mkdir()
    (cli / "hermes_runner.py").write_text("def run_hermes():\n    return 'hermes-agent'\n")
    (hermes / "README.md").write_text("# Hermes Agent\nPowered by Nous Research.\n")
    subprocess.run(["git", "-C", str(hermes), "add", "-A"], check=True)
    subprocess.run(["git", "-C", str(hermes), "commit", "-q", "-m", "fake hermes"], check=True)
    return str(hermes)


def test_fork_consistency_classifies_identical_updated_added_missing(tmp_path):
    rules = BrandingRules()
    fork = _tree(tmp_path / "fork", {
        "README.md": "same\n",
        "changed.txt": "old line\n",
        "local-only.md": "fork content\n",
    })
    upstream = _tree(tmp_path / "upstream", {
        "README.md": "same\n",
        "changed.txt": "old line\n",
        "new-file.txt": "brand new\n",
    })
    # branded snapshot: README identical, changed.txt has an upstream update,
    # new-file.txt added, local-only.md present (preserved)
    branded = _tree(tmp_path / "branded", {
        "README.md": "same\n",
        "changed.txt": "new line\n",
        "new-file.txt": "brand new\n",
        "local-only.md": "fork content\n",
    })
    report = fork_consistency(str(fork), str(branded), str(upstream), rules)
    by_status = {e.path: e.status for e in report.entries}
    assert by_status["README.md"] == "identical"
    assert by_status["changed.txt"] == "updated"
    assert by_status["new-file.txt"] == "added"
    assert by_status["local-only.md"] == "identical"  # preserved verbatim
    assert report.gate_passes()
    assert report.preserved == ["local-only.md"]


def test_fork_consistency_flags_missing_upstream_file(tmp_path):
    rules = BrandingRules()
    upstream = _tree(tmp_path / "upstream", {"dropped.py": "x\n"})
    fork = _tree(tmp_path / "fork", {"dropped.py": "x\n"})
    branded = _tree(tmp_path / "branded", {})  # branding dropped it
    report = fork_consistency(str(fork), str(branded), str(upstream), rules)
    entry = next(e for e in report.entries if e.path == "dropped.py")
    assert entry.status == "missing"
    assert not report.gate_passes()


def test_fork_consistency_flags_unpreserved_fork_local_file(tmp_path):
    """An allowlisted fork-local file absent from the candidate fails the gate."""
    rules = BrandingRules()
    upstream = _tree(tmp_path / "upstream", {})
    fork = _tree(tmp_path / "fork", {".github/workflows/release.yml": "lane\n"})
    branded = _tree(tmp_path / "branded", {})  # preserve step not run
    report = fork_consistency(str(fork), str(branded), str(upstream), rules)
    entry = next(e for e in report.entries if e.path == ".github/workflows/release.yml")
    assert entry.status == "local_only"
    assert not report.gate_passes()


def test_fork_consistency_retires_unallowlisted_fork_local_file(tmp_path):
    """A fork-local file outside the preserve allowlist is policy-retired.

    Deliberately absent from the candidate (the retirement this whole change
    exists for: one-off content must not become a permanent product resident),
    surfaced in the report, and never a gate failure.
    """
    rules = BrandingRules()
    upstream = _tree(tmp_path / "upstream", {})
    fork = _tree(tmp_path / "fork", {"local.md": "fork only\n"})
    branded = _tree(tmp_path / "branded", {})  # preserve step not run
    report = fork_consistency(str(fork), str(branded), str(upstream), rules)
    entry = next(e for e in report.entries if e.path == "local.md")
    assert entry.status == "retired_by_policy"
    assert report.gate_passes()
    assert retired_fork_files(str(fork), str(upstream), rules) == ["local.md"]


def test_updated_file_added_line_brand_violation_is_reported(tmp_path):
    rules = BrandingRules()
    upstream = _tree(tmp_path / "upstream", {
        "app.py": "def hermes_brand():\n    return 'hermes'\n",
    })
    # the fork had the OLD upstream state (hermes already branded at birth)
    fork = _tree(tmp_path / "fork", {
        "app.py": "def nastech_brand():\n    return 'nastech'\n",
    })
    # upstream added a line with a NEW un-branded token; the branding pass
    # missed it -> violation with file:line
    branded = _tree(tmp_path / "branded", {
        "app.py": "def nastech_brand():\n    return 'nastech'\n# TODO Nous Research\n",
    })
    report = fork_consistency(str(fork), str(branded), str(upstream), rules)
    entry = next(e for e in report.entries if e.path == "app.py")
    assert entry.status == "updated"
    assert any(v.path == "app.py" and v.line == 3 for v in entry.violations)
    assert report.violation_count == 1
    assert not report.gate_passes()


def test_added_line_keeps_a_bare_repo_pair_the_file_preserves(tmp_path):
    """A preserved repository's second spelling is not an unbranded line.

    ``url = ".../roqianjas/hermes-account-pool.git"`` beside
    ``target_repository = "roqianjas/hermes-account-pool"`` must both stay
    inherited, or the copy step compares a URL against a repository that does
    not exist.  The brand stage keeps the pair verbatim, so an upstream update
    that adds the bare half is not a brand violation -- judging the inserted
    line on its own renames it and flags a snapshot that is already correct.
    """
    rules = BrandingRules()
    url_line = 'url = "https://github.com/roqianjas/hermes-account-pool.git"\n'
    bare_line = 'target_repository = "roqianjas/hermes-account-pool"\n'
    upstream = _tree(tmp_path / "upstream", {"app.py": url_line})
    fork = _tree(tmp_path / "fork", {"app.py": url_line})
    branded = _tree(tmp_path / "branded", {"app.py": url_line + bare_line})
    report = fork_consistency(str(fork), str(branded), str(upstream), rules)
    entry = next(e for e in report.entries if e.path == "app.py")
    assert entry.status == "updated"
    assert entry.violations == []
    assert report.gate_passes()


def test_scan_brand_violations_sweeps_whole_tree(tmp_path):
    rules = BrandingRules()
    tree = _tree(tmp_path / "tree", {
        "clean.py": "return 'nastech'\n",
        "dirty.py": "return 'hermes'\n",
        "doc.md": "by Nous Research\n",
        "package-lock.json": "name = hermes-agent\n",  # locked: skipped
    })
    hits = scan_brand_violations(str(tree), rules)
    by_path = {}
    for h in hits:
        by_path.setdefault(h.path, []).append(h.line)
    assert by_path["dirty.py"] == [1]
    assert by_path["doc.md"] == [1]
    assert "package-lock.json" not in by_path


def test_preserve_fork_files_copies_allowlisted_fork_local_content(tmp_path):
    rules = BrandingRules()
    upstream = _tree(tmp_path / "upstream", {
        "hermes_cli/main.py": "x\n",
    })
    fork = _tree(tmp_path / "fork", {
        "nastech_cli/main.py": "x\n",             # upstream twin (branded): NOT preserved
        "config/owned-assets/manifest.json": "{}\n",  # explicitly owned: preserved
        ".github/workflows/release.yml": "lane\n",    # allowlisted: preserved
        "local.md": "fork\n",                         # off-allowlist: retired
    })
    branded = _tree(tmp_path / "branded", {})
    preserved = preserve_fork_files(str(fork), str(branded), str(upstream), rules)
    assert "config/owned-assets/manifest.json" in preserved
    assert ".github/workflows/release.yml" in preserved
    assert "local.md" not in preserved
    assert "nastech_cli/main.py" not in preserved  # upstream provides it
    assert (tmp_path / "branded" / ".github" / "workflows" / "release.yml").read_text() == "lane\n"
    assert not (tmp_path / "branded" / "local.md").exists()
    # The report mirrors the copy pass: exactly the policy retirement.
    assert retired_fork_files(str(fork), str(upstream), rules) == ["local.md"]


def test_preserve_keeps_fork_only_regression_tests_for_local_release_fixes(tmp_path):
    """Branded updates must not delete the tests that prove our fork fixes work.

    PR #244 removed all three of these fork-local tests, including the canary
    gate-skip regression added by PR #259, because they had no allowlist entry.
    """
    rules = BrandingRules()
    rels = (
        "tests/pm/test_wire_write_resilience.py",
        "tests/scripts/test_canary_gate_skips.py",
        "tests/test_wait_diagnostics.py",
    )
    upstream = _tree(tmp_path / "upstream", {"hermes_cli/main.py": "x\n"})
    fork_files = {rel: f"# fork regression\nVALUE = {i}\n" for i, rel in enumerate(rels)}
    fork = _tree(tmp_path / "fork", fork_files)
    branded = _tree(tmp_path / "branded", {})
    preserved = preserve_fork_files(str(fork), str(branded), str(upstream), rules)

    assert set(preserved) == set(rels)
    assert retired_fork_files(str(fork), str(upstream), rules) == []
    for rel in rels:
        assert (tmp_path / "branded" / rel).read_text() == fork_files[rel]


def test_collision_safe_contributor_alias_is_relocated_without_duplicate(tmp_path):
    rules = BrandingRules()
    upstream = _tree(tmp_path / "upstream", {
        "contributors/emails/agent@agents-Mac-mini.local": "lower upstream record\n",
        "contributors/emails/agent@Agents-Mac-mini.local": "title upstream record\n",
    })
    fork = _tree(tmp_path / "fork", {
        # Legacy path from a pre-collision-safe candidate: it is not fork-local
        # data because it exactly matches one upstream contributor record.
        "contributors/emails/agent@agents-Mac-mini.local": "lower upstream record\n",
    })
    branded = str(tmp_path / "branded")
    brand_tree(str(upstream), branded, rules)

    preserved = preserve_fork_files(str(fork), branded, str(upstream), rules)
    report = fork_consistency(str(fork), branded, str(upstream), rules)

    email_files = sorted(walk_files(os.path.join(branded, "contributors", "emails")))
    assert len(email_files) == 2
    assert all("--case-" in path for path in email_files)
    assert preserved == []
    assert report.entries[0].status == "relocated"
    assert report.gate_passes()


def test_collision_safe_alias_retires_custom_fork_content(tmp_path):
    """Custom fork data at a legacy alias path is policy-retired, not carried.

    The alias resolution proves only byte-equality with upstream; custom
    content is fork-local extras like any other, so the preserve allowlist
    decides its fate -- outside the list it stays off the candidate.
    """
    rules = BrandingRules()
    upstream = _tree(tmp_path / "upstream", {
        "contributors/emails/agent@agents-Mac-mini.local": "lower upstream record\n",
        "contributors/emails/agent@Agents-Mac-mini.local": "title upstream record\n",
    })
    fork = _tree(tmp_path / "fork", {
        "contributors/emails/agent@agents-Mac-mini.local": "fork-specific contributor note\n",
    })
    branded = str(tmp_path / "branded")
    brand_tree(str(upstream), branded, rules)

    preserved = preserve_fork_files(str(fork), branded, str(upstream), rules)

    assert preserved == []
    assert not os.path.exists(os.path.join(branded, "contributors", "emails", "agent@agents-Mac-mini.local"))
    assert retired_fork_files(str(fork), str(upstream), rules) == [
        "contributors/emails/agent@agents-Mac-mini.local",
    ]


def test_source_tree_delta_records_added_modified_deleted_and_renamed_paths(tmp_path):
    rules = BrandingRules()
    hermes = _hermes_repo(tmp_path)
    root = str(hermes)
    (tmp_path / "hermes-agent" / "obsolete.ts").write_text("old\n")
    (tmp_path / "hermes-agent" / "changed.txt").write_text("before\n")
    subprocess.run(["git", "-C", root, "add", "-A"], check=True)
    subprocess.run(["git", "-C", root, "commit", "-q", "-m", "add delta fixtures"], check=True)
    baseline = subprocess.run(
        ["git", "-C", root, "rev-parse", "HEAD"], capture_output=True, text=True, check=True
    ).stdout.strip()

    os.remove(tmp_path / "hermes-agent" / "obsolete.ts")
    (tmp_path / "hermes-agent" / "changed.txt").write_text("after\n")
    (tmp_path / "hermes-agent" / "added.ts").write_text("new\n")
    subprocess.run(
        ["git", "-C", root, "mv", "hermes_cli/hermes_runner.py", "hermes_cli/runner_v2.py"],
        check=True,
    )
    subprocess.run(["git", "-C", root, "add", "-A"], check=True)
    subprocess.run(["git", "-C", root, "commit", "-q", "-m", "all tree delta kinds"], check=True)
    head = subprocess.run(
        ["git", "-C", root, "rev-parse", "HEAD"], capture_output=True, text=True, check=True
    ).stdout.strip()

    report = source_tree_delta(root, baseline, head, rules)

    assert report.complete
    assert report.counts == {"added": 1, "modified": 1, "deleted": 1, "renamed": 1}
    assert "obsolete.ts" in report.obsolete_mapped
    assert "nastech_cli/nastech_runner.py" in report.obsolete_mapped


def test_preserve_and_forkcheck_reject_stale_upstream_file_after_deletion(tmp_path):
    rules = BrandingRules()
    upstream = _tree(tmp_path / "upstream", {})
    fork = _tree(tmp_path / "fork", {"apps/desktop/src/app/skills/hub.tsx": "legacy\n"})
    branded = _tree(tmp_path / "branded", {})
    obsolete = {"apps/desktop/src/app/skills/hub.tsx"}

    preserved = preserve_fork_files(
        str(fork), str(branded), str(upstream), rules, obsolete_upstream_paths=obsolete
    )
    report = fork_consistency(
        str(fork), str(branded), str(upstream), rules, obsolete_upstream_paths=obsolete
    )

    assert preserved == []
    assert report.entries[0].status == "upstream_deleted"
    assert report.gate_passes()

    _tree(branded, {"apps/desktop/src/app/skills/hub.tsx": "legacy\n"})
    retained = fork_consistency(
        str(fork), str(branded), str(upstream), rules, obsolete_upstream_paths=obsolete
    )
    assert retained.entries[0].status == "stale_upstream"
    assert not retained.gate_passes()


def test_preserve_keeps_explicitly_owned_asset_after_upstream_deletion(tmp_path):
    rules = BrandingRules()
    upstream = _tree(tmp_path / "upstream", {})
    fork = _tree(tmp_path / "fork", {"assets/logo.png": "nastech asset\n"})
    branded = _tree(tmp_path / "branded", {})

    preserved = preserve_fork_files(
        str(fork),
        str(branded),
        str(upstream),
        rules,
        obsolete_upstream_paths={"assets/logo.png"},
        owned_paths={"assets/logo.png"},
    )

    assert preserved == ["assets/logo.png"]
    assert (tmp_path / "branded" / "assets" / "logo.png").read_text() == "nastech asset\n"


def test_preserve_does_not_overwrite_owned_targets_when_registry_exists(tmp_path):
    rules = BrandingRules()
    targets = {
        "apps/bootstrap-installer/public/nastech-bantu.jpg",
        "apps/desktop/public/nastech-bantu.jpg",
    }
    upstream = _tree(tmp_path / "upstream", {})
    fork = _tree(tmp_path / "fork", {target: "older fork image\n" for target in targets})
    branded = _tree(tmp_path / "branded", {
        **{target: f"current owned image: {target}\n" for target in targets},
        "config/owned-assets/manifest.json": (
            '{"apps/bootstrap-installer/public/nastech-bantu.jpg": '
            '"installer/nastech-bantu.jpg", '
            '"apps/desktop/public/nastech-bantu.jpg": '
            '"desktop/nastech-bantu.jpg"}\n'
        ),
        "config/owned-assets/installer/nastech-bantu.jpg": "current installer image\n",
        "config/owned-assets/desktop/nastech-bantu.jpg": "current desktop image\n",
    })

    preserved = preserve_fork_files(
        str(fork), str(branded), str(upstream), rules, owned_paths=targets
    )

    assert preserved == []
    for target in targets:
        assert (tmp_path / "branded" / target).read_text() == f"current owned image: {target}\n"


def test_preserve_fork_files_keeps_existing_engine_owned_registry(tmp_path):
    rules = BrandingRules()
    upstream = _tree(tmp_path / "upstream", {})
    fork = _tree(tmp_path / "fork", {
        "config/owned-assets/manifest.json": '{"assets/logo.png": "fork-logo.png"}\n',
        "config/owned-assets/fork-logo.png": "fork asset\n",
    })
    branded = _tree(tmp_path / "branded", {
        "config/owned-assets/manifest.json": '{"assets/logo.png": "engine-logo.png"}\n',
        "config/owned-assets/engine-logo.png": "engine asset\n",
    })

    preserved = preserve_fork_files(str(fork), str(branded), str(upstream), rules)

    assert preserved == []
    manifest = tmp_path / "branded" / "config/owned-assets/manifest.json"
    assert manifest.read_text() == '{"assets/logo.png": "engine-logo.png"}\n'
    assert not (tmp_path / "branded" / "config/owned-assets/fork-logo.png").exists()


def test_pipeline_includes_preserve_and_forkcheck_stages(tmp_path):
    hermes = _hermes_repo(tmp_path)
    # the fork: already branded (the nastech fork), plus a fork-local file
    fork = _tree(tmp_path / "fork", {
        "README.md": "readme\n",
        "nastech_cli/nastech_runner.py": "x\n",
        "config/owned-assets/manifest.json": "{}\n",
    })
    updates_dir = str(tmp_path / "Updates-Commits")
    res = UpdateManager(updates_dir, hermes_url=hermes, fork_root=str(fork)).run()
    assert [s.name for s in res.stages] == STAGES
    assert res.gate
    by_name = {s.name: s for s in res.stages}
    assert by_name["preserve"].status == "ok"
    assert by_name["forkcheck"].status == "ok"
    # fork-local files must be preserved into the snapshot
    assert os.path.exists(os.path.join(res.dir, "config", "owned-assets", "manifest.json"))


def test_pipeline_forkcheck_stage_skipped_without_fork_root(tmp_path):
    hermes = _hermes_repo(tmp_path)
    updates_dir = str(tmp_path / "Updates-Commits")
    res = UpdateManager(updates_dir, hermes_url=hermes).run()
    assert [s.name for s in res.stages] == STAGES
    assert res.gate
    by_name = {s.name: s for s in res.stages}
    assert by_name["forkcheck"].status == "ok"
    assert by_name["forkcheck"].detail.startswith("diff snapshot")
    # no fork_root -> empty report, no entries
    assert res.fork.entries == []


def test_forkcheck_report_summary_counts():
    report = ForkCheckReport()
    assert "0 identical" in report.summary()
    assert "0 violations" in report.summary()
    assert report.gate_passes()


def test_forkcheck_gate_fails_on_missing_file():
    from hundredways.forkcheck import ForkEntry

    report = ForkCheckReport()
    report.entries.append(ForkEntry(path="x.py", status="missing"))
    assert not report.gate_passes()
    report.entries = [ForkEntry(path="x.py", status="identical")]
    assert report.gate_passes()


def test_walk_uses_git_tracked_files_in_a_checkout(tmp_path):
    # A fork checkout is a git repo; build artifacts must not be compared.
    repo = tmp_path / "fork"
    repo.mkdir()
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    subprocess.run(["git", "-C", str(repo), "config", "user.email", "t@t"], check=True)
    subprocess.run(["git", "-C", str(repo), "config", "user.name", "t"], check=True)
    (repo / "tracked.txt").write_text("x\n")
    (repo / "website").mkdir()
    (repo / "website" / "node_modules").mkdir(parents=True)
    (repo / "website" / "node_modules" / "dep.js").write_text("// untracked junk\n")
    subprocess.run(["git", "-C", str(repo), "add", "tracked.txt"], check=True)
    subprocess.run(["git", "-C", str(repo), "commit", "-q", "-m", "c"], check=True)
    (repo / "uncommitted.txt").write_text("dirty\n")
    files = walk_files(str(repo))
    assert "tracked.txt" in files
    assert "uncommitted.txt" not in files
    assert "website/node_modules/dep.js" not in files


def test_walk_skips_node_modules_in_a_plain_tree(tmp_path):
    tree = _tree(tmp_path / "tree", {
        "a.txt": "x\n",
        "web/node_modules/pkg/index.js": "junk\n",
        "web/__pycache__/x.pyc": "junk\n",
    })
    files = walk_files(str(tree))
    assert "a.txt" in files
    assert "web/node_modules/pkg/index.js" not in files
    assert "web/__pycache__/x.pyc" not in files


def test_brand_tree_preserves_executable_bit(tmp_path):
    # upstream's `nastech`/`hermes` launcher is 0755; branding must keep it
    src = _tree(tmp_path / "src", {"hermes": "#!/usr/bin/env python3\nprint(1)\n"})
    os.chmod(os.path.join(str(src), "hermes"), 0o755)
    dst = str(tmp_path / "dst")
    brand_tree(str(src), dst, BrandingRules())
    branded = os.path.join(dst, "nastech")
    assert os.path.exists(branded)
    assert os.stat(branded).st_mode & stat.S_IXUSR
    assert open(branded).read() == "#!/usr/bin/env python3\nprint(1)\n"


def test_preserve_fork_files_carries_executable_bit(tmp_path):
    rules = BrandingRules()
    upstream = _tree(tmp_path / "upstream", {"x.txt": "1\n"})
    fork = _tree(tmp_path / "fork", {"scripts/releases/tool": "#!/bin/sh\necho hi\n"})
    os.chmod(os.path.join(str(fork), "scripts", "releases", "tool"), 0o755)
    branded = _tree(tmp_path / "branded", {"x.txt": "1\n"})
    preserved = preserve_fork_files(str(fork), str(branded), str(upstream), rules)
    assert "scripts/releases/tool" in preserved
    assert os.stat(os.path.join(str(branded), "scripts", "releases", "tool")).st_mode & stat.S_IXUSR


def test_contributor_email_upstream_paths_map_to_nastech_once(tmp_path):
    # The strict candidate policy maps an upstream-brand email path to the
    # NasTech-safe identity, then treats the matching fork record as its one
    # upstream destination rather than preserving a duplicate local record.
    rules = BrandingRules()
    upstream = _tree(tmp_path / "upstream", {
        "contributors/emails/agent@hermes.dev": "real data\n",
        "README.md": "hi\n",
    })
    fork = _tree(tmp_path / "fork", {
        "contributors/emails/agent@nastech.dev": "real data\n",
        "README.md": "hi\n",
    })
    branded = _tree(tmp_path / "branded", {
        "contributors/emails/agent@nastech.dev": "real data\n",
        "README.md": "hi\n",
    })
    report = fork_consistency(str(fork), str(branded), str(upstream), rules)
    by_status = {e.path: e.status for e in report.entries}
    assert by_status["contributors/emails/agent@nastech.dev"] == "identical"
    assert report.gate_passes()


def test_hermes_agent_subdirectory_is_not_pruned(tmp_path):
    # Regression: _walk_files used to prune ANY dir named "hermes-agent",
    # silently dropping upstream's real skills/autonomous-ai-agents/hermes-agent.
    from hundredways.updates import _walk_files

    tree = _tree(tmp_path / "tree", {
        "skills/autonomous-ai-agents/hermes-agent/SKILL.md": "# skill\n",
        "other.txt": "x\n",
    })
    files = _walk_files(str(tree))
    assert "skills/autonomous-ai-agents/hermes-agent/SKILL.md" in files
    assert "other.txt" in files


def test_pipeline_records_and_removes_known_upstream_deletion(tmp_path):
    hermes = _hermes_repo(tmp_path)
    obsolete = os.path.join(hermes, "apps", "desktop", "src", "app", "skills", "hub.tsx")
    os.makedirs(os.path.dirname(obsolete), exist_ok=True)
    with open(obsolete, "w", encoding="utf-8") as handle:
        handle.write("legacy hub\n")
    subprocess.run(["git", "-C", hermes, "add", "-A"], check=True)
    subprocess.run(["git", "-C", hermes, "commit", "-q", "-m", "add legacy hub"], check=True)

    updates_dir = str(tmp_path / "Updates-Commits")
    first = UpdateManager(updates_dir, hermes_url=hermes).run()
    assert first.gate

    fork = _tree(
        tmp_path / "fork",
        {"apps/desktop/src/app/skills/hub.tsx": "legacy hub\n"},
    )
    os.remove(obsolete)
    subprocess.run(["git", "-C", hermes, "add", "-A"], check=True)
    subprocess.run(["git", "-C", hermes, "commit", "-q", "-m", "remove legacy hub"], check=True)

    second = UpdateManager(updates_dir, hermes_url=hermes, fork_root=str(fork)).run()
    delta = second.source_delta

    assert second.gate
    assert delta.complete
    assert delta.counts["deleted"] == 1
    assert "apps/desktop/src/app/skills/hub.tsx" in delta.obsolete_mapped
    candidate_hub = os.path.join(
        second.dir, "apps", "desktop", "src", "app", "skills", "hub.tsx"
    )
    assert not os.path.exists(candidate_hub)
    statuses = {entry.path: entry.status for entry in second.fork.entries}
    assert statuses["apps/desktop/src/app/skills/hub.tsx"] == "upstream_deleted"
    with open(second.manifest_path, encoding="utf-8") as handle:
        manifest = json.load(handle)
    assert manifest["source_delta"]["complete"] is True
    assert manifest["source_delta"]["counts"]["deleted"] == 1


def test_forkcheck_registry_retirement_is_sanctioned_not_a_failure(tmp_path):
    """A fork registry-source file the authoritative engine registry no longer
    owns is a reviewable retirement (engine-side manifest diff = evidence),
    not a fork-local-unpreserved gate failure."""
    rules = BrandingRules()
    upstream = _tree(tmp_path / "upstream", {})
    fork = _tree(tmp_path / "fork", {
        "config/owned-assets/manifest.json": '{"assets/logo.png": "fork-logo.png"}\n',
        "config/owned-assets/fork-logo.png": "fork asset\n",
        "assets/logo.png": "fork logo bytes\n",
    })
    branded = _tree(tmp_path / "branded", {
        "config/owned-assets/manifest.json": '{"assets/logo.png": "engine-logo.png"}\n',
        "config/owned-assets/engine-logo.png": "engine asset\n",
        "assets/logo.png": "engine logo bytes\n",
    })
    report = fork_consistency(str(fork), str(branded), str(upstream), rules)
    by_path = {entry.path: entry.status for entry in report.entries}
    assert by_path["config/owned-assets/fork-logo.png"] == "registry_retired"
    assert report.statuses.get("registry_retired") == 1
    # the fork target "assets/logo.png" survives (locked binary asset or updated)
    assert by_path["assets/logo.png"] in ("updated", "locked")
    assert report.gate_passes()


def test_forkcheck_registry_file_still_fails_without_authoritative_registry(tmp_path):
    """Without the engine's authoritative registry in the candidate, a fork
    registry-source file that vanished is still a fork-local-unpreserved gate
    failure (no evidence of an intentional retirement)."""
    rules = BrandingRules()
    upstream = _tree(tmp_path / "upstream", {})
    fork = _tree(tmp_path / "fork", {
        "config/owned-assets/manifest.json": "{}\n",
        "config/owned-assets/retired.png": "x\n",
    })
    branded = _tree(tmp_path / "branded", {})
    report = fork_consistency(str(fork), str(branded), str(upstream), rules)
    assert report.statuses.get("local_only", 0) >= 1
    assert not report.gate_passes()


def test_forkcheck_owned_source_missing_from_candidate_still_fails(tmp_path):
    """A registry source the authoritative manifest STILL declares but that is
    absent from the candidate is a broken materialization -- it must keep
    failing (local_only), not be blessed as a retirement."""
    rules = BrandingRules()
    upstream = _tree(tmp_path / "upstream", {})
    fork = _tree(tmp_path / "fork", {
        "config/owned-assets/manifest.json": '{"assets/keep.png": "keep.png"}\n',
        "config/owned-assets/keep.png": "keep bytes\n",
    })
    # branded declares keep.png but is missing the file (materialization bug)
    branded = _tree(tmp_path / "branded", {
        "config/owned-assets/manifest.json": '{"assets/keep.png": "keep.png"}\n',
    })
    report = fork_consistency(str(fork), str(branded), str(upstream), rules)
    by_path = {entry.path: entry.status for entry in report.entries}
    assert by_path["config/owned-assets/keep.png"] == "local_only"
    assert not report.gate_passes()
