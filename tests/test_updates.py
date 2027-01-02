"""Tests for the ordered update pipeline: staged runs, folder-name branding,
release zip layout, sequential numbering, and reports."""

import ast
import asyncio
import json
import logging
import os
import re
import shutil
import subprocess
import sys
import threading
import types
import zipfile
from pathlib import Path

import pytest

from hundredways import conformance, updates
from hundredways.assets import OwnedAssets
from hundredways.integrity import audit_candidate_tree
from hundredways.updates import (
    STAGES,
    STORE_CREDENTIALS,
    STORE_REST_CREDENTIALS,
    AgentsChainCapError,
    AssetsWorkerIndexError,
    BloblessCheckoutAnchorError,
    BrowseBudgetDdlError,
    BrowseBudgetFlockTestError,
    ChannelReaderUserAgentError,
    DocsSearchHydrationGateError,
    ForkLaneReleaseEditError,
    FreeRunnerParallelismError,
    GatewayAllowlistReloadError,
    GatewayPluginGateError,
    NastechSuitePinError,
    PluginCatalogAdmissionError,
    PluginCatalogNoTmpError,
    SetThemeCatalogLineError,
    StoreLaneGateError,
    TermuxAptKeyDocError,
    UpdateManager,
    UnsignedDarwinBuildEnvError,
    WindowsRealGitLocateError,
    _BROWSE_BUDGET_EDITS,
    _BROWSE_OVERSLEEP_SKIP,
    _BROWSE_STARTUP_SKIP,
    _BROWSE_BUDGET_TEST_REL,
    _CONFTEST,
    _DOCS_PUBLIC_ORIGIN,
    _ENDPOINT_PIN_MARK,
    _GUEST_IDENTITY_TESTS,
    _HARDENED_PREPARE_SCRIPT,
    _LANES_DEFAULT,
    _LANES_DEFAULT_FORK,
    _TAG_ADMISSION_TESTS,
    _TAG_ADMISSION_TESTS_EDITS,
    _APPROVALS_SUGGEST_TESTS,
    _APPROVALS_SUGGEST_TESTS_EDITS,
    _DOWNLOAD_SURFACE_TESTS,
    _DOWNLOAD_SURFACE_TESTS_EDITS,
    _AUTOUPDATE_PROMOTION_TESTS,
    _AUTOUPDATE_PROMOTION_TESTS_EDITS,
    _AUTOUPDATE_INSPECTION_TESTS,
    _AUTOUPDATE_INSPECTION_TESTS_EDITS,
    _RELEASE_R2_TESTS,
    _RELEASE_R2_TESTS_EDITS,
    _RELEASE_CHANNELS_NATIVE_TESTS,
    _RELEASE_CHANNELS_NATIVE_TESTS_EDITS,
    _HTTPS_ORIGIN_HEAD_TESTS,
    _HTTPS_ORIGIN_HEAD_TESTS_EDITS,
    _MUSL_BOOTSTRAP_TESTS,
    _MUSL_BOOTSTRAP_TESTS_EDITS,
    _CANARY_APT_RETENTION_TESTS,
    _CANARY_APT_RETENTION_TESTS_EDITS,
    _DESKTOP_BUILD_CACHE_TESTS,
    _DESKTOP_BUILD_CACHE_TESTS_EDITS,
    _BUNDLE_NATIVE_TESTS,
    _BUNDLE_NATIVE_TESTS_EDITS,
    _CODE_HEALTH_TESTS,
    _CODE_HEALTH_TESTS_EDITS,
    _RELEASE_ARTIFACTS_TESTS,
    _RELEASE_ARTIFACTS_TESTS_EDITS,
    _CANARY_RELEASE_PIPELINE_TESTS,
    _CANARY_RELEASE_PIPELINE_TESTS_EDITS,
    _RELEASE_CHANNELS_TESTS,
    _RELEASE_CHANNELS_TESTS_EDITS,
    _RELEASE_ENTRYPOINT,
    _RELEASE_ENTRYPOINT_EDITS,
    _RELEASE_ENTRYPOINT_TESTS,
    _RELEASE_ENTRYPOINT_TESTS_EDITS,
    _RELEASE_LANES_TESTS,
    _RELEASE_LANES_TESTS_EDITS,
    _STABLE_RELEASE_TESTS,
    _STABLE_RELEASE_TESTS_EDITS,
    _SKILL_DESC_FULL_NEW,
    _SKILL_DESC_FULL_OLD,
    _PROMPT_SURFACE_CHARS_PER_TOKEN,
    _UPSTREAM_PREPARE_SCRIPT,
    _BROWSE_DDL_GUARDED,
    _BROWSE_DDL_UNGUARDED,
    _BROWSE_RECONCILE_REL,
    _DEV_GUIDE_DIR,
    _DEV_GUIDE_DIR_CURRENT,
    _agents_chain,
    _reconcile_agents_md_chain_cap,
    _reconcile_assets_worker_config,
    _reconcile_assets_worker_index,
    _reconcile_anon_surface_copy,
    _reconcile_apt_pool_first_char,
    _reconcile_blobless_merge_base_jobs,
    _reconcile_browse_budget_flock_tests,
    _reconcile_browse_ddl_budget_guard,
    _reconcile_channel_reader_user_agent,
    _reconcile_ci_runner_budgets,
    _reconcile_connector_test_guest_offline,
    _reconcile_credential_display_test,
    _reconcile_desktop_export_order,
    _reconcile_browser_log_redaction_keys,
    _reconcile_catalog_ensure_sorted_installed,
    _reconcile_ci_budgets_js_legs,
    _reconcile_desktop_smoke_controller_ref,
    _reconcile_desktop_workflow_canary_tags,
    _reconcile_desktop_workflow_notary_preflight,
    _reconcile_floating_promise_sites,
    _reconcile_js_check_skip_containment,
    _reconcile_pm_wire_write_resilience,
    _reconcile_pnpm_lock_final_sync,
    _reconcile_pnpm_minimum_release_age_exclusions,
    _reconcile_pnpm_workspace_exclusions,
    _reconcile_npmrc_min_release_age_exclude_brand,
    _reconcile_shared_named_export_order,
    _reconcile_signing_gated_defaults,
    _reconcile_ui_tui_import_order,
    _reconcile_desktop_import_order,
    _reconcile_desktop_overview_link_expectation,
    _reconcile_workflow_with_duplicates,
    _reconcile_e2e_manual_only_triggers,
    _reconcile_kanban_worker_argv_sorted_expectation,
    _reconcile_codeql_trusted_pins,
    _reconcile_handoff_env_pins_after_replay,
    _reconcile_commit_claim_trust_boundary,
    _reconcile_native_chromium_deferral,
    _reconcile_release_artifacts_download_helpers,
    _sort_brand_import_statements,
    _sort_brand_named_export_blocks,
    _sort_brand_named_import_blocks,
    _reconcile_brand_relative_export_order,
    _reconcile_desktop_notification_timer_teardown,
    _reconcile_installer_script_e2e_quiescence,
    _reconcile_pm_client_slow_worker_exit,
    _reconcile_pm_client_worker_wait_test,
    _reconcile_update_takeover_watchdog,
    _reconcile_windows_e2e_mode_a_timeout,
    _reconcile_windows_e2e_open_app_update_churn,
    _reconcile_windows_install_update_e2e_timeout,
    _reconcile_installer_script_e2e_quiescence,
    _reconcile_pm_client_slow_worker_exit,
    _reconcile_pm_client_worker_wait_test,
    _reconcile_update_takeover_watchdog,
    _reconcile_windows_e2e_mode_a_timeout,
    _reconcile_windows_e2e_open_app_update_churn,
    _reconcile_windows_install_update_e2e_timeout,
    _reconcile_desktop_path_fixtures,
    _reconcile_desktop_skin_alias,
    _reconcile_docusaurus_site_config,
    _reconcile_algolia_docsearch_credentials,
    _reconcile_install_ps1_store_guard_test,
    _reconcile_js_test_timeouts,
    _reconcile_packaged_payload_run_agent_bytes,
    _reconcile_locale_key_order,
    _reconcile_preserved_brand_text,
    _reconcile_python_slow_runner_wait_budgets,
    _reconcile_python_test_timeout,
    _reconcile_sync_wait_budgets,
    _reconcile_windows_boot_lifecycle_race,
    _reconcile_windows_real_git_locate,
    _reconcile_docs_posix_separators,
    _reconcile_fork_runner_linearity_budgets,
    _reconcile_docs_search_hydration_gate,
    _reconcile_drop_vercel_deploy_job,
    _reconcile_fork_skill_catalogs,
    _reconcile_fork_skill_sidebars,
    _reconcile_fork_lane_release_surface,
    _reconcile_free_runner_js_lane,
    _reconcile_free_runner_parallelism,
    _reconcile_gateway_allowlist_live_reload,
    _reconcile_gateway_plugin_gate_native_ticket,
    _reconcile_guest_identity_stub,
    _reconcile_install_ps1_store_guard_test,
    _reconcile_locale_key_order,
    _reconcile_lock_record,
    _reconcile_managed_gateway_wire_headers,
    _reconcile_nastech_home_env_prefix,
    _reconcile_pinned_source_clones,
    _reconcile_plugin_catalog_admission,
    _reconcile_plugin_catalog_no_tmp,
    _reconcile_plugin_guard_trusted_installer_hosts,
    _reconcile_catalog_redirect_host_test,
    _reconcile_gateway_contract_openrpc,
    _reconcile_serve_handler_ledger,
    _reconcile_sqlite3_cli_refusal_test,
    _reconcile_portable_shebang,
    _reconcile_portal_override_test_collision,
    _reconcile_preserved_brand_text,
    _reconcile_prompt_surface_snapshot,
    _reconcile_python_test_timeout,
    _reconcile_set_theme_catalog_line,
    _reconcile_sigv4_vectors,
    _reconcile_skill_description_hardline,
    _reconcile_skill_docs_order,
    _reconcile_fork_release_divergence,
    _collapse_duplicate_publication_helpers,
    _upstream_python_shape,
    _resolve_owned_plane_whole_file,
    ForkDivergenceMergeError,
    _merge_fork_edits,
    _resolve_pnpm_lock_divergence,
    _sync_lockfile_importers_to_manifests,
    _resolve_import_conflict_hunks,
    _resolve_collision_taking_branded_test,
    _resolve_hunks_taking_ours_keep_manifest_deps,
    _reconcile_pnpm_ui_integrity,
    _reconcile_pnpm_importer_key_order,
    _reconcile_pnpm_deps_hash,
    _nix_pnpm_deps_got,
    _PNPM_DEPS_HASH_REL,
    PnpmDepsHashError,
    _reconcile_store_gate_covers_the_lane,
    _reconcile_telegram_mention_context_lengths,
    _reconcile_dead_api_defaults,
    _reconcile_domains,
    _reconcile_security_contact,
    _reconcile_termux_apt_signing_key,
    _reconcile_test_endpoint_defaults,
    _reconcile_ui_scope_pins,
    _reconcile_uv_lock_file,
    _reconcile_unsigned_darwin_build_env,
    _reconcile_vercel_prepare,
    _reconcile_windows_boot_lifecycle_race,
    _reconcile_windows_suspend_observation,
    _reconcile_fifo_compaction_trigger_margin,
    _FIFO_COMPACTION_EDITS,
    _FIFO_COMPACTION_TEST_REL,
    FifoCompactionTriggerMarginError,
    _reconcile_termux_build_toolchain,
    _TERMUX_BUILD_TOOLCHAIN_AFTER,
    _TERMUX_BUILD_TOOLCHAIN_BEFORE,
    _TERMUX_BUILD_TOOLCHAIN_REL,
    TermuxBuildToolchainError,
    _reconcile_termux_tui_setup_gate,
    _TERMUX_TUI_SETUP_GATE_STUBS,
    _TERMUX_TUI_STUB_BEFORE,
    _TERMUX_TUI_STUB_AFTER,
    _TERMUX_TUI_SETUP_GATE_EDITS,
    _TERMUX_TUI_SETUP_GATE_REL,
    _TERMUX_TUI_GATE_FAKE_EDITS,
    TermuxTuiSetupGateError,
    _reconcile_canary_unsigned_dispatch,
    _CANARY_DISPATCH_INPUT_BEFORE,
    _CANARY_DISPATCH_INPUT_AFTER,
    _CANARY_RELEASE_PY_BEFORE,
    _CANARY_RELEASE_PY_AFTER,
    _CANARY_DISPATCH_TEST_BEFORE,
    _CANARY_DISPATCH_TEST_AFTER,
    _CANARY_DISPATCH_TEST_REL,
    CanaryUnsignedDispatchError,
    _WINDOWS_SUSPEND_BUDGET_S,
    _WINDOWS_SUSPEND_ONE_SHOT,
    _WINDOWS_SUSPEND_TEST_REL,
    _WINDOWS_SUSPEND_WAIT,
    WindowsSuspendObservationError,
    _reconcile_orphan_picker_fake,
    _ORPHAN_PICKER_TEST_MIRRORED,
    _ORPHAN_PICKER_TEST_REL,
    OrphanPickerFakeError,
    _STABLE_RELEASE_GRAPH_TESTS,
    _STABLE_RELEASE_GRAPH_TESTS_EDITS,
    _STABLE_RELEASE_GRAPH_TESTS_MARK,
    _NASTECH_UI_INTEGRITY,
    _SET_THEME_CATALOG_BUDGET,
    _SET_THEME_LONG,
    _SET_THEME_SHORT,
    _SET_THEME_SOURCE_REL,
    _UI_SCOPE_ASSET_EVIDENCE,
    UiRegistryLookupError,
    UiScopePinError,
    WindowsHolderClockWaitError,
    _LIVE_HOLDER_EDITS,
    _LIVE_HOLDER_JOIN_REL,
    _UPSTREAM_LIVE_HOLDER_FIX_MARKERS,
    _upstream_live_holder_fix_supersedes,
    _UPSTREAM_R6_HOLDER_FIX_MARKERS,
    _upstream_r6_holder_fix_supersedes,
    _R6_CHECKOUT_HOLDER_CLOCK,
    _R6_CHECKOUT_HOLDER_EVENT,
    _R6_CHECKOUT_HOLDER_REL,
    PagesReleasePlaneAnchorError,
    _PAGES_BUNDLE_SMOKE_REL,
    _PAGES_CHANNEL_BUILD_REL,
    _PAGES_CHANNEL_TESTS_REL,
    _PAGES_DEPLOY_SITE_REL,
    _PAGES_R2_HOST_REL,
    _PAGES_R2_SCOPE_REL,
    _PAGES_RELEASE_EDITS,
    _PAGES_SOURCE_RELEASES_REL,
    _PAGES_TS_CHECKOUT_SOURCE_REL,
    TermuxAptFeedAnchorError,
    _APT_CHECK_APT_REL,
    _APT_FEED_EDITS,
    _APT_STABLE_RELEASES_DOC_REL,
    _APT_TERMUX_DOC_REL,
    _APT_TERMUX_DOC_ZH_REL,
    DesktopReleaseLegAnchorError,
    _BUNDLED_LEG_MARKERS,
    _BUNDLED_WORKFLOW_EDITS,
    _BUNDLED_MOVED_LEG_EDITS,
    _BUNDLED_WORKFLOW_REL,
    _BUNDLED_UNSIGNED_LEGS_OLD_3,
    _BUNDLED_UNSIGNED_LEGS_OLD_3_MOVED,
    _BUNDLED_UNSIGNED_LEGS_NEW_3_MOVED,
    _BUNDLED_UNSIGNED_LEGS_OLD_4,
    _BUNDLED_UNSIGNED_LEGS_OLD_4_MOVED_2,
    _BUNDLED_UNSIGNED_LEGS_NEW_4_MOVED_2,
    _reconcile_desktop_release_leg_guards,
    _reconcile_termux_apt_flat_feed,
    _reconcile_github_pages_release_plane,
    GitHubReleaseHandoffAnchorError,
    _HANDOFF_MODULE_REL,
    _HANDOFF_R2_REL,
    _HANDOFF_ADMISSION_TEST_REL,
    _HANDOFF_SMOKE_TEST_REL,
    _HANDOFF_SMOKE_WORKFLOW_REL,
    _HANDOFF_STAGING_TEST_REL,
    _HANDOFF_SURFACES,
    _HANDOFF_MODULE_OLD_4,
    _HANDOFF_MODULE_OLD_4_MOVED,
    _HANDOFF_MOVED_EDITS,
    _reconcile_github_release_handoff_plane,
    _HANDOFF_ADMISSION_STALE_BLOCK,
    _HANDOFF_BUNDLED_WORKFLOW_NEW_8,
    _reconcile_handoff_admission_origin_final,
    _reconcile_validate_installed_ld_paths,
    _reconcile_r2_fork_deltas,
    ChannelStoreSeamAnchorError,
    _CHANNEL_SEAM_CANARY_WORKFLOW_REL,
    _CHANNEL_SEAM_RELEASES_REL,
    _CHANNEL_SEAM_STABLE_WORKFLOW_REL,
    _CHANNEL_SEAM_SURFACES,
    _reconcile_channel_store_selection,
    _reconcile_windows_holder_clock_waits,
    _sigv4_vector_signature,
    _split_prompt_surface_tiers,
    brand_tree,
    compare_trees,
    read_manifest_with_subjects,
    split_manifest_subjects,
    fork_manifest_upstream_sha,
    next_update_number,
    package_zip,
    reconcile_tree,
    update_path,
    verify_branded,
)
from hundredways.rules import BrandingRules, collision_safe_path_map
from tests.conftest import commit, git, git_repo


def _hermes_repo(tmp_path):
    """A fake upstream 'hermes-agent' repo with a brandable folder+file."""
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


def test_fork_manifest_upstream_sha_enables_ephemeral_ci_delta_baseline(tmp_path):
    hermes = _hermes_repo(tmp_path)
    baseline = subprocess.check_output(
        ["git", "-C", hermes, "rev-parse", "HEAD"], text=True
    ).strip()
    fork = tmp_path / "nastech-agent"
    fork.mkdir()
    (fork / "manifest.json").write_text(json.dumps({"upstream_sha": baseline}))
    (tmp_path / "hermes-agent" / "added.py").write_text("value = 'new'\n")
    subprocess.run(["git", "-C", hermes, "add", "-A"], check=True)
    subprocess.run(["git", "-C", hermes, "commit", "-q", "-m", "add source file"], check=True)

    result = UpdateManager(
        str(tmp_path / "Updates-Commits"),
        hermes_url=hermes,
        fork_root=str(fork),
    ).run()

    assert fork_manifest_upstream_sha(str(fork)) == baseline
    assert result.gate
    assert result.source_delta.complete
    assert result.source_delta.baseline_sha == baseline
    assert result.source_delta.counts["added"] == 1


def test_pipeline_runs_15_stages(tmp_path):
    hermes = _hermes_repo(tmp_path)
    updates_dir = str(tmp_path / "Updates-Commits")
    res = UpdateManager(updates_dir, hermes_url=hermes).run()
    assert res.gate
    assert [s.name for s in res.stages] == STAGES
    assert all(s.status in {"ok", "skip"} for s in res.stages)
    by_name = {s.name: s for s in res.stages}
    assert by_name["report"].status == "ok"
    assert by_name["manifest"].status == "ok"


def test_folder_and_file_names_are_branded(tmp_path):
    hermes = _hermes_repo(tmp_path)
    updates_dir = str(tmp_path / "Updates-Commits")
    res = UpdateManager(updates_dir, hermes_url=hermes).run()
    assert os.path.exists(os.path.join(res.dir, "nastech_cli", "nastech_runner.py"))
    assert not os.path.exists(os.path.join(res.dir, "hermes_cli", "hermes_runner.py"))
    renamed = {e.mapped_path for e in res.diff.entries if e.action == "renamed"}
    assert "nastech_cli/nastech_runner.py" in renamed


def test_case_colliding_contributor_records_are_disambiguated_without_data_loss(tmp_path):
    src = tmp_path / "hermes-agent"
    dst = tmp_path / "candidate"
    emails = src / "contributors" / "emails"
    emails.mkdir(parents=True)
    lower = emails / "agent@agents-Mac-mini.local"
    title = emails / "agent@Agents-Mac-mini.local"
    lower.write_text("first distinct contributor record\n")
    title.write_text("second distinct contributor record\n")

    rules = BrandingRules()
    paths = [
        "contributors/emails/agent@agents-Mac-mini.local",
        "contributors/emails/agent@Agents-Mac-mini.local",
    ]
    path_map = collision_safe_path_map(paths, rules)
    assert len({target.casefold() for target in path_map.values()}) == 2
    assert all("--case-" in target for target in path_map.values())

    brand_tree(str(src), str(dst), rules)
    assert (dst / path_map[paths[0]]).read_text() == lower.read_text()
    assert (dst / path_map[paths[1]]).read_text() == title.read_text()
    assert verify_branded(str(src), str(dst), rules).failed == []
    assert not [issue for issue in audit_candidate_tree(dst) if issue.code == "case-collision"]


def test_desktop_export_order_is_reconciled_after_nastech_rename(tmp_path):
    candidate = tmp_path / "candidate"
    plugin = candidate / "apps" / "desktop" / "src" / "contrib" / "plugin.ts"
    sdk = candidate / "apps" / "desktop" / "src" / "sdk" / "index.ts"
    plugin.parent.mkdir(parents=True)
    sdk.parent.mkdir(parents=True)
    plugin.write_text(
        "export type { PluginSettingsPage, PluginSettingsSubpage } from './settings-pages'\n"
        "import type { Contribution } from './types'\n"
        "\n"
        "export type { PluginRestOptions } from '@/nastech'\n"
        "export type { NastechOpenTarget } from '@/lib/nastech-open-target'\n"
        "export type { PluginAppActionId, PluginAppActionInfo, PluginRunActionResult } from '@/lib/keybinds/plugin-actions'\n"
        "export type { PluginNativeNotificationInput, PluginNotificationAction } from '@/store/native-notifications'\n"
        "export type { PetMessageTone, PetSayOptions } from '@/store/pet-plugin-messages'\n",
        encoding="utf-8",
    )
    sdk.write_text(
        "/** Grab-to-pan for overflow containers (boards, timelines, wide tables) —\n"
        " *  the shared scrub primitive; don't hand-roll drag-to-scroll. */\n"
        "export { type GrabScroll, useGrabScroll } from '@/hooks/use-grab-scroll'\n"
        "/** Localized copy. `useI18n` reuses the app's strings; `usePluginI18n(id)` +\n"
        " *  `ctx.i18n.register` let a plugin ship its OWN locale bundles, scoped like\n"
        " *  `ctx.storage` and resolved against the app's active locale — no core edit. */\n"
        "export {\n  type Locale,\n  type PluginI18n,\n  type PluginLocaleBundles,\n  type PluginMessages,\n  type PluginMessageValue,\n  type PluginTranslate,\n  useI18n,\n  usePluginI18n\n} from '@/i18n'\n"
        "/** The live gateway instance type — for typing the `gateway` prop `McpTab`\n"
        " *  takes; obtain the instance from `host.getGateway()`. */\n"
        "export type { NastechGateway } from '@/nastech'\n"
        "/** THE way to run a decorative rAF animation (avatars, shimmer, sprites):\n"
        " *  fps budget + hidden/minimized/unfocused pause + idle dormancy + teardown.\n"
        " *  Plugins must route animation clocks through this instead of raw rAF loops\n"
        " *  so a disabled plugin or an empty roster costs zero frames. */\n"
        "export { type BudgetedLoop, type BudgetedLoopOptions, createBudgetedLoop } from '@/lib/budgeted-loop'\n"
        "export { compactNumber } from '@/lib/format'\n"
        "export { cn } from '@/lib/utils'\n"
        "export { THEMES_AREA } from '@/themes/user-themes'\n",
        encoding="utf-8",
    )

    changed = _reconcile_desktop_export_order(str(candidate))
    assert set(changed) == {
        "apps/desktop/src/contrib/plugin.ts",
        "apps/desktop/src/sdk/index.ts",
    }
    plugin_text = plugin.read_text(encoding="utf-8")
    sdk_text = sdk.read_text(encoding="utf-8")
    assert plugin_text.index("@/lib/keybinds/plugin-actions") < plugin_text.index("@/lib/nastech-open-target")
    assert plugin_text.index("@/lib/nastech-open-target") < plugin_text.index("@/nastech")
    assert plugin_text.index("@/nastech") < plugin_text.index("@/store/native-notifications")
    assert plugin_text.index("@/store/native-notifications") < plugin_text.index("@/store/pet-plugin-messages")
    # Non-`@/` exports and the import that separates them stay untouched.
    assert plugin_text.startswith(
        "export type { PluginSettingsPage, PluginSettingsSubpage } from './settings-pages'\n"
        "import type { Contribution } from './types'\n"
    )
    assert sdk_text.index("@/lib/budgeted-loop") < sdk_text.index("@/nastech")
    assert sdk_text.index("@/lib/format") < sdk_text.index("@/nastech")
    assert sdk_text.index("@/lib/utils") < sdk_text.index("@/nastech")


def test_desktop_export_order_moves_branded_statements_to_sorted_position(tmp_path):
    candidate = tmp_path / "candidate"
    sdk = candidate / "apps" / "desktop" / "src" / "sdk" / "index.ts"
    sdk.parent.mkdir(parents=True)
    sdk.write_text(
        "export { pluginSettingsHref } from '@/contrib/settings-pages'\n"
        "/** The live gateway instance type — for typing the `gateway` prop `ConnectorsTab`\n"
        " *  takes; obtain the instance from `host.getGateway()`. */\n"
        "export type { NastechGateway } from '@/nastech'\n"
        "export { type GrabScroll, useGrabScroll } from '@/hooks/use-grab-scroll'\n"
        "export { triggerHaptic as haptic } from '@/lib/haptics'\n"
        "export { completeMcpDesktopOAuth } from '@/lib/mcp-dashboard-oauth'\n"
        "export * as icons from '@/lib/icons'\n"
        "export type { NastechOpenTarget } from '@/lib/nastech-open-target'\n"
        "export { isSubmitEnter } from '@/lib/ime'\n"
        "export { LruCache } from '@/lib/lru-cache'\n"
        "export { catalogProviderMatches } from '@/lib/model-options'\n"
        "export { cn } from '@/lib/utils'\n"
        "export type { StatusResponse } from '@/types/nastech'\n"
        "export { useStore as useValue } from '@nanostores/react'\n"
        "export { retintTheme, themeHue } from '@/themes/retint'\n"
        "export type { DesktopTheme } from '@/themes/types'\n"
        "export { compactNumber } from '@nastech/shared'\n",
        encoding="utf-8",
    )

    changed = _reconcile_desktop_export_order(str(candidate))
    assert changed == ["apps/desktop/src/sdk/index.ts"]
    text = sdk.read_text(encoding="utf-8")
    assert text.index("'@/lib/utils'") < text.index("'@/nastech'")
    assert text.index("'@/nastech'") < text.index("'@/themes/retint'")
    assert text.index("'@/lib/ime'") < text.index("'@/lib/nastech-open-target'")
    assert text.index("'@/lib/model-options'") < text.index("'@/lib/nastech-open-target'")
    assert text.index("'@nanostores/react'") < text.index("'@nastech/shared'")
    # The JSDoc travels with its statement instead of being orphaned.
    assert (
        "/** The live gateway instance type" in text
        and text.index("/** The live gateway instance type")
        < text.index("export type { NastechGateway }")
    )


def test_shared_relative_export_run_is_re_sorted_after_the_rename(tmp_path):
    """Renaming ``./hermes-cloud`` to ``./nastech-cloud`` moves that path lexically
    past ``./i18n``, and ``perfectionist/sort-exports`` is an error in the
    workspace ESLint config -- so the renamed run goes back into module-path
    order instead of weakening the lint policy.
    """
    candidate = tmp_path / "candidate"
    shared = candidate / "apps" / "shared" / "src" / "index.ts"
    shared.parent.mkdir(parents=True)
    shared.write_text(
        "export * from './gateway-events'\n"
        "export { NASTECH_CLOUD_MANAGED, isNastechCloudUrl } from './nastech-cloud'\n"
        "export {\n"
        "  applyDocumentLocale,\n"
        "  type EndonymLocale,\n"
        "  isRecord,\n"
        "  LOCALE_ENDONYMS,\n"
        "  mergeTranslations,\n"
        "  RTL_LOCALES,\n"
        "  type TranslationOverride\n"
        "} from './i18n'\n"
        "export { type FuzzyMatch, fuzzyRank } from './fuzzy'\n",
        encoding="utf-8",
    )
    # A foreign-source statement breaks the run; it must stay untouched.
    other = candidate / "apps" / "shared" / "src" / "other.ts"
    other.write_text(
        "export { compactNumber } from './format'\n"
        "export type { NastechGateway } from '@/nastech'\n"
        "export { thing } from './zebra'\n"
        "export { widget } from './alpha'\n",
        encoding="utf-8",
    )
    # An unrenamed upstream block is a fixed point: no edit without a rename.
    plain = candidate / "apps" / "shared" / "src" / "plain.ts"
    plain.write_text(
        "export { a } from './zebra'\n"
        "export { b } from './alpha'\n",
        encoding="utf-8",
    )

    changed = _reconcile_brand_relative_export_order(str(candidate))

    assert changed == ["apps/shared/src/index.ts"]
    text = shared.read_text(encoding="utf-8")
    assert text.index("'./fuzzy'") < text.index("'./gateway-events'")
    assert text.index("'./gateway-events'") < text.index("'./i18n'")
    assert text.index("'./i18n'") < text.index("'./nastech-cloud'")
    # each multi-line statement travels whole
    assert "  LOCALE_ENDONYMS,\n" in text and "  RTL_LOCALES,\n" in text
    other_text = other.read_text(encoding="utf-8")
    assert other_text == (
        "export { compactNumber } from './format'\n"
        "export type { NastechGateway } from '@/nastech'\n"
        "export { thing } from './zebra'\n"
        "export { widget } from './alpha'\n"
    )
    assert plain.read_text(encoding="utf-8") == (
        "export { a } from './zebra'\n"
        "export { b } from './alpha'\n"
    )
    # idempotent once sorted
    assert _reconcile_brand_relative_export_order(str(candidate)) == []


def test_ci_runner_budgets_normalize_free_runner_timeouts(tmp_path):
    candidate = tmp_path / "candidate"
    wf = candidate / ".github" / "workflows"
    wf.mkdir(parents=True)
    (wf / "tests-os.yml").write_text(
        "jobs:\n"
        "  os-tests:\n"
        "    steps:\n"
        "      - name: Run ${{ matrix.marker }} tests\n"
        "        env:\n"
        "          NASTECH_TEST_WORKERS: ${{ matrix.workers }}\n"
        "  os-tests-win-arm64:\n"
        "    steps:\n"
        "      - name: Run windows tests\n"
        "        env:\n"
        "          NASTECH_TEST_WORKERS: '16'\n",
        encoding="utf-8",
    )
    (wf / "windows-install-update-e2e.yml").write_text(
        "jobs:\n"
        "  install-update:\n"
        "    runs-on: windows-latest\n"
        "    timeout-minutes: 45\n"
        "    strategy:\n"
        "      matrix:\n"
        "        shard: ${{ fromJSON(needs.plan.outputs.shards) }}\n"
        "    steps:\n"
        "      - uses: x\n"
        "          NASTECH_TEST_FILE_TIMEOUT: '2400'\n",
        encoding="utf-8",
    )
    machine = candidate / "tests" / "e2e" / "core" / "windows_update" / "_machine.py"
    machine.parent.mkdir(parents=True)
    machine.write_text(
        'OPT_IN_ENV = "NASTECH_E2E_WINDOWS_INSTALL"\n'
        "INSTALL_TIMEOUT = 1500.0\n"
        "UPDATE_TIMEOUT = 1200.0\n"
        "CMD_TIMEOUT = 300.0\n",
        encoding="utf-8",
    )

    changed = _reconcile_ci_runner_budgets(str(candidate))
    assert set(changed) == {
        ".github/workflows/tests-os.yml",
        ".github/workflows/windows-install-update-e2e.yml",
        "tests/e2e/core/windows_update/_machine.py",
    }
    os_yml = (wf / "tests-os.yml").read_text(encoding="utf-8")
    # Both OS run steps gain the per-file cap; their workers lines stay put.
    assert os_yml.count("NASTECH_TEST_FILE_TIMEOUT: '900'") == 2
    assert "NASTECH_TEST_WORKERS: ${{ matrix.workers }}\n" in os_yml
    assert "NASTECH_TEST_WORKERS: '16'\n" in os_yml
    install = (wf / "windows-install-update-e2e.yml").read_text(encoding="utf-8")
    assert "    timeout-minutes: 90\n" in install
    assert "NASTECH_TEST_FILE_TIMEOUT: '3600'" in install
    # The injected fork-authored comments must not carry the upstream brand:
    # the hardened weekly gate (``audit_first_party_brand`` +
    # ``audit_branding_fixed_point``) rejects any leftover ``hermes``/``nous``
    # token, so the reconciler injects "Upstream ..." prose instead.
    lowered = install.lower()
    assert "hermes" not in install.lower()
    assert "nousresearch" not in lowered
    assert "Upstream measures the longest journey at ~18 min on 4 vCPU" in install
    assert "INSTALL_TIMEOUT = 3000.0\nUPDATE_TIMEOUT = 2400.0\n" in machine.read_text(
        encoding="utf-8"
    )
    # Every edit is a fixed point, and the rendered workflow is a canonical
    # brand fixed point (no residual upstream token the weekly gate would flag).
    rules = BrandingRules()
    assert rules.transform_text(install) == install
    assert _reconcile_ci_runner_budgets(str(candidate)) == []


def test_ci_runner_budgets_inserts_file_timeout_when_e2e_job_already_sets_it(tmp_path):
    """The os-tests Windows row must still receive NASTECH_TEST_FILE_TIMEOUT.

    Regression: the presence guard used to scan the WHOLE file.  Upstream's
    ``e2e-windows`` job already sets NASTECH_TEST_FILE_TIMEOUT, so the guard was
    always false and the ``os-tests`` env block kept the 300 s per-file default,
    which SIGKILLed the desktop-update hand-off test.  The check must be scoped
    to the ``os-tests`` step's env block.
    """
    candidate = tmp_path / "candidate"
    wf = candidate / ".github" / "workflows"
    wf.mkdir(parents=True)
    path = wf / "tests-os.yml"
    path.write_text(
        "jobs:\n"
        "  os-tests:\n"
        "    steps:\n"
        "      - name: Run ${{ matrix.marker }} tests\n"
        "        run: scripts/run_tests.sh\n"
        "        env:\n"
        "          NASTECH_TEST_WORKERS: ${{ matrix.workers }}\n"
        "  e2e-windows:\n"
        "    steps:\n"
        "      - name: Run Windows E2E suite\n"
        "        env:\n"
        "          NASTECH_TEST_FILE_TIMEOUT: '900'\n"
        "          NASTECH_TEST_FILE_RETRIES: '0'\n",
        encoding="utf-8",
    )

    changed = _reconcile_ci_runner_budgets(str(candidate))
    assert changed == [".github/workflows/tests-os.yml"]
    text = path.read_text(encoding="utf-8")
    # Both the os-tests insertion and the pre-existing e2e-windows value.
    assert text.count("NASTECH_TEST_FILE_TIMEOUT: '900'") == 2
    os_env = (
        "          NASTECH_TEST_WORKERS: ${{ matrix.workers }}\n"
        "          # Free 4-core runner: the desktop-update hand-off file needs\n"
        "          # the same 900 s per-file cap e2e-windows already uses.\n"
        "          NASTECH_TEST_FILE_TIMEOUT: '900'\n"
    )
    assert os_env in text
    # The e2e-windows block itself is untouched.
    assert (
        "        env:\n"
        "          NASTECH_TEST_FILE_TIMEOUT: '900'\n"
        "          NASTECH_TEST_FILE_RETRIES: '0'\n"
    ) in text
    # Fixed point, and brand-clean for the first-party audit.
    assert _reconcile_ci_runner_budgets(str(candidate)) == []
    assert BrandingRules().transform_text(text) == text


def _free_runner_workflow_tree(tmp_path, slices=3):
    candidate = tmp_path / "candidate"
    wf = candidate / ".github" / "workflows"
    wf.mkdir(parents=True)
    name, matrix, slice_env, workers = _upstream_python_shape(slices)
    (wf / "tests.yml").write_text(
        "jobs:\n"
        "  test:\n"
        + name
        + "    strategy:\n"
        "      matrix:\n"
        + matrix
        + "    steps:\n"
        "      - name: Run tests\n"
        "        env:\n"
        + slice_env
        + workers,
        encoding="utf-8",
    )
    (wf / "tests-os.yml").write_text(
        "jobs:\n"
        "  os-tests:\n"
        "    strategy:\n"
        "      matrix:\n"
        "        include:\n"
        "          - name: Windows-only tests\n"
        "            runner: windows-latest\n"
        "            marker: windows\n"
        "          - name: Windows-only tests (arm64, 1/2)\n"
        "            runner: windows-11-arm\n"
        "            marker: windows\n"
        "            timeout: 60\n"
        "            slice: 1/2\n"
        "          - name: Windows-only tests (arm64, 2/2)\n"
        "            runner: windows-11-arm\n"
        "            marker: windows\n"
        "            timeout: 60\n"
        "            slice: 2/2\n",
        encoding="utf-8",
    )
    return candidate, wf


def test_free_runner_parallelism_uses_one_worker_per_core(tmp_path):
    """Eight 4-core slices replace two oversubscribed 8-worker slices."""
    candidate, wf = _free_runner_workflow_tree(tmp_path)
    changed = _reconcile_free_runner_parallelism(str(candidate))
    assert set(changed) == {".github/workflows/tests.yml"}
    tests_yml = (wf / "tests.yml").read_text(encoding="utf-8")
    assert "    name: Run tests (${{ matrix.slice }}/8)\n" in tests_yml
    assert "        slice: [1, 2, 3, 4, 5, 6, 7, 8]\n" in tests_yml
    assert "          NASTECH_TEST_SLICE: ${{ matrix.slice }}/8\n" in tests_yml
    assert "          NASTECH_TEST_WORKERS: 4\n" in tests_yml
    os_yml = (wf / "tests-os.yml").read_text(encoding="utf-8")
    # The arm64 rows run on the native windows-11-arm image, so they are real
    # coverage and the rule must leave upstream's matrix alone.
    assert os_yml.count("runner: windows-11-arm") == 2
    assert "          - name: Windows-only tests\n" in os_yml
    assert _reconcile_free_runner_parallelism(str(candidate)) == []


@pytest.mark.parametrize("slices", [3, 6])
def test_free_runner_parallelism_rewrites_every_known_upstream_shape(
    tmp_path, slices
):
    """Upstream moved from three 32-core slices to six 16-core slices."""
    candidate, wf = _free_runner_workflow_tree(tmp_path, slices)
    path = wf / "tests.yml"

    changed = _reconcile_free_runner_parallelism(str(candidate))

    assert set(changed) == {".github/workflows/tests.yml"}
    text = path.read_text(encoding="utf-8")
    for marker in (
        "    name: Run tests (${{ matrix.slice }}/8)\n",
        "        slice: [1, 2, 3, 4, 5, 6, 7, 8]\n",
        "          NASTECH_TEST_SLICE: ${{ matrix.slice }}/8\n",
        "          NASTECH_TEST_WORKERS: 4\n",
    ):
        assert marker in text
    assert _reconcile_free_runner_parallelism(str(candidate)) == []


def test_free_runner_parallelism_stops_when_arm_rows_land_on_x64(tmp_path):
    """The label must not fall back to the x64 image.

    There it re-ran the plain row's tests, and the rule that used to delete the
    duplicate quietly dropped arm64 Windows coverage instead.
    """
    candidate, wf = _free_runner_workflow_tree(tmp_path)
    path = wf / "tests-os.yml"
    path.write_text(
        path.read_text(encoding="utf-8").replace(
            "runner: windows-11-arm", "runner: windows-latest"),
        encoding="utf-8",
    )
    with pytest.raises(FreeRunnerParallelismError, match="arm64"):
        _reconcile_free_runner_parallelism(str(candidate))


def test_free_runner_parallelism_stops_when_the_python_matrix_moves(tmp_path):
    candidate, wf = _free_runner_workflow_tree(tmp_path)
    path = wf / "tests.yml"
    path.write_text(
        path.read_text(encoding="utf-8").replace("slice: [1, 2, 3]", "slice: [1, 2, 3, 4]"),
        encoding="utf-8",
    )
    with pytest.raises(FreeRunnerParallelismError, match="neither"):
        _reconcile_free_runner_parallelism(str(candidate))

def test_free_runner_parallelism_rewrites_only_matching_python_slice_when_worker_anchor_is_duplicated(tmp_path):
    """Upstream quarantine step can carry the same capped worker count.

    After branding caps both upstream worker values to 8, the Python-slice
    worker anchor is no longer globally unique. The reconcile must rewrite only
    the worker line that belongs to the matched Python-slice block and leave the
    quarantined step worker setting untouched.
    """
    candidate, wf = _free_runner_workflow_tree(tmp_path, slices=6)
    path = wf / "tests.yml"
    text = path.read_text(encoding="utf-8")
    text = text.replace(
        "          NASTECH_TEST_WORKERS: 8\n",
        "          NASTECH_TEST_WORKERS: 8\n"
        "          NASTECH_TEST_FILE_TIMEOUT: 600\n"
        "\n"
        "      - name: Run quarantined Python tests (non-blocking)\n"
        "        env:\n"
        "          NASTECH_TEST_WORKERS: 8\n"
        "          NASTECH_TEST_FILE_TIMEOUT: 600\n",
        1,
    )
    path.write_text(text, encoding="utf-8")

    changed = _reconcile_free_runner_parallelism(str(candidate))
    assert changed == [".github/workflows/tests.yml"]
    updated = path.read_text(encoding="utf-8")
    assert "    name: Run tests (${{ matrix.slice }}/8)\n" in updated
    assert "        slice: [1, 2, 3, 4, 5, 6, 7, 8]\n" in updated
    assert "          NASTECH_TEST_SLICE: ${{ matrix.slice }}/8\n" in updated
    assert "          NASTECH_TEST_WORKERS: 4\n" in updated
    assert "      - name: Run quarantined Python tests (non-blocking)\n        env:\n          NASTECH_TEST_WORKERS: 8\n" in updated
    assert _reconcile_free_runner_parallelism(str(candidate)) == []



def test_free_runner_parallelism_accepts_the_merged_arm64_row(tmp_path):
    """Upstream merged the two arm64 slices into one unsliced native row."""
    candidate, wf = _free_runner_workflow_tree(tmp_path, slices=6)
    path = wf / "tests-os.yml"
    text = path.read_text(encoding="utf-8")
    start = text.index("          - name: Windows-only tests (arm64, 1/2)\n")
    end = len(text)
    path.write_text(
        text[:start]
        + "          - name: Windows-only tests (arm64)\n"
        "            runner: windows-11-arm\n"
        "            marker: windows\n"
        "            timeout: 60\n"
        + text[end:],
        encoding="utf-8",
    )

    assert ".github/workflows/tests.yml" in _reconcile_free_runner_parallelism(
        str(candidate))


def test_free_runner_parallelism_accepts_the_standalone_arm64_job(tmp_path):
    """Upstream then moved arm64 out of the matrix into its own gated job."""
    candidate, wf = _free_runner_workflow_tree(tmp_path, slices=6)
    path = wf / "tests-os.yml"
    text = path.read_text(encoding="utf-8")
    start = text.index("          - name: Windows-only tests (arm64, 1/2)\n")
    path.write_text(
        text[:start]
        + "  os-tests-win-arm64:\n"
        "    name: Windows-only tests (arm64)\n"
        "    if: inputs.windows_arm64\n"
        "    runs-on: windows-11-arm\n"
        "    timeout-minutes: 60\n",
        encoding="utf-8",
    )

    assert ".github/workflows/tests.yml" in _reconcile_free_runner_parallelism(
        str(candidate))
    assert _reconcile_free_runner_parallelism(str(candidate)) == []


def test_free_runner_parallelism_stops_when_the_windows_rows_move(tmp_path):
    candidate, wf = _free_runner_workflow_tree(tmp_path)
    path = wf / "tests-os.yml"
    path.write_text(
        path.read_text(encoding="utf-8").replace("(arm64, 1/2)", "(arm64, 1/3)"),
        encoding="utf-8",
    )
    with pytest.raises(FreeRunnerParallelismError, match="arm64"):
        _reconcile_free_runner_parallelism(str(candidate))


# The rationale sits above the fetch it explains and the filter is the key the rule
# adds, so upstream's own ``fetch-depth`` line and its trailing comment stay untouched.
_CHECKOUT_V7 = "      - uses: actions/checkout@f548e57e544e1ff5a4c46bf1e1b8685f8e4a348a # v7.0.1\n"


def _blobless_checkout_tree(tmp_path):
    """A branded candidate tree carrying upstream's merge-base checkouts, blobs and all."""
    candidate = tmp_path / "candidate"
    wf = candidate / ".github" / "workflows"
    wf.mkdir(parents=True)
    (wf / "contributor-check.yml").write_text(
        "jobs:\n"
        "  contributor-check:\n"
        "    timeout-minutes: 10\n"
        "    steps:\n"
        + _CHECKOUT_V7
        + "        with:\n"
        "          ref: ${{ inputs.commit }}\n"
        "          fetch-depth: 0  # Full history needed for git log\n"
        "\n"
        "      - name: Check for unmapped contributor emails\n"
        "        run: git log --format='%ae' $(git merge-base HEAD origin/main)..HEAD\n",
        encoding="utf-8",
    )
    (wf / "lint.yml").write_text(
        "jobs:\n"
        "  ruff-ty-diff:\n"
        "    timeout-minutes: 10\n"
        "    steps:\n"
        + _CHECKOUT_V7
        + "        with:\n"
        "          ref: ${{ inputs.commit }}\n"
        "          fetch-depth: 0 # need full history for merge-base + worktree\n"
        "      - uses: ./.github/actions/setup-pm\n"
        "  pr-download-annotation:\n"
        "    steps:\n"
        + _CHECKOUT_V7
        + "        with:\n"
        "          ref: ${{ inputs.commit }}\n"
        "          fetch-depth: 2 # the merge commit and its first parent\n"
        "          persist-credentials: false\n",
        encoding="utf-8",
    )
    (wf / "lockfile-diff.yml").write_text(
        "jobs:\n"
        "  lockfile-diff:\n"
        "    timeout-minutes: 5\n"
        "    steps:\n"
        + _CHECKOUT_V7
        + "        with:\n"
        "          ref: ${{ inputs.commit }}\n"
        "          # Blobless: the job reads the lockfile at two refs, never every blob in\n"
        "          # the history. That blob fetch is what overran this job's budget.\n"
        "          fetch-depth: 0 # need history for the merge base\n"
        "          filter: blob:none\n",
        encoding="utf-8",
    )
    (wf / "prompt-surface-diff.yml").write_text(
        "jobs:\n"
        "  prompt-surface-diff:\n"
        "    timeout-minutes: 5\n"
        "    steps:\n"
        + _CHECKOUT_V7
        + "        with:\n"
        "          ref: ${{ inputs.commit }}\n"
        "          fetch-depth: 0 # need history for the merge base\n"
        "          filter: blob:none\n"
        "          persist-credentials: false\n"
        "  prompt-surface-restore:\n"
        "    steps:\n"
        + _CHECKOUT_V7
        + "        with:\n"
        "          ref: ${{ inputs.commit }}\n"
        "          fetch-depth: 0 # the snapshots at both ends of the range\n",
        encoding="utf-8",
    )
    return candidate, wf


def test_blobless_merge_base_jobs_fetch_the_graph_not_the_blobs(tmp_path):
    """A merge-base job needs the commit graph, so its blobs are pure overrun."""
    candidate, wf = _blobless_checkout_tree(tmp_path)
    lockfile_before = (wf / "lockfile-diff.yml").read_text(encoding="utf-8")

    changed = _reconcile_blobless_merge_base_jobs(str(candidate))
    assert changed == [
        ".github/workflows/contributor-check.yml",
        ".github/workflows/lint.yml",
        ".github/workflows/prompt-surface-diff.yml",
    ]
    contributor = (wf / "contributor-check.yml").read_text(encoding="utf-8")
    contributor_lines = contributor.splitlines()
    at = contributor_lines.index("          fetch-depth: 0  # Full history needed for git log")
    assert contributor_lines[at - 3].startswith("          # The commit graph, not the blobs:")
    assert contributor_lines[at + 1] == "          filter: blob:none"
    lint = (wf / "lint.yml").read_text(encoding="utf-8")
    assert lint.count("filter: blob:none") == 1
    # The merge-commit job asks for two commits, so there is no blob storm to stop.
    assert (
        "          fetch-depth: 2 # the merge commit and its first parent\n"
        "          persist-credentials: false\n"
    ) in lint
    surface = (wf / "prompt-surface-diff.yml").read_text(encoding="utf-8")
    # Per checkout site, not per file: the first job already carries the fork's own
    # filter, and the second one must still get it.
    assert surface.count("filter: blob:none") == 2
    assert (
        "          fetch-depth: 0 # need history for the merge base\n"
        "          filter: blob:none\n"
        "          persist-credentials: false\n"
    ) in surface
    # Fork PR #198's own shape (its comment above the fetch, filter right after) is
    # already blobless and must survive byte-for-byte.
    assert (wf / "lockfile-diff.yml").read_text(encoding="utf-8") == lockfile_before
    for rel in changed:
        text = (candidate / rel).read_text(encoding="utf-8")
        assert "hermes" not in text.lower() and "nous" not in text.lower()
        assert BrandingRules().transform_text(text) == text
    assert _reconcile_blobless_merge_base_jobs(str(candidate)) == []


def test_blobless_merge_base_jobs_explain_the_job_not_the_rule(tmp_path):
    """Four jobs read four different pieces of the graph, so they get four rationales.

    One shared sentence would overwrite the wording the fork wrote per job, and a
    reader cannot tell from it why *this* job's blobs are safe to drop.
    """
    candidate, wf = _blobless_checkout_tree(tmp_path)
    _reconcile_blobless_merge_base_jobs(str(candidate))
    contributor = (wf / "contributor-check.yml").read_text(encoding="utf-8")
    lint = (wf / "lint.yml").read_text(encoding="utf-8")
    surface = (wf / "prompt-surface-diff.yml").read_text(encoding="utf-8")
    assert "author emails out of git log" in contributor
    assert "HEAD and the base" in lint
    assert "the surface snapshots" in surface
    for text in (lint, surface):
        assert "author emails" not in text
    assert "surface snapshots" not in contributor


def test_blobless_merge_base_jobs_stop_when_the_checkout_moves(tmp_path):
    """A full-history fetch that vanished is a moved anchor, not a fixed job.

    Without the filter the four lanes are cancelled at their budgets with no
    failing step, so the sync has to stop rather than re-brick them.
    """
    candidate, wf = _blobless_checkout_tree(tmp_path)
    path = wf / "contributor-check.yml"
    path.write_text(
        path.read_text(encoding="utf-8").replace("fetch-depth: 0", "fetch-depth: 1"),
        encoding="utf-8",
    )
    with pytest.raises(BloblessCheckoutAnchorError, match="no anchor"):
        _reconcile_blobless_merge_base_jobs(str(candidate))
    assert "filter: blob:none" not in (wf / "lint.yml").read_text(encoding="utf-8")


def _live_holder_text(pairs_index: int) -> str:
    """One of the two live-holder files, span for span, from the rule's own anchors.

    The fixture is upstream's spans in the order the rule reads them and the
    expectation is the same spans after the fork's edit, so the test compares real
    bytes instead of paraphrasing either side.
    """
    return "import psutil\n\n" + "\n# ---- anchor ----\n".join(
        edit[pairs_index] for edit in _LIVE_HOLDER_EDITS
    )


def _windows_holder_clock_tree(tmp_path):
    """A branded candidate tree carrying upstream's two clock-timed Windows holder fixtures."""
    candidate = tmp_path / "candidate"
    r6 = candidate.joinpath(*_R6_CHECKOUT_HOLDER_REL.split("/"))
    live = candidate.joinpath(*_LIVE_HOLDER_JOIN_REL.split("/"))
    r6.parent.mkdir(parents=True, exist_ok=True)
    live.parent.mkdir(parents=True, exist_ok=True)
    r6.write_text(_R6_CHECKOUT_HOLDER_CLOCK, encoding="utf-8")
    live.write_text(_live_holder_text(0), encoding="utf-8")
    return candidate, r6, live


def test_windows_holder_clock_waits_become_event_based(tmp_path):
    """A holder that only sleeps cannot prove the wait it claims to cover ran."""
    candidate, r6, live = _windows_holder_clock_tree(tmp_path)

    changed = _reconcile_windows_holder_clock_waits(str(candidate))
    assert set(changed) == {_R6_CHECKOUT_HOLDER_REL, _LIVE_HOLDER_JOIN_REL}
    holder = r6.read_text(encoding="utf-8")
    assert holder == _R6_CHECKOUT_HOLDER_EVENT
    assert "time.sleep(float(sys.argv[2]))" not in holder
    assert "'still holds the checkout' in handle.read()" in holder
    assert "time.time() + 25" not in holder
    joined = live.read_text(encoding="utf-8")
    assert joined == _live_holder_text(1)
    assert "if p.is_running()" not in joined, "a tree walk answers for a stranger after pid reuse"
    assert joined.count("_assert_nothing_holds(live_root)") == 2, joined
    assert joined.count(
        "wait_until(lambda: not desktop_release_holders.find_release_cwd_holders(live_root)") == 1, joined
    assert "children(recursive=True)]" in joined, "the fixture leaks the shim's interpreter"
    for text in (holder, joined):
        assert "hermes" not in text.lower() and "nous" not in text.lower()
        assert BrandingRules().transform_text(text) == text
    assert _reconcile_windows_holder_clock_waits(str(candidate)) == []


def _upstream_live_holder_text() -> str:
    """Upstream's replacement fixture, reduced to the markers the rule recognizes."""
    return (
        "import psutil\n\n"
        + "\n".join(_UPSTREAM_LIVE_HOLDER_FIX_MARKERS)
        + "\n\n_assert_closed_tree_exits(tree, holders)\n"
        + "_assert_closed_tree_exits(tree, holders)\n"
    )


def test_windows_holder_clock_waits_accept_upstream_live_holder_fix(tmp_path):
    """Upstream's own cwd-scoped, event-waited fix must not be overwritten by the fork's."""
    candidate, r6, live = _windows_holder_clock_tree(tmp_path)
    upstream_live = _upstream_live_holder_text()
    live.write_text(upstream_live, encoding="utf-8")

    assert _upstream_live_holder_fix_supersedes(upstream_live)
    assert _reconcile_windows_holder_clock_waits(str(candidate)) == [_R6_CHECKOUT_HOLDER_REL]
    assert live.read_text(encoding="utf-8") == upstream_live


def _upstream_r6_holder_text() -> str:
    """Upstream's replacement checkout holder, reduced to the markers the rule checks."""
    return (
        "import json, subprocess, time\n"
        "from contextlib import ExitStack\n"
        "from tests.waiting import wait_until\n\n"
        + "\n".join(_UPSTREAM_R6_HOLDER_FIX_MARKERS)
        + "\n"
    )


def test_windows_holder_clock_waits_accept_upstream_r6_holder_fix(tmp_path):
    """Upstream's event-waited checkout holder must not be replaced by the older fork edit.

    100Ways PR #231 pipeline run 49222391973 (job 151429177864) failed closed
    because upstream rewrote this fixture.  The new shape is strictly stronger
    than the fork's: it takes the real lock, waits on the hand-off's own line and
    a distinct second, and records the release time from the same fixture.  RED
    before the supersedes detector, GREEN after; the rule remains in force for
    the clock-shaped fixture.
    """
    candidate, r6, live = _windows_holder_clock_tree(tmp_path)
    upstream_r6 = _upstream_r6_holder_text()
    r6.write_text(upstream_r6, encoding="utf-8")

    assert _upstream_r6_holder_fix_supersedes(upstream_r6)
    assert _reconcile_windows_holder_clock_waits(str(candidate)) == [_LIVE_HOLDER_JOIN_REL]
    assert r6.read_text(encoding="utf-8") == upstream_r6


def test_windows_holder_clock_waits_stop_when_the_fixture_moves(tmp_path):
    candidate, r6, live = _windows_holder_clock_tree(tmp_path)
    r6.write_text(
        _R6_CHECKOUT_HOLDER_EVENT.replace("print('locked', flush=True)\n", ""),
        encoding="utf-8",
    )
    with pytest.raises(WindowsHolderClockWaitError, match="exactly one copy"):
        _reconcile_windows_holder_clock_waits(str(candidate))
    assert _live_holder_text(0) in live.read_text(encoding="utf-8")


def test_windows_holder_clock_waits_stop_when_the_consent_scoped_fixture_moves(tmp_path):
    """Upstream renaming the helper's anchor must stop the sync, not lose the close check."""
    candidate, _r6, live = _windows_holder_clock_tree(tmp_path)
    live.write_text(
        _live_holder_text(0).replace("    return consent, tree\n", "    return consent\n", 1),
        encoding="utf-8",
    )
    with pytest.raises(WindowsHolderClockWaitError, match=_LIVE_HOLDER_JOIN_REL.replace(".", r"\.")):
        _reconcile_windows_holder_clock_waits(str(candidate))
    assert "_assert_nothing_holds" not in live.read_text(encoding="utf-8")


def _pages_release_plane_tree(tmp_path, duplicate_permission=False):
    """A branded candidate whose release-plane files still name the retired worker.

    Each of the nine upstream-owned files is written from the exact spans the rule
    reads, so the fixture is the pre-hand-off text and the expectation is the
    post-hand-off text -- no paraphrase of either.
    """
    candidate = tmp_path / "candidate"
    paths = {}
    for rel, edits in _PAGES_RELEASE_EDITS:
        path = candidate.joinpath(*rel.split("/"))
        path.parent.mkdir(parents=True, exist_ok=True)
        body = "\n".join(old for old, _ in edits)
        if duplicate_permission and rel == _PAGES_BUNDLE_SMOKE_REL:
            body = edits[0][0] + body
        path.write_text(body, encoding="utf-8")
        paths[rel] = path
    return candidate, paths


def test_github_pages_release_plane_serves_the_control_plane_from_pages(tmp_path):
    """One origin, derived: the host, the site prefix and the sandbox allowlist agree.

    nastech-agent#194 moves the control plane to the Pages project site, which
    carries the repository in its path -- so a pointer path that omits it 404s, and
    the retired worker origin must not survive a sync anywhere in these files.
    """
    candidate, paths = _pages_release_plane_tree(tmp_path)

    changed = _reconcile_github_pages_release_plane(str(candidate))
    assert changed == [rel for rel, _ in _PAGES_RELEASE_EDITS]

    origin = "https://nastechresearch.github.io/nastech-agent"
    for rel, edits in _PAGES_RELEASE_EDITS:
        text = paths[rel].read_text(encoding="utf-8")
        assert text == "\n".join(new for _, new in edits)
        assert "workers.dev" not in text
        assert "hermes" not in text.lower() and "nous" not in text.lower()
        assert BrandingRules().transform_text(text) == text
    assert f'_PUBLIC_BASE = "{origin}"' in paths[_PAGES_SOURCE_RELEASES_REL].read_text("utf-8")
    typescript = paths[_PAGES_TS_CHECKOUT_SOURCE_REL].read_text("utf-8")
    assert f"const pagesBase: string = '{origin}'" in typescript
    assert "const pagesPrefix: string = pagesOrigin.pathname" in typescript
    assert "'api.github.com'" in typescript
    channel_tests = paths[_PAGES_CHANNEL_TESTS_REL].read_text("utf-8")
    assert '"/releases/' not in channel_tests
    assert 'os.environ.get("RELEASE_CHANNEL_STORE", "r2")' in paths[_PAGES_R2_HOST_REL].read_text("utf-8")
    assert 'os.environ.get("RELEASE_CHANNEL_STORE", "r2")' in paths[_PAGES_R2_SCOPE_REL].read_text("utf-8")
    assert 'os.environ.get("RELEASE_CHANNEL_STORE", "r2")' in paths[_PAGES_CHANNEL_BUILD_REL].read_text("utf-8")
    assert "RELEASE_CHANNEL_STORE: github" in paths[_PAGES_BUNDLE_SMOKE_REL].read_text("utf-8")
    assert "cp -r releases _site/releases" in paths[_PAGES_DEPLOY_SITE_REL].read_text("utf-8")

    assert _reconcile_github_pages_release_plane(str(candidate)) == []


def test_github_pages_release_plane_stops_when_an_anchor_is_ambiguous(tmp_path):
    """Two copies of one anchor is a moved plane, not a licence to guess which to rewrite."""
    candidate, paths = _pages_release_plane_tree(tmp_path, duplicate_permission=True)

    with pytest.raises(PagesReleasePlaneAnchorError, match="not all"):
        _reconcile_github_pages_release_plane(str(candidate))

    smoke = paths[_PAGES_BUNDLE_SMOKE_REL].read_text("utf-8")
    assert "RELEASE_CHANNEL_STORE" not in smoke
    assert "workers.dev" in paths[_PAGES_SOURCE_RELEASES_REL].read_text("utf-8")


def test_github_pages_release_plane_leaves_a_tree_without_the_plane_alone(tmp_path):
    """A candidate whose Deploy Site job is not the Pages build is not this rule's business."""
    stub = tmp_path / "candidate" / ".github" / "workflows" / "deploy-site.yml"
    stub.parent.mkdir(parents=True)
    stub.write_text(
        "      - name: Stage deployment\n        run: |\n"
        "          mkdir -p _site/docs\n          cp -r website/build/* _site/docs/\n",
        encoding="utf-8",
    )

    assert _reconcile_github_pages_release_plane(str(tmp_path / "candidate")) == []


def test_github_pages_release_plane_stops_when_the_reader_origin_does_not_move(tmp_path):
    """Every other file derives from ``_PUBLIC_BASE``, so it cannot be left on the worker."""
    candidate, paths = _pages_release_plane_tree(tmp_path)
    origin = paths[_PAGES_SOURCE_RELEASES_REL]
    origin.write_text(
        '_PUBLIC_BASE = "https://downloads.example.test/source"\n', encoding="utf-8"
    )

    with pytest.raises(PagesReleasePlaneAnchorError, match="no such origin"):
        _reconcile_github_pages_release_plane(str(candidate))


def _termux_apt_flat_feed_tree(tmp_path):
    """A branded candidate whose checker and install pages still describe the R2-prefix feed."""
    candidate = tmp_path / "candidate"
    paths = {}
    for rel, edits in _APT_FEED_EDITS:
        path = candidate.joinpath(*rel.split("/"))
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("\n".join(old for old, _ in edits), encoding="utf-8")
        paths[rel] = path
    return candidate, paths


def test_termux_apt_flat_feed_checks_and_documents_the_flat_repository(tmp_path):
    """A feed published as release assets is flat, so the checker says ``./`` and names the suite.

    nastech-agent#195 moves the Termux APT index out of the retired worker prefix;
    a release asset name cannot hold ``/``, so nothing here may keep describing a
    suite/component layout.
    """
    candidate, paths = _termux_apt_flat_feed_tree(tmp_path)

    changed = _reconcile_termux_apt_flat_feed(str(candidate))
    assert changed == [rel for rel, _ in _APT_FEED_EDITS]
    for rel, edits in _APT_FEED_EDITS:
        text = paths[rel].read_text(encoding="utf-8")
        assert text == "\n".join(new for _, new in edits)
        assert "workers.dev" not in text
        assert "releases/termux/" not in text
        assert BrandingRules().transform_text(text) == text
    checker = paths[_APT_CHECK_APT_REL].read_text("utf-8")
    assert "by-hash=force]" not in checker
    assert 'printf \'deb [signed-by=/apt/key.asc] %s ./\\n\'' in checker
    assert 'grep -qx "Suite: $suite" /apt/Release' in checker
    assert "deb [signed-by=$PREFIX/etc/apt/keyrings/nastech-agent.asc] https://github.com/nastechresearch/nastech-agent/releases/download/termux-repo ./" in paths[
        _APT_TERMUX_DOC_REL
    ].read_text("utf-8")
    assert "termux-repo-canary ./" in paths[_APT_TERMUX_DOC_ZH_REL].read_text("utf-8")

    assert _reconcile_termux_apt_flat_feed(str(candidate)) == []


def test_termux_apt_flat_feed_stops_when_the_checker_moves(tmp_path):
    """A checker matching neither layout would grade a feed no device installs from."""
    candidate, paths = _termux_apt_flat_feed_tree(tmp_path)
    paths[_APT_CHECK_APT_REL].write_text("# upstream rewrote the whole checker\n", encoding="utf-8")

    with pytest.raises(TermuxAptFeedAnchorError, match="checker moved"):
        _reconcile_termux_apt_flat_feed(str(candidate))


def test_termux_apt_flat_feed_stops_when_a_shape_is_partial(tmp_path):
    candidate, paths = _termux_apt_flat_feed_tree(tmp_path)
    doc = paths[_APT_TERMUX_DOC_REL]
    first_old = _APT_FEED_EDITS[2][1][0][0]
    doc.write_text(doc.read_text("utf-8").replace(first_old, "", 1), encoding="utf-8")

    with pytest.raises(TermuxAptFeedAnchorError, match="not all"):
        _reconcile_termux_apt_flat_feed(str(candidate))


def _desktop_release_legs_tree(tmp_path):
    """A branded candidate whose release workflow is upstream's, pre-fork-layers."""
    candidate = tmp_path / "candidate"
    path = candidate.joinpath(*_BUNDLED_WORKFLOW_REL.split("/"))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(old for old, _ in _BUNDLED_WORKFLOW_EDITS), encoding="utf-8")
    return candidate, path


def test_desktop_release_leg_guards_write_the_merged_workflow(tmp_path):
    """Three fork PRs edit one upstream-owned workflow, so the rule has to be their union.

    nastech-agent#194 hands the control plane to GitHub Pages, #192 stops an unsigned
    channel leg recording and receipting bytes it never signed, and #195 publishes the
    Termux feed as one flat release.  Their hunks do not overlap, so a sequential pass
    over these anchors is exactly the merged workflow -- and a half-applied table would
    stage bytes no receipt describes.
    """
    candidate, path = _desktop_release_legs_tree(tmp_path)

    changed = _reconcile_desktop_release_leg_guards(str(candidate))

    assert changed == [_BUNDLED_WORKFLOW_REL]
    text = path.read_text(encoding="utf-8")
    assert text == "\n".join(new for _, new in _BUNDLED_WORKFLOW_EDITS)
    assert BrandingRules().transform_text(text) == text
    for _label, marker in _BUNDLED_LEG_MARKERS:
        assert marker in text
    assert text.count('if [ "$SKIP_SIGNED" != true ]; then') == 2
    assert text.count("&& inputs.skip-signed != true") == 1
    assert "timeout-minutes: 25" in text
    # skip-signed decides publication, never production: nothing may keep the bundled
    # package (or its scan) behind a signing precondition.
    assert "if ($env:SKIP_SIGNED -ne 'true') {" not in text
    assert 'node scripts/stage-msixbundle.mjs --tag "$NASTECH_PAYLOAD_TAG" --variant bundled' in text
    assert "!contains(env.NASTECH_PAYLOAD_TAG, '+canary.')" not in text
    assert "RELEASE_CHANNEL_STORE: github" in text
    assert text.count('"$PWD/termux-build/apt-flat:/apt:ro"') == 3
    assert "termux-build/apt:/apt:ro" not in text
    assert "--key-is-full" not in text
    assert "shopt -s globstar nullglob" not in text
    assert "public_repo" not in text

    assert _reconcile_desktop_release_leg_guards(str(candidate)) == []


def test_desktop_release_leg_guards_stops_when_a_leg_moved(tmp_path):
    candidate, path = _desktop_release_legs_tree(tmp_path)
    path.write_text(
        path.read_text(encoding="utf-8").replace(_BUNDLED_WORKFLOW_EDITS[0][0], "", 1),
        encoding="utf-8",
    )

    with pytest.raises(DesktopReleaseLegAnchorError, match="not all"):
        _reconcile_desktop_release_leg_guards(str(candidate))


def test_desktop_release_leg_guards_apply_the_ruamel_wrapped_macos_recorder(tmp_path):
    """Upstream wrapped the macOS recorder in the pinned ruamel interpreter.

    The guard must carry the unsigned-leg policy onto that new shape, not fail
    half-applied because one of its anchors went stale.
    """
    candidate = tmp_path / "candidate"
    path = candidate.joinpath(*_BUNDLED_WORKFLOW_REL.split("/"))
    path.parent.mkdir(parents=True, exist_ok=True)
    text = BUNDLED_TIP_WORKFLOW.read_text(encoding="utf-8")
    # Upstream's current tip already ships the ruamel-wrapped recorder shape.
    assert text.count(_BUNDLED_UNSIGNED_LEGS_OLD_3_MOVED) == 1
    path.write_text(text, encoding="utf-8")

    assert _reconcile_desktop_release_leg_guards(str(candidate)) == [_BUNDLED_WORKFLOW_REL]
    updated = path.read_text(encoding="utf-8")
    assert _BUNDLED_UNSIGNED_LEGS_NEW_3_MOVED in updated
    for _label, marker in _BUNDLED_LEG_MARKERS:
        assert marker in updated
    assert _reconcile_desktop_release_leg_guards(str(candidate)) == []


def test_desktop_release_leg_guards_apply_the_commit_only_stage_shape(tmp_path):
    """Upstream moved the tag-mode macOS stage to a commit-only / always-stage shape.

    100Ways PR #231 pipeline run 50325996633 (job 155245390561) failed closed
    because the recorder guard's anchor had moved.  The fork's contract --
    every leg describes the bytes it actually built, signed or not -- is kept
    by restoring the ``--unsigned``-aware recorder ahead of the commit arm.  RED
    with the new variant disabled (exact CI error), GREEN with it present.
    """
    candidate = tmp_path / "candidate"
    path = candidate.joinpath(*_BUNDLED_WORKFLOW_REL.split("/"))
    path.parent.mkdir(parents=True, exist_ok=True)
    text = "\n".join(old for old, _ in _BUNDLED_WORKFLOW_EDITS)
    text = text.replace(_BUNDLED_UNSIGNED_LEGS_OLD_4,
                        _BUNDLED_UNSIGNED_LEGS_OLD_4_MOVED_2, 1)
    path.write_text(text, encoding="utf-8")

    # RED: without the newly derived variant the rule sees only retired anchors.
    saved = _BUNDLED_MOVED_LEG_EDITS[_BUNDLED_UNSIGNED_LEGS_OLD_4]
    try:
        _BUNDLED_MOVED_LEG_EDITS[_BUNDLED_UNSIGNED_LEGS_OLD_4] = tuple(
            pair for pair in saved if pair[0] != _BUNDLED_UNSIGNED_LEGS_OLD_4_MOVED_2
        )
        with pytest.raises(DesktopReleaseLegAnchorError, match="not all"):
            _reconcile_desktop_release_leg_guards(str(candidate))
    finally:
        _BUNDLED_MOVED_LEG_EDITS[_BUNDLED_UNSIGNED_LEGS_OLD_4] = saved

    assert _reconcile_desktop_release_leg_guards(str(candidate)) == [_BUNDLED_WORKFLOW_REL]
    updated = path.read_text(encoding="utf-8")
    assert _BUNDLED_UNSIGNED_LEGS_NEW_4_MOVED_2 in updated
    for _label, marker in _BUNDLED_LEG_MARKERS:
        assert marker in updated
    # The fork's replacement is inserted, not substituted: every upstream line,
    # including the metadata include and the commit-only arm, stays intact.
    def stage_block(source):
        start = source.index("        # The feed input stays in the tag archive")
        end = source.index('          if [ -n "$NASTECH_BUILD_COMMIT" ]', start)
        return source[start:end]

    expected = stage_block(text.replace(_BUNDLED_UNSIGNED_LEGS_OLD_4_MOVED_2,
                                        _BUNDLED_UNSIGNED_LEGS_NEW_4_MOVED_2, 1))
    assert stage_block(updated) == expected
    assert '"${signing_args[@]}"' in stage_block(updated)
    assert _reconcile_desktop_release_leg_guards(str(candidate)) == []


def test_desktop_release_leg_guards_apply_the_builtshared_bundled_build(tmp_path):
    """Upstream's bundled build sets ``$builtShared`` inside the signing guard.

    Pipeline run 48576444036 failed closed: neither the original nor the
    preamble moved-leg anchor matched, because the leg gained the
    ``$builtShared`` flag (and its ``= $false`` seed) around the same build.
    The guard must lift the precondition on that shape too, keeping the flag.
    """
    candidate, path = _desktop_release_legs_tree(tmp_path)
    text = path.read_text(encoding="utf-8")
    old3 = _BUNDLED_WORKFLOW_EDITS[2][0]
    moved_old = (
        "        run: |\n"
        "          if ($env:LEGACY_COMMIT_BUILD -eq 'true') {\n"
        "              Remove-Item Env:NASTECH_PAYLOAD_TAG -ErrorAction SilentlyContinue\n"
        "              $env:NASTECH_PAYLOAD_VERSION = $env:NASTECH_CORE_VERSION\n"
        "          }\n"
        "          $builtShared = $false\n"
        "          if ($env:SKIP_SIGNED -ne 'true') {\n"
        '              python scripts/bundles/desktop.py --prepared "$env:RUNNER_TEMP/desktop-job/prepared.json" --variant bundled\n'
        "              if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }\n"
        "              $builtShared = $true\n"
        "          }\n"
    )
    assert text.count(old3) == 1
    path.write_text(text.replace(old3, moved_old, 1), encoding="utf-8")

    assert _reconcile_desktop_release_leg_guards(str(candidate)) == [_BUNDLED_WORKFLOW_REL]
    updated = path.read_text(encoding="utf-8")
    assert "if ($env:SKIP_SIGNED -ne 'true') {" not in updated
    assert "          $builtShared = $false\n" in updated
    assert "          $builtShared = $true\n" in updated
    for _label, marker in _BUNDLED_LEG_MARKERS:
        assert marker in updated
    assert _reconcile_desktop_release_leg_guards(str(candidate)) == []


def test_desktop_release_leg_guards_stops_when_the_workflow_moves(tmp_path):
    """A workflow matching neither layout would ship the fork's guards as absent."""
    candidate, path = _desktop_release_legs_tree(tmp_path)
    path.write_text("name: Desktop bundled release\njobs:\n  validate:\n    runs-on: ubuntu-latest\n",
                    encoding="utf-8")

    with pytest.raises(DesktopReleaseLegAnchorError, match="nor "):
        _reconcile_desktop_release_leg_guards(str(candidate))


def test_desktop_release_leg_guards_ignore_a_tree_without_the_workflow(tmp_path):
    assert _reconcile_desktop_release_leg_guards(str(tmp_path / "absent")) == []


# Upstream's release workflow as the sync actually sees it -- the branded bytes at
# fd383f049397, upstream's tip when the handoff table was last re-derived.  The tree the tests above build from
# ``_BUNDLED_WORKFLOW_EDITS`` is self-consistent by construction: it proves the table applies,
# never that the table names bytes upstream still ships, which is how a retired leg could sit
# in it unnoticed.  These two read the real file.
BUNDLED_TIP_WORKFLOW = (
    Path(__file__).parent / "fixtures" / "desktop_bundled" / "desktop-bundled-release.yml"
)


def test_every_release_leg_anchor_names_bytes_upstream_still_ships():
    text = BUNDLED_TIP_WORKFLOW.read_text(encoding="utf-8")

    for old, new in _BUNDLED_WORKFLOW_EDITS:
        # A moved layout stands in for its primary anchor: exactly one variant
        # of the pair ships in upstream's current file.
        variants = ((old, new),) + _BUNDLED_MOVED_LEG_EDITS.get(old, ())
        hits = [(before, after) for before, after in variants if text.count(before) == 1]
        head = old.strip().splitlines()[0][:60]
        assert len(hits) == 1, f"anchor is absent or ambiguous in upstream's file: {head}"
        assert hits[0][1] not in text, f"the fork's replacement is already upstream's text: {head}"


def test_the_release_leg_guards_land_on_upstreams_real_workflow(tmp_path):
    candidate = tmp_path / "candidate"
    path = candidate.joinpath(*_BUNDLED_WORKFLOW_REL.split("/"))
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(BUNDLED_TIP_WORKFLOW.read_text(encoding="utf-8"), encoding="utf-8")

    assert _reconcile_desktop_release_leg_guards(str(candidate)) == [_BUNDLED_WORKFLOW_REL]

    text = path.read_text(encoding="utf-8")
    for _label, marker in _BUNDLED_LEG_MARKERS:
        assert marker in text
    # Nothing this rule writes may re-name a leg upstream retired: the guard would then sit
    # on a job that does not exist, and the sync would read its silence as a clean apply.
    assert "darwin-x64" not in text
    # The table applying is not the same as the guard being gone: upstream puts the signing
    # precondition on the build itself, and only this rule's replacement lifts it.
    assert "if ($env:SKIP_SIGNED -ne 'true') {" not in text
    assert "if [ \"$SKIP_SIGNED\" != true ]; then\n            node scripts/stage-msixbundle.mjs" not in text
    assert BrandingRules().transform_text(text) == text
    assert _reconcile_desktop_release_leg_guards(str(candidate)) == []


# Upstream's handoff-plane files as the sync actually sees them -- the branded bytes at
# 71736c9f32 (the smoke workflow at 61f4f151e1, after upstream collapsed it to one job).
# The union tree built from ``_HANDOFF_SURFACES`` proves the table applies to
# itself; these fixtures prove it still names bytes upstream ships, which is the only way a
# retired shape gets caught before it silently reverts a fork PR.
HANDOFF_FIXTURES = Path(__file__).parent / "fixtures" / "desktop_handoff"
_HANDOFF_SURFACE_RELS = [rel for rel, _, _, _ in _HANDOFF_SURFACES]
_HANDOFF_FIXTURE_PATHS = {
    _HANDOFF_MODULE_REL: HANDOFF_FIXTURES / "handoff.py",
    _HANDOFF_R2_REL: HANDOFF_FIXTURES / "r2.py",
    _HANDOFF_ADMISSION_TEST_REL: HANDOFF_FIXTURES / "desktop_release_commit_admission.sample.py",
    _HANDOFF_SMOKE_WORKFLOW_REL: HANDOFF_FIXTURES / "desktop-bundle-smoke.yml",
    _BUNDLED_WORKFLOW_REL: BUNDLED_TIP_WORKFLOW,
    _HANDOFF_STAGING_TEST_REL: HANDOFF_FIXTURES / "commit_build_staging.sample.py",
    _HANDOFF_SMOKE_TEST_REL: HANDOFF_FIXTURES / "desktop_bundle_smoke.sample.py",
}


def _handoff_plane_tree(tmp_path):
    """The plane as this rule receives it: real upstream files, with the rules that run
    before it already applied, because their output is part of what these anchors name."""
    candidate = tmp_path / "candidate"
    for rel, fixture in _HANDOFF_FIXTURE_PATHS.items():
        path = candidate.joinpath(*rel.split("/"))
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(fixture.read_text(encoding="utf-8"), encoding="utf-8")
    for rule in (_reconcile_github_pages_release_plane, _reconcile_unsigned_darwin_build_env,
                 _reconcile_desktop_release_leg_guards):
        rule(str(candidate))
    return candidate


def test_every_handoff_anchor_names_bytes_upstream_still_ships(tmp_path):
    candidate = _handoff_plane_tree(tmp_path)

    for rel, edits, _marker, _what in _HANDOFF_SURFACES:
        text = (candidate / rel).read_text(encoding="utf-8")
        for old, new in edits:
            head = old.strip().splitlines()[0][:60]
            assert text.count(old) == 1, f"{rel}: anchor absent or ambiguous: {head}"
            assert new not in text, f"{rel}: the fork's shape is already upstream's: {head}"


def test_handoff_plane_accepts_the_inlined_put_anchor(tmp_path):
    """Upstream inlined ``file=`` onto the ``r2.put`` line in ``_put_row``.

    100Ways PR #231 run 50333650563 (job 155272863357) failed closed because
    the short anchor no longer appeared.  The fork still routes that put
    through the store resolver: the new line needs its own anchor, and the
    earlier layout stays valid.  RED with the variant removed (exact CI
    error), GREEN with it present.
    """
    candidate = _handoff_plane_tree(tmp_path)
    path = candidate.joinpath(*_HANDOFF_MODULE_REL.split("/"))
    text = path.read_text(encoding="utf-8")
    assert text.count(_HANDOFF_MODULE_OLD_4) == 1
    path.write_text(text.replace(_HANDOFF_MODULE_OLD_4,
                                 _HANDOFF_MODULE_OLD_4_MOVED, 1), encoding="utf-8")

    saved = _HANDOFF_MOVED_EDITS[_HANDOFF_MODULE_OLD_4]
    try:
        _HANDOFF_MOVED_EDITS[_HANDOFF_MODULE_OLD_4] = ()
        with pytest.raises(GitHubReleaseHandoffAnchorError, match="not all"):
            _reconcile_github_release_handoff_plane(str(candidate))
    finally:
        _HANDOFF_MOVED_EDITS[_HANDOFF_MODULE_OLD_4] = saved

    assert _reconcile_github_release_handoff_plane(str(candidate)) == _HANDOFF_SURFACE_RELS
    updated = path.read_text(encoding="utf-8")
    assert 'store().put(tag=receipt.get("tag", ""), key=prefix + row["path"], file=str(selected[row["path"]]),' in updated
    assert _reconcile_github_release_handoff_plane(str(candidate)) == []


def test_the_handoff_plane_lands_on_upstreams_real_files(tmp_path):
    candidate = _handoff_plane_tree(tmp_path)

    assert _reconcile_github_release_handoff_plane(str(candidate)) == _HANDOFF_SURFACE_RELS

    for rel, edits, marker, what in _HANDOFF_SURFACES:
        text = (candidate / rel).read_text(encoding="utf-8")
        assert marker in text, f"{rel} never got {what}"
        # Every hunk landed.  A pre-migration shape cannot be asserted absent: several anchors
        # are prefixes of their own replacement, which is how an insertion is anchored.
        for _old, new in edits:
            assert new in text, f"{rel} is missing {new.strip().splitlines()[0][:60]}"
        assert BrandingRules().transform_text(text) == text

    # The draft-asset consequence rather than a cosmetic pin: a staged package is not
    # world-readable, so the fetching leg needs the job's own token and cannot fetch public.
    smoke = (candidate / _HANDOFF_SMOKE_WORKFLOW_REL).read_text(encoding="utf-8")
    assert "  RELEASE_HANDOFF_STORE: github\n" in smoke
    assert "GH_TOKEN: ${{ github.token }}" in smoke
    assert "handoff fetch --public-base" not in smoke

    assert _reconcile_github_release_handoff_plane(str(candidate)) == []


def test_the_archive_origin_a_run_publishes_is_the_pinned_stores_and_nothing_else(tmp_path):
    """One run, one origin: the store answers it, and no leg interpolates the bucket variable.

    ``public-root``/``public-base`` reach every later leg's artifact URL, so a run pinned to
    the release store must let that store name them; reading them from
    ``CLOUDFLARE_R2_PUBLIC_URL`` publishes URLs at an origin the run does not have. The
    byte-level guard against a caller trusting a URL it was handed is ``r2.read_public_text``:
    a digest check only means something if the read it digested refused to be redirected away
    from the origin that names the bytes.
    """
    candidate = _handoff_plane_tree(tmp_path)
    assert _reconcile_github_release_handoff_plane(str(candidate)) == _HANDOFF_SURFACE_RELS

    workflow = (candidate / _BUNDLED_WORKFLOW_REL).read_text(encoding="utf-8")
    assert 'printf \'public-root=%s\\npublic-base=%s\\n\' "$origin"' in workflow
    assert '"$CLOUDFLARE_R2_PUBLIC_URL" "$CLOUDFLARE_R2_PUBLIC_URL"' not in workflow
    assert "from scripts.releases.handoff import archive_origin" in workflow

    resolver = (candidate / _HANDOFF_MODULE_REL).read_text(encoding="utf-8")
    assert "def archive_origin(explicit: str | None = None) -> str:" in resolver
    assert "    return r2 if os.environ.get(\"CLOUDFLARE_R2_BUCKET\") else gh_transport" in resolver
    assert "chosen = store(origin)" in resolver

    store = (candidate / _HANDOFF_R2_REL).read_text(encoding="utf-8")
    assert "def read_public_text(base: str, key: str) -> str:" in store
    assert "def read_public_receipt(base: str, key: str) -> dict:\n" \
           "    return json.loads(read_public_text(base, key))" in store

    # Admission resolves the origin for the whole run, so it reaches the plane the same way
    # the legs it gates do -- and a draft asset read without the run's token is a 404.
    validate_job = workflow.split("\n  validate:", 1)[1].split("\n  build-", 1)[0]
    assert "GH_TOKEN: ${{ github.token }}" in validate_job

    step = (candidate / _HANDOFF_ADMISSION_TEST_REL).read_text(encoding="utf-8")
    assert "PYTHONPATH=str(Path(__file__).resolve().parents[2])," in step
    assert "release-content-types.json" in step

    assert BrandingRules().transform_text(resolver) == resolver
    assert BrandingRules().transform_text(store) == store
    assert BrandingRules().transform_text(step) == step

    assert _reconcile_github_release_handoff_plane(str(candidate)) == []


def test_admission_archive_origin_ignores_a_stale_bucket_variable(tmp_path):
    """The pinned store names the origin, even when the repo carries a stale bucket URL.

    Admission publishes ``public-root``/``public-base`` for every later leg.  Handing it
    the repository's ``CLOUDFLARE_R2_PUBLIC_URL`` makes a GitHub-pinned run raise in
    ``public_base_url`` before any build starts; the store pin is the only signal that
    decides which archive this run actually has.
    """
    candidate = _handoff_plane_tree(tmp_path)
    assert _reconcile_github_release_handoff_plane(str(candidate)) == _HANDOFF_SURFACE_RELS

    workflow = (candidate / _BUNDLED_WORKFLOW_REL).read_text(encoding="utf-8")
    match = re.search(r"origin=\$\(python -c '([^']*)'\)", workflow)
    assert match, "admission origin command not found in the generated workflow"
    assert "archive_origin()" in match.group(1)
    assert 'archive_origin(os.environ.get("CLOUDFLARE_R2_PUBLIC_URL"))' not in match.group(1)

    # Replay the generated command against the resolver the rule just wrote, with the
    # release store pinned and the fork's stale variable still present in the environment.
    expected = "https://github.com/nastechresearch/nastech-agent/releases/download"
    root = tmp_path / "repro"
    pkg = root / "scripts" / "releases"
    pkg.mkdir(parents=True)
    (pkg.parent / "__init__.py").write_text("")
    (pkg / "__init__.py").write_text("")
    (pkg / "gh_transport.py").write_text("""\
def public_base_url(explicit=None):
    origin = "https://github.com/nastechresearch/nastech-agent/releases/download"
    if explicit is not None and explicit.rstrip("/") != origin:
        raise ValueError(f"Handoff base {explicit!r} is not this repository's release archive")
    return origin


def owns_origin(base):
    return base.rstrip("/") == public_base_url()
""")
    (pkg / "r2.py").write_text("""\
def public_base_url(explicit=None):
    return "https://r2.invalid"


def owns_origin(base):
    return False
""")
    (pkg / "semver.py").write_text("def is_release_version(value):\n    return bool(value)\n")
    (pkg / "handoff.py").write_text(
        (candidate / "scripts" / "releases" / "handoff.py").read_text(encoding="utf-8")
    )

    env = os.environ.copy()
    env.update(
        PYTHONPATH=str(root),
        RELEASE_HANDOFF_STORE="github",
        GITHUB_REPOSITORY="nastechresearch/nastech-agent",
        CLOUDFLARE_R2_PUBLIC_URL="https://nastech-assets.nastechresearch.workers.dev",
    )
    result = subprocess.run(
        [sys.executable, "-c", match.group(1)], capture_output=True, text=True, env=env
    )
    assert result.returncode == 0, result.stderr
    assert result.stdout.strip() == expected


def test_fork_preferred_replay_cannot_restore_a_stale_admission_origin(tmp_path):
    """The divergence merge's fork preference must not reintroduce the bucket argument.

    The bundled workflow is fork-preferred, so a stale resolver call in the fork's
    copy wins its collision hunk over the handoff rule's rewrite.  The post-merge
    normalization is the last word: one pass fixes the call, a second pass is a
    byte-for-byte no-op, and no other workflow line changes.
    """
    candidate = _handoff_plane_tree(tmp_path)
    assert _reconcile_github_release_handoff_plane(str(candidate)) == _HANDOFF_SURFACE_RELS
    workflow = candidate / _BUNDLED_WORKFLOW_REL
    fixed = workflow.read_text(encoding="utf-8")
    assert "archive_origin()" in fixed
    assert _HANDOFF_ADMISSION_STALE_BLOCK not in fixed

    # Simulate the fork-preferred hunk winning: the fork's earlier span lands back.
    replayed = fixed.replace(_HANDOFF_BUNDLED_WORKFLOW_NEW_8, _HANDOFF_ADMISSION_STALE_BLOCK)
    assert replayed != fixed
    workflow.write_text(replayed, encoding="utf-8")

    assert _reconcile_handoff_admission_origin_final(str(candidate)) == [_BUNDLED_WORKFLOW_REL]
    assert workflow.read_text(encoding="utf-8") == fixed
    assert _reconcile_handoff_admission_origin_final(str(candidate)) == []


def _handoff_plane_union_tree(tmp_path):
    candidate = tmp_path / "candidate"
    paths = {}
    for rel, edits, _marker, _what in _HANDOFF_SURFACES:
        path = candidate.joinpath(*rel.split("/"))
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("\n".join(old for old, _ in edits), encoding="utf-8")
        paths[rel] = path
    return candidate, paths


def test_the_handoff_plane_writes_the_merged_plane(tmp_path):
    """Seven upstream-owned files carry one plane, so the rule has to be their union.

    ``handoff.py`` resolves the store, ``r2.py`` answers the pinned metadata read the
    store selects, the two workflows pin it and carry the token the draft assets need,
    and the three tests replay those legs.  A hunk landing in the wrong file, or two
    overlapping, is a release that stages to one archive and fetches from another.
    """
    candidate, paths = _handoff_plane_union_tree(tmp_path)

    assert _reconcile_github_release_handoff_plane(str(candidate)) == _HANDOFF_SURFACE_RELS

    for rel, edits, marker, _what in _HANDOFF_SURFACES:
        text = paths[rel].read_text(encoding="utf-8")
        assert text == "\n".join(new for _, new in edits)
        assert marker in text
        assert BrandingRules().transform_text(text) == text

    assert _reconcile_github_release_handoff_plane(str(candidate)) == []


def test_the_handoff_plane_stops_when_a_surface_is_partial(tmp_path):
    candidate, paths = _handoff_plane_union_tree(tmp_path)
    rel, edits, _marker, _what = _HANDOFF_SURFACES[0]
    paths[rel].write_text(
        paths[rel].read_text(encoding="utf-8").replace(edits[0][0], "", 1), encoding="utf-8")

    with pytest.raises(GitHubReleaseHandoffAnchorError, match="not all"):
        _reconcile_github_release_handoff_plane(str(candidate))


def test_the_handoff_plane_stops_when_the_resolver_moves(tmp_path):
    """A file matching neither layout would ship a plane with no store selection at all."""
    candidate, paths = _handoff_plane_union_tree(tmp_path)
    paths[_HANDOFF_MODULE_REL].write_text(
        "import json\n\n\ndef stage():\n    return json.dumps({})\n", encoding="utf-8")

    with pytest.raises(GitHubReleaseHandoffAnchorError, match="nor the store resolver"):
        _reconcile_github_release_handoff_plane(str(candidate))


def test_the_handoff_plane_ignores_a_tree_without_the_plane(tmp_path):
    assert _reconcile_github_release_handoff_plane(str(tmp_path / "absent")) == []


# The channel store seam (fork PRs #206 and #208) as the sync receives it: the fork's own
# files at ``origin/main``, which is what ``brand_tree`` plus the five plane rules above leave
# behind for this table to rewrite.  Fixtures rather than the union of the anchors, because
# these hunks sit inside large files whose surrounding lines decide whether an anchor is
# unique -- and uniqueness inside the real file is exactly what a moved upstream breaks.
CHANNEL_SEAM_FIXTURES = Path(__file__).parent / "fixtures" / "channel_store_seam"
_CHANNEL_SEAM_SURFACE_RELS = [rel for rel, _, _ in _CHANNEL_SEAM_SURFACES]
_CHANNEL_SEAM_FIXTURE_PATHS = {rel: CHANNEL_SEAM_FIXTURES / Path(rel).name
                               for rel in _CHANNEL_SEAM_SURFACE_RELS}


def _channel_seam_tree(tmp_path):
    """One candidate tree carrying all six surfaces, untouched by this rule."""
    candidate = tmp_path / "candidate"
    paths = {}
    for rel, fixture in _CHANNEL_SEAM_FIXTURE_PATHS.items():
        path = candidate.joinpath(*rel.split("/"))
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(fixture.read_text(encoding="utf-8"), encoding="utf-8")
        paths[rel] = path
    return candidate, paths


def test_every_channel_seam_anchor_names_bytes_upstream_still_ships(tmp_path):
    candidate, paths = _channel_seam_tree(tmp_path)

    for rel, _marker, edits in _CHANNEL_SEAM_SURFACES:
        text = paths[rel].read_text(encoding="utf-8")
        for old, new in edits:
            head = old.strip().splitlines()[0][:60]
            assert text.count(old) == 1, f"{rel}: anchor absent or ambiguous: {head}"
            assert new not in text, f"{rel}: the fork's shape is already upstream's: {head}"


def test_the_channel_seam_lands_on_upstreams_real_files(tmp_path):
    candidate, paths = _channel_seam_tree(tmp_path)

    assert _reconcile_channel_store_selection(str(candidate)) == _CHANNEL_SEAM_SURFACE_RELS

    for rel, marker, edits in _CHANNEL_SEAM_SURFACES:
        text = paths[rel].read_text(encoding="utf-8")
        assert marker in text, f"{rel} never got its fork shape"
        for _old, new in edits:
            assert new in text, f"{rel} is missing {new.strip().splitlines()[0][:60]}"
        assert BrandingRules().transform_text(text) == text

    # Idempotent: a candidate that already carries the plane is left byte-identical, so a
    # rerun of the sync cannot double-apply a hunk whose anchor is now the fork's own text.
    before = {rel: paths[rel].read_text(encoding="utf-8") for rel in _CHANNEL_SEAM_SURFACE_RELS}
    assert _reconcile_channel_store_selection(str(candidate)) == []
    assert {rel: paths[rel].read_text(encoding="utf-8") for rel in before} == before


def test_the_channel_writes_and_the_head_advance_resolve_through_one_seam(tmp_path):
    """The consequence the PR exists for: no channel write names a store by assumption.

    Asserted as behaviour the fork's own publication code has to keep, not as byte equality
    against a snapshot: a rule that lands the hunks in the wrong file, or that leaves one
    ``R2ChannelStore`` construction behind, would still produce a green-looking diff.
    """
    candidate, paths = _channel_seam_tree(tmp_path)
    _reconcile_channel_store_selection(str(candidate))

    channels = paths["scripts/releases/channels.py"].read_text(encoding="utf-8")
    assert "def write_immutable_feeds(store, reader, prefix: str, root: Path," in channels
    assert "store.put(key, body)" in channels
    assert 'reader.read_bytes(key, hashlib.sha256(body).hexdigest()) != body' in channels

    publish = paths["scripts/releases/channel_publish.py"].read_text(encoding="utf-8")
    releases = paths[_CHANNEL_SEAM_RELEASES_REL].read_text(encoding="utf-8")
    for name, text in (("channel_publish.py", publish), ("channel_releases.py", releases)):
        assert "write_immutable_feeds(publisher.store, publisher.reader, prefix, root, feeds)" in text, name
        assert 'r2.put(tag="", key=key, file=str(file), key_is_full=True, immutable=True)' not in text, name

    # The head advance is bound to the store AND to that store's public origin, together.
    assert "def configured_channel_publisher(" in releases
    assert "channel_public_base()" in releases
    assert "R2ChannelStore(*r2.credentials())" not in releases

    scope = paths["scripts/releases/r2_scope.py"].read_text(encoding="utf-8")
    assert "        from scripts.releases import r2\n        return r2.public_base_url()" in scope
    assert "DEFAULT_PUBLIC_URL" not in scope

    canary = paths[_CHANNEL_SEAM_CANARY_WORKFLOW_REL].read_text(encoding="utf-8")
    assert "  RELEASE_CHANNEL_STORE: github\n" in canary
    assert "  RELEASE_HANDOFF_STORE: github\n" in canary


def test_the_stable_controller_keeps_its_refusal_to_pin_the_channel_seam(tmp_path):
    """One pin in ``stable-release.yml``, and it is the handoff seam -- deliberately.

    The stable head advance reads the tag-scoped release archive, and the writer of that
    archive is still ``r2.put`` inside ``scripts/bundles/release_artifacts.assemble``.  So a
    channel pin here would pair an R2 read with a Pages origin, which is a release that
    fails at the read rather than a release that skipped a step.  This test exists so the
    next engine change has to notice it is refusing something, and so a tidy-up that pins
    both seams cannot land in the rule before the archive writer moves.
    """
    candidate, paths = _channel_seam_tree(tmp_path)
    _reconcile_channel_store_selection(str(candidate))

    stable = paths[_CHANNEL_SEAM_STABLE_WORKFLOW_REL].read_text(encoding="utf-8")
    assert "  RELEASE_HANDOFF_STORE: github\n" in stable
    assert "RELEASE_CHANNEL_STORE" not in stable
    # The refusal is documented where it is enforced, not only here.
    assert "The channel seam stays unpinned here" in stable


def test_the_channel_seam_stops_when_a_surface_is_partial(tmp_path):
    candidate, paths = _channel_seam_tree(tmp_path)
    rel, _marker, edits = _CHANNEL_SEAM_SURFACES[2]
    paths[rel].write_text(
        paths[rel].read_text(encoding="utf-8").replace(edits[3][0], "", 1), encoding="utf-8")

    with pytest.raises(ChannelStoreSeamAnchorError, match="rewrite #4"):
        _reconcile_channel_store_selection(str(candidate))


def test_the_channel_seam_ignores_a_tree_without_the_plane(tmp_path):
    assert _reconcile_channel_store_selection(str(tmp_path / "absent")) == []

    # A surface that exists but is not the channel plane (a reduced tree, a module that
    # never carried the seam) is left byte-identical rather than raising: the plane gate
    # asks whether any anchor of the surface is in the file at all.
    candidate = tmp_path / "reduced"
    path = candidate / "scripts/releases/channel_releases.py"
    path.parent.mkdir(parents=True)
    path.write_text(
        "def publish_release(policy, env, root):\n"
        '    if policy == "canary-release":\n'
        "        return None\n",
        encoding="utf-8",
    )
    before = path.read_text(encoding="utf-8")

    assert _reconcile_channel_store_selection(str(candidate)) == []
    assert path.read_text(encoding="utf-8") == before


def test_no_channel_seam_anchor_touches_the_fork_publication_spans(tmp_path):
    """``_reconcile_fork_release_publication`` owns two spans of this file; this rule owns none of them.

    Both rules rewrite ``scripts/releases/channel_releases.py``, one by copying verbatim
    spans out of the fork tree and one by table.  An anchor that reaches into a span would
    be applied to text the other rule has already replaced -- and which of them wins would
    depend on registration order rather than on the plane.  So the separation is an
    invariant, and this is the only place it is checked.
    """
    text = _CHANNEL_SEAM_FIXTURE_PATHS[_CHANNEL_SEAM_RELEASES_REL].read_text(encoding="utf-8")
    lines = text.splitlines(keepends=True)

    def span(start_needle, end_needle):
        start = next(index for index, line in enumerate(lines) if line.startswith(start_needle))
        end = next(index for index, line in enumerate(lines) if line.startswith(end_needle))
        return (start, end)

    owned = [span("_ASSET_SUFFIXES = (", "def publish_release("),
             span('    if policy == "canary-release":', "    def release_gate(")]
    edits = next(edits for rel, _marker, edits in _CHANNEL_SEAM_SURFACES
                 if rel == _CHANNEL_SEAM_RELEASES_REL)
    for index, (old, _new) in enumerate(edits, start=1):
        start = text.index(old)
        first = text[:start].count("\n")
        last = first + old.count("\n")
        for owned_start, owned_end in owned:
            assert not (first < owned_end and last > owned_start), (
                f"hunk #{index} of the channel seam reaches into the fork publication span "
                f"{owned_start}-{owned_end}; one of the two rules has to give up that text")


def _free_runner_js_lane_tree(tmp_path):
    """A branded candidate tree carrying upstream's JS lane job and script."""
    candidate = tmp_path / "candidate"
    scripts = candidate / ".github" / "scripts"
    workflows = candidate / ".github" / "workflows"
    scripts.mkdir(parents=True)
    workflows.mkdir(parents=True)
    (workflows / "js-tests.yml").write_text(
        "jobs:\n"
        "  check:\n"
        "    name: JS & TS checks\n"
        "    runs-on: ubuntu-latest\n"
        "    timeout-minutes: 30\n"
        "    steps:\n"
        "      - uses: actions/checkout@f548e57e544e1ff5a4c46bf1e1b8685f8e4a348a\n"
        "      - name: Run all workspace checks\n"
        "        run: node .github/scripts/run-workspace-checks.mjs\n"
        "      - name: Check the checkout is clean\n"
        "        uses: ./.github/actions/check-clean-worktree\n",
        encoding="utf-8",
    )
    (scripts / "run-workspace-checks.mjs").write_text(
        "/** @returns {{pkg: string, script: string}[]} */\n"
        "function discoverUnits() {\n"
        "  const units = []\n"
        "  return units\n"
        "}\n",
        encoding="utf-8",
    )
    return candidate, workflows, scripts


def test_free_runner_js_lane_shards_the_one_long_unit(tmp_path):
    """The UI suite spreads over legs; the job's 30-minute cap does not move.

    Measured on PR #172 job 122163805252: ``apps/desktop :: check:test:ui`` ran
    1,684.3 s of a 1,682.5 s job, every one of its 12,189 tests passing, and the
    job was still cancelled at the cap.  Splitting that unit is the only edit
    that fits it, because the other nine units finish inside its shadow.
    """
    candidate, workflows, scripts = _free_runner_js_lane_tree(tmp_path)
    changed = _reconcile_free_runner_js_lane(str(candidate))
    assert set(changed) == {
        ".github/scripts/run-workspace-checks.mjs",
        ".github/workflows/js-tests.yml",
    }
    text = (workflows / "js-tests.yml").read_text(encoding="utf-8")
    assert "    timeout-minutes: 30\n" in text
    assert "        include:\n          - leg: workspace\n" in text
    for leg in range(1, 5):
        assert f"            ui_shard: {leg}/4\n" in text
    assert "          JS_CHECK_SKIP: apps/desktop::check:test:ui\n" in text
    assert "        run: npm run --prefix apps/desktop test:ui -- " \
           "--shard=${{ matrix.ui_shard }}\n" in text
    # The lane contract: the cleanliness step stays the last step of the job.
    assert text.rstrip().endswith("uses: ./.github/actions/check-clean-worktree")
    seam = (scripts / "run-workspace-checks.mjs").read_text(encoding="utf-8")
    assert "  return units\n" not in seam
    assert "JS_CHECK_SKIP" in seam
    assert _reconcile_free_runner_js_lane(str(candidate)) == []


def test_free_runner_js_lane_rewrites_upstreams_own_shards(tmp_path):
    """Upstream moved the JS lane onto two shards; the fork still uses four legs."""
    candidate, workflows, _scripts = _free_runner_js_lane_tree(tmp_path)
    path = workflows / "js-tests.yml"
    text = path.read_text(encoding="utf-8")
    text = text.replace(
        "    name: JS & TS checks\n",
        "    name: JS & TS checks (${{ matrix.shard }}/${{ strategy.job-total }})\n"
        "    strategy:\n"
        "      fail-fast: false\n"
        "      matrix:\n"
        "        shard: [1, 2]\n",
    )
    text = text.replace(
        "        run: node .github/scripts/run-workspace-checks.mjs\n",
        '        run: just check-js-ci --shard "${{ matrix.shard }}/${{ strategy.job-total }}"\n'
        "      - name: Install WhatsApp bridge dependencies\n"
        "        if: matrix.shard == 2\n"
        "        run: just js-install-whatsapp-bridge\n"
        "      - name: Run WhatsApp bridge node tests\n"
        "        if: matrix.shard == 2\n"
        "        run: just test-whatsapp-bridge\n"
        "      - name: Key caches\n"
        "        env:\n"
        "          SHARD: ${{ matrix.shard }}\n",
    )
    path.write_text(text, encoding="utf-8")

    assert ".github/workflows/js-tests.yml" in _reconcile_free_runner_js_lane(
        str(candidate))

    out = path.read_text(encoding="utf-8")
    assert "        shard: [1, 2]\n" not in out
    assert "name: JS & TS checks (${{ matrix.leg }})\n" in out
    assert "            ui_shard: 4/4\n" in out
    assert "if: matrix.leg == 'workspace'\n" in out
    assert "SHARD: ${{ matrix.leg }}\n" in out
    assert "        run: just check-js-ci\n" in out
    assert "matrix.shard" not in out
    assert _reconcile_free_runner_js_lane(str(candidate)) == []


def test_free_runner_js_lane_keeps_the_launch_steps_env(tmp_path):
    """Upstream added a diff-scoped oxlint base on the launch step's env block."""
    candidate, workflows, _scripts = _free_runner_js_lane_tree(tmp_path)
    path = workflows / "js-tests.yml"
    path.write_text(
        path.read_text(encoding="utf-8").replace(
            "      - name: Run all workspace checks\n"
            "        run: node .github/scripts/run-workspace-checks.mjs\n",
            "      - name: Run all workspace checks\n"
            "        env:\n"
            "          OXLINT_WARN_BASE: ${{ steps.lint-base.outputs.base }}\n"
            "        run: node .github/scripts/run-workspace-checks.mjs\n",
        ),
        encoding="utf-8",
    )

    assert _reconcile_free_runner_js_lane(str(candidate)) != []

    out = path.read_text(encoding="utf-8")
    assert "          JS_CHECK_SKIP: apps/desktop::check:test:ui\n" in out
    assert '          OXLINT_WARN_BASE: ${{ steps.lint-base.outputs.base }}\n' in out
    assert _reconcile_free_runner_js_lane(str(candidate)) == []


def test_free_runner_js_lane_preserves_just_launcher(tmp_path):
    candidate, workflows, _scripts = _free_runner_js_lane_tree(tmp_path)
    workflow = workflows / "js-tests.yml"
    workflow.write_text(
        workflow.read_text(encoding="utf-8").replace(
            "run: node .github/scripts/run-workspace-checks.mjs",
            "run: just check-js-ci",
        ),
        encoding="utf-8",
    )
    _reconcile_free_runner_js_lane(str(candidate))
    text = workflow.read_text(encoding="utf-8")
    assert "        run: just check-js-ci\n" in text
    assert "        run: node .github/scripts/run-workspace-checks.mjs\n" not in text
    assert _reconcile_free_runner_js_lane(str(candidate)) == []


def test_free_runner_js_lane_stops_when_the_skip_seam_is_missing(tmp_path):
    """Legs without the seam re-run every unit, which is the original timeout."""
    candidate, workflows, scripts = _free_runner_js_lane_tree(tmp_path)
    _reconcile_free_runner_js_lane(str(candidate))
    (scripts / "run-workspace-checks.mjs").write_text(
        "function discoverUnits() {\n  const units = []\n  return units\n}\n",
        encoding="utf-8",
    )
    with pytest.raises(FreeRunnerParallelismError, match="JS_CHECK_SKIP"):
        _reconcile_free_runner_js_lane(str(candidate))


def test_free_runner_js_lane_stops_when_the_workflow_is_not_sharded(tmp_path):
    """A seam nobody calls means the fork reverted to the single long-pole job."""
    candidate, workflows, _scripts = _free_runner_js_lane_tree(tmp_path)
    _reconcile_free_runner_js_lane(str(candidate))
    (workflows / "js-tests.yml").write_text(
        "jobs:\n"
        "  check:\n"
        "    name: JS & TS checks\n"
        "    runs-on: ubuntu-latest\n"
        "    timeout-minutes: 30\n",
        encoding="utf-8",
    )
    with pytest.raises(FreeRunnerParallelismError, match="dead code"):
        _reconcile_free_runner_js_lane(str(candidate))


def test_free_runner_js_lane_stops_when_the_step_anchor_moves(tmp_path):
    candidate, workflows, scripts = _free_runner_js_lane_tree(tmp_path)
    path = scripts / "run-workspace-checks.mjs"
    path.write_text(
        path.read_text(encoding="utf-8").replace("  return units\n", "  return []\n"),
        encoding="utf-8",
    )
    with pytest.raises(FreeRunnerParallelismError, match="anchor|return units"):
        _reconcile_free_runner_js_lane(str(candidate))


def _browse_budget_tree(tmp_path, text):
    """A branded candidate tree carrying ``text`` as the drift-test file."""
    candidate = tmp_path / "candidate"
    path = candidate / _BROWSE_BUDGET_TEST_REL
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return candidate, path


#: Upstream's own pin of the browse budget, which no rewrite pair touches.  It rides along in the
#: fixture so a test can prove the rule leaves the budget value alone instead of trusting that it
#: did: ``3.0`` is the number the red lane was measured against.
_BROWSE_BUDGET_PIN = (
    "    assert reconcile.BROWSE_INTEGRITY_BUDGET_S == reconcile.BROWSE_RECONCILE_BUDGET_S == 3.0\n"
)


def _browse_budget_pre():
    """The pre-rewrite file: every pair's pre-image, in order, plus the untouched budget pin."""
    return "".join(before for before, _ in _BROWSE_BUDGET_EDITS) + _BROWSE_BUDGET_PIN


def _browse_budget_rewritten(tmp_path):
    """Run the rule on the real pre-image and hand back the produced file text."""
    candidate, path = _browse_budget_tree(tmp_path, _browse_budget_pre())
    assert _reconcile_browse_budget_flock_tests(str(candidate)) is True
    return path.read_text(encoding="utf-8")


class _BudgetSkip(Exception):
    """Raised by the stubbed ``pytest.skip`` so the executed block can report a skip."""


def _budget_block(text):
    """The produced file's parse-and-bound block, dedented, ready to exec.

    The tests below execute the injected source against frames the child itself would print,
    instead of restating its arithmetic here -- a re-implementation would pass when the rewrite
    does not.
    """
    lines = text.splitlines()
    start = next(i for i, line in enumerate(lines) if 'result.split(" ", 7)' in line)
    end = next(i for i, line in enumerate(lines) if line == "    assert charge < budget_s + 2, out")
    picked = [line[4:] if line.startswith("    ") else line for line in lines[start : end + 1]]
    return "\n".join(picked)


def _budget_child_report(text):
    """The produced child's own frame-print, as source, from its end stamp onwards."""
    lines = text.splitlines()
    start = next(i for i, line in enumerate(lines) if line == "    ended = time.monotonic()")
    tail = "exc.detail, flush=True)"
    end = next(i for i, line in enumerate(lines[start:], start) if line.rstrip().endswith(tail))
    picked = [line[4:] if line.startswith("    ") else line for line in lines[start : end + 1]]
    return "\n".join(picked) + "\n"


def _budget_child_slow(text):
    """The produced child's ``slow()`` body, dedented to module level."""
    lines = text.splitlines()
    start = next(i for i, line in enumerate(lines) if line == "        def slow():")
    body = []
    for line in lines[start + 1 :]:
        if not line.startswith("            "):
            break
        body.append(line[8:])
    return "def slow():\n" + "\n".join(body) + "\n"


def _budget_child_stamp(text):
    """The produced child's stamp block, dedented: where the window begins and late is snapshot."""
    lines = text.splitlines()
    start = next(
        i
        for i, line in enumerate(lines)
        if line == '    if holding_lock() and (phase == "integrity") == read_only:'
    )
    end = next(i for i, line in enumerate(lines[start:], start) if 'print("slowed"' in line)
    picked = [line[4:] if line.startswith("    ") else line for line in lines[start : end + 1]]
    return "\n".join(picked) + "\n"


class _DrivenClock:
    """A monotonic clock we advance ourselves: its ``sleep`` arrives ``late_by`` seconds late.

    No real sleeping, and no literal delay added to the suite -- the host's lateness is the datum,
    so the test supplies it directly.
    """

    def __init__(self, late_by=0.0):
        self.now = 0.0
        self.late_by = late_by

    def monotonic(self):
        return self.now

    def sleep(self, seconds):
        self.now += seconds + self.late_by


def _run_budget_block(text, frame, budget_s=3.0, wait_s=20.0):
    """Exec the produced bound block against one child frame; returns its namespace or raises.

    ``wait_s`` is deliberately far above the boot value the parent reads in production: these
    callers drive the charge arithmetic, and the host escapes in front of it are pinned by their own
    tests. A frame replaying a real red (2.9 s of oversleep against a 2 s margin) would otherwise be
    skipped as starved before the bound under test ever runs.
    """

    def _skip(message):
        raise _BudgetSkip(message)

    namespace = {
        "result": frame,
        "out": frame,
        "budget_s": budget_s,
        "wait_s": wait_s,
        "pytest": types.SimpleNamespace(skip=_skip),
    }
    exec(compile(_budget_block(text), "<budget bound>", "exec"), namespace)
    return namespace


#: The real upstream file at commit 9dbaa77c, the shape factory run 6 branded.
#: Upstream refactored this test's budget plumbing after 27e38935 -- the
#: ``import nastech_state_reconcile as reconcile`` + ``getattr(reconcile,
#: "BROWSE_RECONCILE_BUDGET_S", ...)`` pair became a direct
#: ``from persistence.core.admin import BROWSE_RECONCILE_BUDGET_S`` -- which is
#: exactly why rewrite #11's old import anchor stopped matching and the factory
#: stopped at reconcile.  Keeping the verbatim file here makes that regression
#: concrete instead of relying only on the self-derived pre-image above.
_BROWSE_LIVE_UPSTREAM = Path(__file__).resolve().parent / (
    "fixtures/browse_budget_flock/upstream_9dbaa77c.py.txt"
)


def test_browse_budget_flock_tests_apply_to_live_upstream_refactor(tmp_path):
    """The real 9dbaa77c file brands and rewrites cleanly, and stays a fixed point.

    This is the exact case factory run 6 hit: a stale import anchor left the
    flock-budget tests on upstream's absolute-second bounds.  The rewrite must
    now land on the refactored file, keep upstream's new budget plumbing
    intact, and install the ``OwnershipConflict`` import pair #12 needs.
    """
    branded = BrandingRules().transform_text(_BROWSE_LIVE_UPSTREAM.read_text(encoding="utf-8"))
    candidate, path = _browse_budget_tree(tmp_path, branded)

    assert _reconcile_browse_budget_flock_tests(str(candidate)) is True
    text = path.read_text(encoding="utf-8")
    # The rewrite landed on the refactored shape...
    assert "def _hold_release_latency(" in text
    assert "assert charge < budget_s + 2, out" in text
    assert "from gateway.runtime_ownership import OwnershipConflict, ProfileOwnership" in text
    # ...without clobbering upstream's new budget source...
    assert "from persistence.core.admin import BROWSE_RECONCILE_BUDGET_S" in text
    assert "budget_s = BROWSE_RECONCILE_BUDGET_S" in text
    # ...and is stable on the next sync.
    assert _reconcile_browse_budget_flock_tests(str(candidate)) is False
    assert path.read_text(encoding="utf-8") == text


def test_browse_budget_flock_tests_rebuild_the_host_aware_bounds(tmp_path):
    """Every rewrite pair applies, in order, and the result is a fixed point.

    The fixture is the rule's own pre-image stitched together, so a pair that no longer matches
    upstream -- or one that overlaps its neighbour's context -- fails here instead of on the
    fork's macOS lane.
    """
    pre = _browse_budget_pre()
    expected = (
        "".join(after for _, after in _BROWSE_BUDGET_EDITS) + _BROWSE_BUDGET_PIN
    ).replace(_BROWSE_STARTUP_SKIP, _BROWSE_OVERSLEEP_SKIP, 1)
    candidate, path = _browse_budget_tree(tmp_path, pre)

    assert _reconcile_browse_budget_flock_tests(str(candidate)) is True
    text = path.read_text(encoding="utf-8")
    assert text == expected
    assert _reconcile_browse_budget_flock_tests(str(candidate)) is False
    assert path.read_text(encoding="utf-8") == expected
    # The rewritten file must charge the budgeted window, not the child's whole wall time.
    assert "assert charge < budget_s + 2, out" in text
    assert 'result.split(" ", 7)' in text
    assert "assert float(elapsed) < budget_s + 2" not in text


@pytest.mark.parametrize("drop", [0, 3, 4, 5, 7, 11, 13])
def test_browse_budget_flock_tests_fail_loudly_when_upstream_moved(tmp_path, drop):
    """A rewrite that stopped matching raises; it never no-ops into a silent red lane."""
    pairs = list(_BROWSE_BUDGET_EDITS)
    pairs.pop(drop)
    candidate, _ = _browse_budget_tree(
        tmp_path, "".join(before for before, _ in pairs) + "\ndef _unrelated():\n    return 1\n"
    )

    with pytest.raises(BrowseBudgetFlockTestError) as excinfo:
        _reconcile_browse_budget_flock_tests(str(candidate))
    message = str(excinfo.value)
    assert f"rewrite #{drop + 1}" in message
    assert "_reconcile_browse_budget_flock_tests" in message
    assert "macOS" in message
    # The raise carries the red it is guarding, measured on the lane, so the sync failure is
    # self-explaining: the assertion that crossed and the budget it crossed.
    assert "assert 5.773591583999973 < (3.0 + 2)" in message


def test_browse_budget_child_and_parent_share_one_report(tmp_path):
    """The bound is fed by the child's own account: exec the child's print, exec the parent's read.

    Nothing here restates the arithmetic -- the two snippets come out of the rewritten file and run
    against a clock the test drives, so the frame the child writes is literally the frame the parent
    parses.
    """
    text = _browse_budget_rewritten(tmp_path)
    clock = _DrivenClock()
    clock.now = 6.77  # the instant the child's budgeted phase ends, on the host's own clock
    written = []
    namespace = {
        "time": clock,
        "started": 0.4,
        "slowed_at": 1.0,
        "late_at": 1.2,  # the lateness already accrued when this window was stamped
        "callbacks": 302,
        "late": 2.9,
        "exc": types.SimpleNamespace(status_code=503, detail="nothing was changed here"),
        "print": lambda *a, **kw: written.append(" ".join(str(part) for part in a)),
    }
    exec(compile(_budget_child_report(text), "<child frame>", "exec"), namespace)
    frame = written[0]

    # The same frame, read back by the parent block the rule produced: the window the child stamped,
    # the lateness it counted and the snapshot taken at the stamp are what the bound is compared to.
    env = _run_budget_block(text, frame)
    assert env["window"] == pytest.approx(5.77)
    assert env["callbacks"] == 302 and env["late"] == pytest.approx(2.9)
    assert env["late_at"] == pytest.approx(1.2)
    assert env["status"] == "503"
    assert env["charge"] == pytest.approx(5.77 - (2.9 - 1.2))


def test_browse_budget_bound_charges_the_reported_evidence(tmp_path):
    """A phase that ran its callbacks and arrived late inside its own window passes on that proof.

    These are job 120651211235's numbers: ``window`` 5.77 s against ``3.0 + 2``, with
    ``assert status == "503"`` already passed in front of it. The ``late_at`` field says almost
    all of that lateness accrued after the window's stamp, so the credit is real.
    """
    text = _browse_budget_rewritten(tmp_path)
    frame = "RESULT 503 6.121000250000009 5.773591584 302 2.91 0.01 nothing was changed"

    env = _run_budget_block(text, frame)
    assert env["charge"] == pytest.approx(5.773591584 - (2.91 - 0.01))
    assert env["charge"] < 3.0 + 2  # the untouched bound, fed by the child's own account
    # The raw window on its own was over the bound -- that is the red this closes.
    assert env["window"] > 3.0 + 2


def test_browse_budget_bound_still_fails_a_real_overshoot(tmp_path):
    """A browse that genuinely runs past its budget is still red, lateness or no lateness.

    Measured on a doctored product that ignores its own abort until 8 s: ``window`` 8.14 s, 796
    callbacks, within-window lateness only 0.14 s -- the injected disk time it accrued stays
    charged.
    """
    text = _browse_budget_rewritten(tmp_path)
    frame = "RESULT 503 9.001 8.142554323 796 0.139849165 0.0 nothing was changed"

    with pytest.raises(AssertionError):
        _run_budget_block(text, frame)


@pytest.mark.parametrize(
    ("window", "callbacks", "late", "late_at"),
    [
        # No callback ran, so there is no account to credit: charge the whole wall time.
        (5.77, 0, 2.9, 0.0),
        # The within-window excess cannot exceed the window it lives in: an incoherent report
        # earns nothing.
        (5.77, 302, 9.9, 0.0),
        # A negative lateness is not a subtraction the bound may make.
        (5.77, 302, -1.0, 0.0),
        # The hole this closes: late == the whole window, but ALL of it accrued before this
        # window's stamp (late_at == late), so the credit is zero and the raw window is charged.
        # The branch as pushed credited 5.77 - 5.77 = 0 here and passed a phase that overslept.
        (5.77, 302, 5.77, 5.77),
        # A snapshot ahead of the counter it snapshots is not an account: charge the whole wall
        # time.
        (5.77, 302, 2.9, 9.9),
        # The child stamped no phase at all, so its window is the -1.0 sentinel: an unmeasured
        # window must read as "unproven", never as "cost nothing". The real child cannot reach
        # the bound like this (it asserts the "slowed" line first), but the bound may not depend
        # on that -- this is the frame that would have gone green on -1.0 < 5.
        (-1.0, 0, 0.0, -1.0),
    ],
)
def test_browse_budget_bound_only_credit_a_coherent_account(
    tmp_path, window, callbacks, late, late_at
):
    """The credit is withheld unless the report proves the lateness is inside the window charged.

    A window the child never stamped is the same class of unproven claim, so the fallback charges
    the whole wall time rather than the sentinel.
    """
    text = _browse_budget_rewritten(tmp_path)
    frame = f"RESULT 503 6.121 {window} {callbacks} {late} {late_at} nothing was changed"

    with pytest.raises(AssertionError):
        _run_budget_block(text, frame)


def test_browse_budget_child_counts_lateness_not_its_own_injected_delay(tmp_path):
    """The child's counter charges the simulated disk fully and credits only the scheduler.

    ``late_by=0`` is a host that wakes exactly when told: the delay it slept is the fixture's work,
    so nothing is credited. ``late_by=0.05`` is a host that oversleeps: that, and only that, is.
    """
    text = _browse_budget_rewritten(tmp_path)
    source = compile(_budget_child_slow(text), "<child slow>", "exec")

    def run(late_by, times):
        clock = _DrivenClock(late_by=late_by)
        namespace = {
            "time": clock,
            "handler": lambda: 0,
            "_STEP_S": 0.01,
            "callbacks": 0,
            "late": 0.0,
        }
        exec(source, namespace)
        for _ in range(times):
            namespace["slow"]()
        return namespace

    on_time = run(0.0, 4)
    assert on_time["callbacks"] == 4
    assert on_time["late"] == pytest.approx(0.0)

    oversleeping = run(0.05, 4)
    assert oversleeping["callbacks"] == 4
    assert oversleeping["late"] == pytest.approx(0.2)


def test_browse_budget_second_stamp_credits_only_its_own_window(tmp_path):
    """A re-stamped window cannot be excused by lateness an earlier phase accrued.

    This drives the produced child itself -- its stamp block, its ``slow()`` and its frame print,
    all extracted from the rewritten file and exec'd against a driven clock -- across TWO slowed
    phases: the first oversleeps its injected delay by 2.0 s in total, the second does the
    budgeted phase's own work slowly but sleeps exactly when told. The child's own print therefore
    reports ``late == late_at == 2.0`` with ``window == 6.0``, and the parent bound, exec'd on
    those bytes, must charge the full 6.0 s and go red. The branch as pushed credited the whole
    2.0 s (``0.0 <= late <= window``), charged 4.0 s against ``3.0 + 2`` and passed -- the green
    test that asserted nothing this closes.
    """
    text = _browse_budget_rewritten(tmp_path)
    slow_src = compile(_budget_child_slow(text), "<child slow>", "exec")
    stamp_src = compile(_budget_child_stamp(text), "<child stamp>", "exec")
    report_src = compile(_budget_child_report(text), "<child frame>", "exec")
    clock = _DrivenClock(late_by=0.0)
    written = []
    namespace = {
        "time": clock,
        "handler": lambda: 0,
        "_STEP_S": 0.01,
        "callbacks": 0,
        "late": 0.0,
        "holding_lock": lambda: True,
        "phase": "browse",
        "read_only": False,
        "slowed_at": None,
        "late_at": None,
        "started": 1.0,
        "exc": types.SimpleNamespace(status_code=503, detail="nothing was changed here"),
        "print": lambda *a, **kw: written.append(" ".join(str(part) for part in a)),
    }
    exec(slow_src, namespace)

    # Phase one: the lock is ours, the window is stamped, and the host oversleeps every injected
    # delay by half a second.
    clock.now = 1.0
    exec(stamp_src, namespace)
    clock.late_by = 0.5
    for _ in range(4):
        namespace["slow"]()
    assert namespace["late"] == pytest.approx(2.0)
    assert written[0] == "slowed"

    # The child re-stamps: a second budgeted connect qualifies, so `window` will now measure only
    # what follows this stamp -- and everything the first phase overslept is outside it.
    clock.late_by = 0.0
    exec(stamp_src, namespace)
    assert namespace["late_at"] == pytest.approx(2.0)

    # Phase two: six seconds of budgeted work, run on time (the advance beyond the four callbacks
    # stands for the slow product, not a slow scheduler).
    stamp_now = clock.now
    clock.now += 6.0 - 4 * 0.01
    for _ in range(4):
        namespace["slow"]()
    exec(report_src, namespace)
    frame = written[-1]

    # The bytes are the child's own proof: window six, lateness two, snapshot two -- all of the
    # credited quantity accrued before the window being charged.
    parts = frame.split(" ")
    assert parts[0] == "RESULT" and parts[1] == "503"
    assert float(parts[3]) == pytest.approx(6.0)  # window
    assert float(parts[5]) == pytest.approx(2.0)  # late (process-wide)
    assert float(parts[6]) == pytest.approx(2.0)  # late_at (snapshot at the stamp)
    assert " ".join(parts[7:]) == "nothing was changed here"
    assert namespace["slowed_at"] == pytest.approx(stamp_now)

    # wait_s 6.0 keeps the startup skip's margin (3.0 s) wider than the 2.0 s the first phase
    # spent before the final stamp, so the skip predicate -- which this bound must not borrow --
    # stays silent and the full window reaches the assertion.
    with pytest.raises(AssertionError):
        _run_budget_block(text, frame, wait_s=6.0)


def test_browse_budget_bound_and_constants_survive_the_rewrite(tmp_path):
    """Neither the margin nor the budget is edited: the produced file still says what upstream did.

    The pin upstream writes for the budget value itself rides through the fixture untouched, so a
    rule that quietly moved ``3.0`` or padded ``+ 2`` would fail here rather than in the lane.
    """
    text = _browse_budget_rewritten(tmp_path)
    assert text.count("budget_s + 2") == 1
    assert "assert charge < budget_s + 2, out" in text
    # Rewrite #11 now only adds the OwnershipConflict import pair #12 needs; it
    # no longer carries (or edits) upstream's budget-source line.  What must
    # survive is the == 3.0 pin and the + 2 margin, asserted here and below.
    assert "from gateway.runtime_ownership import OwnershipConflict, ProfileOwnership" in text
    assert _BROWSE_BUDGET_PIN in text  # the == 3.0 pin, verbatim
    for widened in ("budget_s + 3", "budget_s + 2.5", "budget_s * 2", "BUDGET_S = 4"):
        assert widened not in text


def test_browse_budget_host_skip_did_not_get_broader(tmp_path):
    """Every skip is a measured one: no unconditional escape, no skipif, no xfail.

    A lane that skips by asserting nothing is worse than a red one. The three escapes are keyed on
    measurements the child itself reports -- hand-off latency, startup outside the budgeted phase,
    and scheduler oversleep accrued *inside* the window (``late - late_at``, never the whole
    ``late``) -- and each fires only against ``margin``, the seconds between the browse budget and
    boot's wait.
    """
    text = _browse_budget_rewritten(tmp_path)
    assert text.count("pytest.skip(") == 3
    assert "pytest.skip_if" not in text and "skipif" not in text and "xfail" not in text
    guards = [line.strip() for line in text.splitlines() if line.rstrip().endswith("> margin:")]
    assert guards == [
        "if window >= 0 and startup > margin:",
        "if window >= 0 and late - late_at > margin:",
    ]
    assert "if latency > _SLOW_HANDOFF_SKIP_S:" in text
    assert "    margin = wait_s - budget_s" in text
    # The oversleep credit is window-scoped: the process-wide counter alone would zero the charge.
    assert "late - late_at > margin" in text
    assert "late > margin" not in text


def test_browse_budget_oversleep_skip_reaches_an_already_rewritten_tree(tmp_path):
    """A tree carrying the older rewrite gains the skip; the next pass is a no-op."""
    legacy = "".join(after for _, after in _BROWSE_BUDGET_EDITS) + _BROWSE_BUDGET_PIN
    candidate, path = _browse_budget_tree(tmp_path, legacy)

    assert _reconcile_browse_budget_flock_tests(str(candidate)) is True
    text = path.read_text(encoding="utf-8")
    assert "if window >= 0 and late - late_at > margin:" in text
    assert text.count("pytest.skip(") == 3
    assert _reconcile_browse_budget_flock_tests(str(candidate)) is False
    assert path.read_text(encoding="utf-8") == text


def test_browse_budget_flock_reconcile_is_registered_in_reconcile_tree(tmp_path):
    """``reconcile_tree`` must dispatch the new rule, or the fork never receives it."""
    root = tmp_path / "candidate"
    path = root / _BROWSE_BUDGET_TEST_REL
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(_browse_budget_pre(), encoding="utf-8")

    result = reconcile_tree(str(root))
    assert _BROWSE_BUDGET_TEST_REL in result.fixed
    assert "def _hold_release_latency(" in path.read_text(encoding="utf-8")
    # What the pipeline delivers is byte-for-byte what the rule alone produces -- and the two
    # blocks it injected compile as real source (the stitched fixture is fragments, so the whole
    # file is compiled on the branded tree instead, where it is one).
    delivered = path.read_text(encoding="utf-8")
    assert delivered == _browse_budget_rewritten(tmp_path / "direct")
    compile(_budget_child_report(delivered), "<child frame>", "exec")
    compile(_budget_block(delivered), "<budget bound>", "exec")
    compile(_budget_child_slow(delivered), "<child slow>", "exec")


def test_new_timeout_reconciles_are_registered_in_reconcile_tree(tmp_path):
    """A new reconcile only runs if ``reconcile_tree`` dispatches it."""
    root = tmp_path / "candidate"
    (root / "tests-js").mkdir(parents=True)
    (root / "tests-js" / "bundle-smoke-metadata.test.mjs").write_text(
        "test('x', () => {\n  expect(1).toBe(1)\n}, 15_000)\n", encoding="utf-8"
    )
    (root / "tests" / "tui_gateway").mkdir(parents=True)
    (root / "tests" / "tui_gateway" / "test_compute_host.py").write_text(
        "def _read_json_line(out, timeout: float = 2.0):\n    return out.get(timeout=timeout)\n\n\n"
        "def test_x():\n    proc.wait(timeout=2)\n",
        encoding="utf-8",
    )

    result = reconcile_tree(str(root))
    assert "tests-js/bundle-smoke-metadata.test.mjs" in result.fixed
    assert "tests/tui_gateway/test_compute_host.py" in result.fixed


def test_python_test_timeout_reconcile_widens_templated_and_e2e_jobs(tmp_path):
    candidate = tmp_path / "candidate"
    wf = candidate / ".github" / "workflows"
    wf.mkdir(parents=True)
    path = wf / "tests.yml"
    path.write_text(
        "jobs:\n"
        "  test:\n"
        "    name: Run tests (${{ matrix.slice }}/2)\n"
        "    runs-on: ubuntu-latest\n"
        "    timeout-minutes: 30\n"
        "  e2e:\n"
        "    if: inputs.e2e\n"
        "    timeout-minutes: 30\n"
        "  e2e-upgrade-plan:\n"
        "    timeout-minutes: 5\n"
        "  e2e-upgrade:\n"
        "    timeout-minutes: 60\n"
        "  unrelated:\n"
        "    name: e2e\n"
        "    timeout-minutes: 30\n",
        encoding="utf-8",
    )

    changed = _reconcile_python_test_timeout(str(candidate))
    assert changed == [".github/workflows/tests.yml"]
    text = path.read_text(encoding="utf-8")
    assert (
        "    name: Run tests (${{ matrix.slice }}/2)\n"
        "    runs-on: ubuntu-latest\n"
        "    timeout-minutes: 75\n"
    ) in text
    assert text.count("timeout-minutes: 75") == 2
    # A job whose *name* is ``e2e`` keeps its budget; only the ``e2e`` key moves.
    assert "name: e2e\n    timeout-minutes: 30\n" in text
    # The auxiliary e2e upgrade lanes keep their own budgets.
    assert "timeout-minutes: 5\n" in text
    assert "timeout-minutes: 60\n" in text
    # Fixed point.
    assert _reconcile_python_test_timeout(str(candidate)) == []
    # A file without the target jobs is a no-op.
    path.write_text("jobs:\n  other:\n    timeout-minutes: 30\n", encoding="utf-8")
    assert _reconcile_python_test_timeout(str(candidate)) == []


def test_js_test_timeouts_reconcile_raises_slow_vitest_budgets(tmp_path):
    candidate = tmp_path / "candidate"
    js = candidate / "tests-js"
    js.mkdir(parents=True)
    smoke = js / "bundle-smoke-metadata.test.mjs"
    smoke.write_text(
        "test('channel smoke', () => {\n"
        "  expect(1).toBe(1)\n"
        "}, 15_000)\n",
        encoding="utf-8",
    )
    probe = js / "update-ui.test.mjs"
    probe.write_text(
        "test('other', () => {\n"
        "  expect(1).toBe(1)\n"
        "})\n\n"
        "test.skipIf(process.platform === 'win32')('probe Git reaches the staged main', () => {\n"
        "  expect(() => sourceBranchProbe.prepareSourceBranchEnvironment(checkout, "
        "'0'.repeat(40), git, capturedEnv, launchEnv)).toThrow(/does not match expected/)\n"
        "  } finally {\n"
        "    fs.rmSync(root, { recursive: true, force: true })\n"
        "  }\n"
        "})\n\n"
        "test('after', () => {\n"
        "  expect(1).toBe(1)\n"
        "})\n",
        encoding="utf-8",
    )

    changed = _reconcile_js_test_timeouts(str(candidate))
    assert set(changed) == {
        "tests-js/bundle-smoke-metadata.test.mjs",
        "tests-js/update-ui.test.mjs",
    }
    assert "}, 60_000)\n" in smoke.read_text(encoding="utf-8")
    assert "}, 15_000)" not in smoke.read_text(encoding="utf-8")
    probe_text = probe.read_text(encoding="utf-8")
    # Exactly the git-probe test gained the budget; the neighbours did not.
    assert probe_text.count(", 60_000)") == 1
    assert "  }\n}, 60_000)\n" in probe_text
    assert probe_text.count("\n})") == 2  # the two untouched tests
    assert _reconcile_js_test_timeouts(str(candidate)) == []
    rules = BrandingRules()
    smoke_text = smoke.read_text(encoding="utf-8")
    assert rules.transform_text(smoke_text) == smoke_text
    assert rules.transform_text(probe_text) == probe_text


def test_js_test_timeouts_reconcile_noops_on_fork_raised_probe(tmp_path):
    candidate = tmp_path / "candidate"
    js = candidate / "tests-js"
    js.mkdir(parents=True)
    probe = js / "update-ui.test.mjs"
    probe.write_text(
        "test.skipIf(process.platform === 'win32')('probe Git reaches the staged main', () => {\n"
        "  expect(() => sourceBranchProbe.prepareSourceBranchEnvironment(checkout, "
        "'0'.repeat(40), git, capturedEnv, launchEnv)).toThrow(/does not match expected/)\n"
        "  } finally {\n"
        "    fs.rmSync(root, { recursive: true, force: true })\n"
        "  }\n"
        "}, 60000)\n",
        encoding="utf-8",
    )
    assert _reconcile_js_test_timeouts(str(candidate)) == []
    assert "}, 60000)" in probe.read_text(encoding="utf-8")


def _packaged_payload_tree(tmp_path, brand="nastech"):
    candidate = tmp_path / "candidate"
    scripts = candidate / "apps" / "desktop" / "scripts"
    scripts.mkdir(parents=True)
    test = scripts / "packaged-payload.test.mjs"
    test.write_text(
        "write(path.join(prepared, '%s-agent', 'run_agent.py'), 'print(\"%s\")\\n')\n"
        "'missing file of 16 bytes: %s-agent/run_agent.py',\n" % (brand, brand, brand),
        encoding="utf-8",
    )
    return candidate, test


def test_packaged_payload_run_agent_bytes_tracks_branded_fixture(tmp_path):
    candidate, test = _packaged_payload_tree(tmp_path)
    changed = _reconcile_packaged_payload_run_agent_bytes(str(candidate))
    assert changed == ["apps/desktop/scripts/packaged-payload.test.mjs"]
    text = test.read_text(encoding="utf-8")
    assert "'missing file of 17 bytes: nastech-agent/run_agent.py'," in text
    assert "16 bytes" not in text
    # A branded tree is a fixed point: reruns and re-branding are both no-ops.
    assert _reconcile_packaged_payload_run_agent_bytes(str(candidate)) == []
    assert BrandingRules().transform_text(text) == text


def test_packaged_payload_run_agent_bytes_noop_when_already_aligned(tmp_path):
    candidate, test = _packaged_payload_tree(tmp_path)
    test.write_text(
        test.read_text(encoding="utf-8").replace("16 bytes", "17 bytes"),
        encoding="utf-8",
    )
    assert _reconcile_packaged_payload_run_agent_bytes(str(candidate)) == []
    assert "16 bytes" not in test.read_text(encoding="utf-8")


def test_packaged_payload_run_agent_bytes_noop_without_anchor(tmp_path):
    candidate, test = _packaged_payload_tree(tmp_path)
    test.write_text("// unrelated test\n", encoding="utf-8")
    assert _reconcile_packaged_payload_run_agent_bytes(str(candidate)) == []
    assert test.read_text(encoding="utf-8") == "// unrelated test\n"


def test_python_slow_runner_wait_budgets_doubles_each_probe(tmp_path):
    candidate = tmp_path / "candidate"
    files = {
        "tests/tui_gateway/test_compute_host.py": (
            "def _read_json_line(out: queue.Queue[dict], timeout: float = 2.0) -> dict:\n"
            "    return out.get(timeout=timeout)\n\n\n"
            "def test_compute_host_line_json_hello_and_shutdown():\n"
            "    proc.wait(timeout=2)\n"
        ),
        "tests/nastech_cli/test_cli_goal_parked_resume.py": (
            "def test_idle_hook(nastech_home):\n"
            "    mgr = goals.GoalManager(session_id='resume-idle')\n"
            '    mgr.wait_for_seconds(1, reason="cooldown")\n'
        ),
        "tests/nastech_cli/test_taskkill_identity_windows_live.py": (
            "def _cleanup(proc):\n"
            "    try:\n"
            "        proc.wait(timeout=10)\n\n\n"
            "class TestTerminatePidIdentityLive:\n"
            "    def test_matching_identity_kills_real_process(self):\n"
            "        proc = _spawn_sleeper()\n"
            "        try:\n"
            "            start = get_process_start_time(proc.pid)\n"
            "            assert proc.wait(timeout=15) is not None\n\n"
            "    def test_mismatched_identity(self):\n"
            "        victim.wait(timeout=30)\n\n"
            "    def test_dead_pid(self):\n"
            "        proc.wait(timeout=30)\n"
        ),
        "tests/scripts/desktop_update/test_desktop_update_windows_marker.py": (
            "    capture_output=True, text=True, timeout=60, check=True,\n"
            "    capture_output=True, text=True, timeout=60, check=True,\n\n\n"
            "def _run(home, *args, timeout: int = 120):\n"
            "    pass\n\n\n"
            "    capture_output=True, text=True, timeout=60, check=True,\n"
        ),
        "tests/scripts/desktop_update/test_desktop_update_windows_marker_lock.py": (
            "    subprocess.run(['x',\n"
            "                    '-Parent', str(script.pid), '-Seconds', '60'],\n"
            "                   capture_output=True, text=True, timeout=90, check=False)\n"
        ),
        "tests/scripts/desktop_update/test_desktop_update_windows_commit_outcome.py": (
            "def _handoff(tmp_path, *args, timeout: int = 150, prepare=None, **env):\n"
            "    pass\n\n\n"
            "def test_hanging():\n"
            "    _handoff(\n"
            "        tmp_path, '-NoGateway', '-ProbeTimeoutSeconds', '10', timeout=120, "
            "HANDOFF_HELP_HANG='1',\n"
            "    )\n"
        ),
    }
    for rel, text in files.items():
        path = candidate.joinpath(*rel.split("/"))
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    changed = _reconcile_python_slow_runner_wait_budgets(str(candidate))
    assert set(changed) == set(files)

    def read(rel):
        return candidate.joinpath(*rel.split("/")).read_text(encoding="utf-8")

    host = read("tests/tui_gateway/test_compute_host.py")
    assert "timeout: float = 15.0" in host and "proc.wait(timeout=15)" in host
    assert "timeout: float = 2.0" not in host
    goal = read("tests/nastech_cli/test_cli_goal_parked_resume.py")
    assert 'wait_for_seconds(3600, reason="cooldown")' in goal
    taskkill = read("tests/nastech_cli/test_taskkill_identity_windows_live.py")
    assert "proc.wait(timeout=20)" in taskkill
    assert "proc.wait(timeout=30) is not None" in taskkill
    assert taskkill.count("wait(timeout=60)") == 2
    assert "wait(timeout=10)" not in taskkill and "wait(timeout=15)" not in taskkill
    assert (
        "        proc = _spawn_sleeper()\n"
        "        # Give the real-time scan a beat with the fresh process object\n"
        "        # before fingerprinting and killing it (the same OS-beat pattern\n"
        "        # the dead-PID sibling test uses for process teardown).\n"
        "        time.sleep(1.0)  # health: allow HX013 -- real-time beat for the free runner\n"
        "        try:\n"
        "            start = get_process_start_time(proc.pid)\n"
    ) in taskkill
    assert taskkill.count("time.sleep(1.0)") == 1
    marker = read("tests/scripts/desktop_update/test_desktop_update_windows_marker.py")
    assert marker.count("timeout=180") == 3 and "timeout=60" not in marker
    assert "timeout: int = 240)" in marker and "timeout: int = 120)" not in marker
    lock = read("tests/scripts/desktop_update/test_desktop_update_windows_marker_lock.py")
    assert "'-Seconds', '120']" in lock and "'-Seconds', '60']" not in lock
    assert "text=True, timeout=180, check=False" in lock and "timeout=90" not in lock
    outcome = read("tests/scripts/desktop_update/test_desktop_update_windows_commit_outcome.py")
    assert "timeout: int = 300" in outcome
    assert "'-ProbeTimeoutSeconds', '10', timeout=240," in outcome and "timeout=120," not in outcome

    # Fixed point: nothing is rewritten twice, and every edited file is a brand
    # transform fixed point (the candidate audit requires it).
    assert _reconcile_python_slow_runner_wait_budgets(str(candidate)) == []
    rules = BrandingRules()
    for rel in files:
        text = read(rel)
        assert rules.transform_text(text) == text


def test_reconcile_fork_runner_linearity_budgets(tmp_path):
    """Widen the linearity ceilings the free 4-core runner cannot meet.

    Both target modules are byte-identical to upstream; the same four probes
    measured 2.0-2.3s on two independent fork CI runs against 1s/2s budgets.
    """
    root = tmp_path / "branded"
    files = {
        "tests/gateway/test_telegram_rich_messages.py": (
            "def test_rich_payload_is_linear_in_unclosed_backtick_runs():\n"
            "    started = time.perf_counter()\n"
            "    adapter._rich_message_payload(content)\n"
            "    assert time.perf_counter() - started < 1.0\n"
            "    adapter._rich_message_payload(content)\n"
            "    assert time.perf_counter() - started < 1.0\n"
        ),
        "tests/tools/test_approval_windows_hardline_scripts.py": (
            "def test_bare_cr_runs_scan_in_linear_time(command):\n"
            "    start = time.perf_counter()\n"
            "    assert not detect_hardline_command(command)[0]\n"
            "    assert time.perf_counter() - start < 2\n"
        ),
        "tests/tools/test_approval_windows.py": (
            "def test_repeated_launcher_words_scan_in_linear_time(self, command):\n"
            "    start = time.perf_counter()\n"
            "    assert not _is_dangerous(command)\n"
            "    assert time.perf_counter() - start < 2, command[:30]\n"
            "\n"
            "def test_quoted_collapse_tail_scans_in_linear_time(self, cmd):\n"
            "    start = time.perf_counter()\n"
            "    assert detect_hardline_command(cmd) == (False, None)\n"
            "    assert time.perf_counter() - start < 2, cmd[:30]\n"
        ),
    }
    for rel, text in files.items():
        path = root.joinpath(*rel.split("/"))
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    assert set(_reconcile_fork_runner_linearity_budgets(str(root))) == set(files)

    def read(rel):
        return root.joinpath(*rel.split("/")).read_text(encoding="utf-8")

    rich = read("tests/gateway/test_telegram_rich_messages.py")
    assert rich.count("assert time.perf_counter() - started < 6.0") == 2
    assert "< 1.0" not in rich
    hardline = read("tests/tools/test_approval_windows_hardline_scripts.py")
    assert "assert time.perf_counter() - start < 6\n" in hardline
    assert "< 2\n" not in hardline
    approval = read("tests/tools/test_approval_windows.py")
    assert "assert time.perf_counter() - start < 6, command[:30]" in approval
    assert "assert time.perf_counter() - start < 6, cmd[:30]" in approval
    assert "< 2," not in approval

    # Fixed point, including the brand transform the candidate audit enforces.
    assert _reconcile_fork_runner_linearity_budgets(str(root)) == []
    rules = BrandingRules()
    for rel in files:
        text = read(rel)
        assert rules.transform_text(text) == text


def test_reconcile_fork_runner_linearity_budgets_leaves_other_timers(tmp_path):
    """Only the named linearity ceilings move; an unrelated timer is untouched."""
    root = tmp_path / "branded"
    path = root / "tests" / "tools" / "test_approval_windows.py"
    path.parent.mkdir(parents=True)
    path.write_text(
        "assert time.perf_counter() - start < 2, command[:30]\n"
        "assert time.perf_counter() - elapsed < 2, 'unrelated'\n",
        encoding="utf-8",
    )

    assert _reconcile_fork_runner_linearity_budgets(str(root)) == [
        "tests/tools/test_approval_windows.py"
    ]
    assert path.read_text(encoding="utf-8") == (
        "assert time.perf_counter() - start < 6, command[:30]\n"
        "assert time.perf_counter() - elapsed < 2, 'unrelated'\n"
    )


def test_reconcile_fork_runner_linearity_budgets_registered_in_reconcile_tree(tmp_path):
    """reconcile_tree must dispatch it or the next branded PR re-publishes the red."""
    root = tmp_path / "branded"
    path = root / "tests" / "tools" / "test_approval_windows_hardline_scripts.py"
    path.parent.mkdir(parents=True)
    path.write_text(
        "def test_bare_cr_runs_scan_in_linear_time(command):\n"
        "    assert time.perf_counter() - start < 2\n",
        encoding="utf-8",
    )
    result = reconcile_tree(str(root))
    assert "tests/tools/test_approval_windows_hardline_scripts.py" in result.fixed


def test_windows_boot_lifecycle_accepts_already_gone_taskkill(tmp_path):
    candidate = tmp_path / "candidate"
    path = candidate / "tests" / "e2e" / "core" / "windows" / "test_boot_lifecycle.py"
    path.parent.mkdir(parents=True)
    path.write_text(
        "import subprocess\n\n\n"
        "def pump() -> None:\n"
        "    return None\n\n\n"
        "def test_serve_tree_kill_leaves_no_orphans_and_reboots(tmp_path: Path) -> None:\n"
        "    for _ in range(1):\n"
        "        if True:\n"
        "            killed = taskkill_tree(first.pid)\n"
        "            assert killed.returncode == 0, killed.stderr\n",
        encoding="utf-8",
    )
    assert _reconcile_windows_boot_lifecycle_race(str(candidate)) is True
    text = path.read_text(encoding="utf-8")
    assert "def _kill_raced_its_target(" in text
    assert "killed.returncode == 0 or _kill_raced_its_target(killed)" in text
    assert _reconcile_windows_boot_lifecycle_race(str(candidate)) is False


_WINDOWS_SUSPEND_TEST_TEXT = (
    "import time\n"
    "\n\n"
    "def _wait(predicate, timeout=10):\n"
    "    deadline = time.monotonic() + timeout\n"
    "    while time.monotonic() < deadline:\n"
    "        if predicate():\n"
    "            return True\n"
    "        time.sleep(.03)\n"
    "    return bool(predicate())\n"
    "\n\n"
    "def test_failed_setup_never_runs_child_and_releases_handles(tmp_path, monkeypatch):\n"
    "    marker = tmp_path / 'child executed'\n"
    "\n"
    "    def assign(job, proc):\n"
    "        children.append(proc)\n"
    "        assert psutil.Process(proc.pid).status() == psutil.STATUS_STOPPED\n"
    "        assert not marker.exists()\n"
    "        real_assign(job, proc)\n"
)


def _windows_suspend_candidate(tmp_path, *, text=None):
    """A candidate carrying the upstream-owned Windows test the rule patches."""
    candidate = tmp_path / "candidate"
    path = candidate / _WINDOWS_SUSPEND_TEST_REL
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(_WINDOWS_SUSPEND_TEST_TEXT if text is None else text, encoding="utf-8")
    return candidate, path


def test_windows_suspend_observation_polls_for_the_suspended_child(tmp_path):
    candidate, path = _windows_suspend_candidate(tmp_path)

    assert _reconcile_windows_suspend_observation(str(candidate)) is True

    text = path.read_text(encoding="utf-8")
    assert _WINDOWS_SUSPEND_ONE_SHOT not in text
    assert "assert _wait(\n" in text
    assert "child never observed suspended" in text
    # The same claim, just given the kernel time to make it observable.
    assert text.count("psutil.STATUS_STOPPED") == 1
    assert "lambda: psutil.Process(proc.pid).status() == psutil.STATUS_STOPPED," in text
    # The product guard under it stays upstream's, untouched.
    assert "        assert not marker.exists()\n" in text
    compile(text, path.name, "exec")


def test_windows_suspend_observation_leaves_upstreams_own_poll_alone(tmp_path):
    """Upstream now waits for the suspended state itself; do not layer another poll."""
    text = _WINDOWS_SUSPEND_TEST_TEXT.replace(
        "        assert psutil.Process(proc.pid).status() == psutil.STATUS_STOPPED\n",
        "        child = psutil.Process(proc.pid)\n"
        "        wait_until(lambda: child.status() == psutil.STATUS_STOPPED, timeout=10,\n"
        "                   what='the CREATE_SUSPENDED child to settle in its suspend wait')\n",
    )
    candidate, path = _windows_suspend_candidate(tmp_path, text=text)

    assert _reconcile_windows_suspend_observation(str(candidate)) is False
    assert path.read_text(encoding="utf-8") == text


def test_windows_suspend_observation_bounds_the_poll_it_adds(tmp_path):
    """A timeout is what separates a poll from a hang, so pin that it is passed."""
    candidate, path = _windows_suspend_candidate(tmp_path)
    assert _reconcile_windows_suspend_observation(str(candidate)) is True
    text = path.read_text(encoding="utf-8")
    assert f"timeout={_WINDOWS_SUSPEND_BUDGET_S},\n" in text
    assert "while True" not in text


def test_windows_suspend_observation_adds_no_wall_clock_sleep():
    """The fork's HX013 ratchet: a test waits on a condition, never on the clock.

    ``_WINDOWS_SUSPEND_WAIT`` is text the fork receives as its own source, so the fork
    measures it in its next PR: a new literal sleep is a blocking finding there, and a
    slower race here.  The 88-char bound is ruff's default; the fork does not select
    E501, but injected source should still read like its neighbours.
    """
    assert "time.sleep" not in _WINDOWS_SUSPEND_WAIT
    assert f"timeout={_WINDOWS_SUSPEND_BUDGET_S}," in _WINDOWS_SUSPEND_WAIT
    assert all(len(line) <= 88 for line in _WINDOWS_SUSPEND_WAIT.splitlines())


def test_windows_suspend_observation_is_a_fixed_point(tmp_path):
    candidate, path = _windows_suspend_candidate(tmp_path)
    assert _reconcile_windows_suspend_observation(str(candidate)) is True
    once = path.read_text(encoding="utf-8")
    assert _reconcile_windows_suspend_observation(str(candidate)) is False
    assert path.read_text(encoding="utf-8") == once


def test_windows_suspend_observation_raises_when_the_assert_is_reworded(tmp_path):
    """A moved anchor stops the sync; it does not ship the racy one-shot read."""
    text = _WINDOWS_SUSPEND_TEST_TEXT.replace(
        _WINDOWS_SUSPEND_ONE_SHOT,
        '        assert str(psutil.Process(proc.pid).status()) == "stopped"\n',
    )
    candidate, path = _windows_suspend_candidate(tmp_path, text=text)

    with pytest.raises(WindowsSuspendObservationError) as excinfo:
        _reconcile_windows_suspend_observation(str(candidate))

    message = str(excinfo.value)
    assert _WINDOWS_SUSPEND_TEST_REL in message
    assert "_WINDOWS_SUSPEND_ONE_SHOT" in message
    assert "Windows-only tests (arm64)" in message
    assert _WINDOWS_SUSPEND_ONE_SHOT not in path.read_text(encoding="utf-8")


def test_windows_suspend_observation_requires_the_wait_helper_it_calls(tmp_path):
    """Injecting a ``_wait`` call into a file without that helper is a NameError."""
    text = _WINDOWS_SUSPEND_TEST_TEXT.replace(
        "def _wait(predicate, timeout=10):\n", "def _settled(predicate, timeout=10):\n"
    )
    candidate, _ = _windows_suspend_candidate(tmp_path, text=text)

    with pytest.raises(WindowsSuspendObservationError) as excinfo:
        _reconcile_windows_suspend_observation(str(candidate))
    assert "_wait" in str(excinfo.value)


def test_windows_suspend_observation_stands_down_when_upstream_drops_the_test(tmp_path):
    """Upstream deleting the test says nothing about the race, so it is not a red gate."""
    candidate, path = _windows_suspend_candidate(tmp_path, text="import psutil\n")
    assert _reconcile_windows_suspend_observation(str(candidate)) is False
    assert path.read_text(encoding="utf-8") == "import psutil\n"


def test_windows_suspend_observation_absent_file_is_a_no_op(tmp_path):
    candidate = tmp_path / "candidate"
    candidate.mkdir()
    assert _reconcile_windows_suspend_observation(str(candidate)) is False


def test_windows_suspend_observation_registered_in_reconcile_tree(tmp_path):
    """``reconcile_tree`` must dispatch the rule, or the fork never receives it."""
    candidate, path = _windows_suspend_candidate(tmp_path)
    result = reconcile_tree(str(candidate))
    assert _WINDOWS_SUSPEND_TEST_REL in result.fixed
    assert "child never observed suspended" in path.read_text(encoding="utf-8")


_FIFO_COMPACTION_TEST_TEXT = (
    "import json\n"
    "\n"
    "\n"
    "class CompactingModel:\n"
    "\n"
    "    def do_POST(self):\n"
    "        body = json.loads(self.rfile.read(int(self.headers['Content-Length'])))\n"
    "        messages = body.get('messages', [])\n"
    "        wire = json.dumps(messages)\n"
    "        if body.get('model') == 'original' and len(wire) > 50000:\n"
    "            return self._send(400, b'', 'application/json')\n"
    "\n"
    "\n"
    "def test_followers_survive_compression(tmp_path):\n"
    "    assert FOLLOWERS == ('FOLLOWER_1',)\n"
    "    (home / 'config.yaml').write_text(json.dumps({\n"
    "        'compression': {'protect_first_n': 1, 'protect_last_n': 2, "
    "'threshold_tokens': 12000,\n"
    "                        'threshold': 0.5, 'in_place': False},\n"
    "    }))\n"
)


def _fifo_compaction_candidate(tmp_path, *, text=None):
    """A candidate carrying the upstream-owned compression journey test."""
    candidate = tmp_path / "candidate"
    path = candidate / _FIFO_COMPACTION_TEST_REL
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(_FIFO_COMPACTION_TEST_TEXT if text is None else text, encoding="utf-8")
    return candidate, path


def test_fifo_compaction_margin_moves_both_triggers_together(tmp_path):
    """The overflow cliff and the product threshold must leave the retained tail behind.

    The test's fake model 400s an ``original`` request once the wire passes its cliff, and
    the compaction that follows keeps the most recent turns verbatim.  The journey's last
    assertion expects ``PRESSURE_1`` to exist only inside the summary, which is true only
    while compaction fires late enough that the retained tail cannot reach back to it.
    """
    candidate, path = _fifo_compaction_candidate(tmp_path)

    assert _reconcile_fifo_compaction_trigger_margin(str(candidate)) is True

    text = path.read_text(encoding="utf-8")
    assert "and len(wire) > 90000:" in text
    assert "'threshold_tokens': 24000," in text
    assert "and len(wire) > 50000:" not in text
    assert "'threshold_tokens': 12000," not in text
    compile(text, path.name, "exec")


def test_fifo_compaction_margin_leaves_every_other_byte_alone(tmp_path):
    candidate, path = _fifo_compaction_candidate(tmp_path)
    assert _reconcile_fifo_compaction_trigger_margin(str(candidate)) is True

    text = path.read_text(encoding="utf-8")
    assert text != _FIFO_COMPACTION_TEST_TEXT
    for before, after in _FIFO_COMPACTION_EDITS:
        text = text.replace(after, before, 1)
    assert text == _FIFO_COMPACTION_TEST_TEXT


def test_fifo_compaction_margin_is_a_fixed_point(tmp_path):
    candidate, path = _fifo_compaction_candidate(tmp_path)
    assert _reconcile_fifo_compaction_trigger_margin(str(candidate)) is True
    once = path.read_text(encoding="utf-8")
    assert _reconcile_fifo_compaction_trigger_margin(str(candidate)) is False
    assert path.read_text(encoding="utf-8") == once


def test_fifo_compaction_margin_finishes_a_half_applied_rewrite(tmp_path):
    """A tree that already carries one edit keeps it and receives the other."""
    text = _FIFO_COMPACTION_TEST_TEXT.replace(
        _FIFO_COMPACTION_EDITS[0][0], _FIFO_COMPACTION_EDITS[0][1], 1
    )
    candidate, path = _fifo_compaction_candidate(tmp_path, text=text)

    assert _reconcile_fifo_compaction_trigger_margin(str(candidate)) is True

    rewritten = path.read_text(encoding="utf-8")
    assert "and len(wire) > 90000:" in rewritten
    assert "'threshold_tokens': 24000," in rewritten
    assert rewritten.count("> 90000") == 1


def test_fifo_compaction_margin_raises_when_the_cliff_moves(tmp_path):
    """A moved cliff stops the sync instead of shipping the 1.6 KB margin."""
    text = _FIFO_COMPACTION_TEST_TEXT.replace("> 50000:", "> 50001:")
    candidate, path = _fifo_compaction_candidate(tmp_path, text=text)

    with pytest.raises(FifoCompactionTriggerMarginError) as excinfo:
        _reconcile_fifo_compaction_trigger_margin(str(candidate))

    message = str(excinfo.value)
    assert _FIFO_COMPACTION_TEST_REL in message
    assert "50000" in message
    assert path.read_text(encoding="utf-8") == text


def test_fifo_compaction_margin_raises_when_the_threshold_moves_alone(tmp_path):
    """Raising the cliff without the threshold leaves the product's own trigger at the cliff."""
    text = _FIFO_COMPACTION_TEST_TEXT.replace(
        "'threshold_tokens': 12000", "'threshold_tokens': 13000"
    )
    candidate, path = _fifo_compaction_candidate(tmp_path, text=text)

    with pytest.raises(FifoCompactionTriggerMarginError) as excinfo:
        _reconcile_fifo_compaction_trigger_margin(str(candidate))

    assert "threshold_tokens" in str(excinfo.value)
    assert path.read_text(encoding="utf-8") == text


def test_fifo_compaction_margin_stands_down_when_upstream_drops_the_journey(tmp_path):
    candidate, path = _fifo_compaction_candidate(tmp_path, text="import json\n")
    assert _reconcile_fifo_compaction_trigger_margin(str(candidate)) is False
    assert path.read_text(encoding="utf-8") == "import json\n"


def test_fifo_compaction_margin_absent_file_is_a_no_op(tmp_path):
    candidate = tmp_path / "candidate"
    candidate.mkdir()
    assert _reconcile_fifo_compaction_trigger_margin(str(candidate)) is False


def test_fifo_compaction_margin_registered_in_reconcile_tree(tmp_path):
    """``reconcile_tree`` must dispatch the rule, or the candidate keeps the 1.6 KB margin."""
    candidate, path = _fifo_compaction_candidate(tmp_path)
    result = reconcile_tree(str(candidate))
    assert _FIFO_COMPACTION_TEST_REL in result.fixed
    assert "and len(wire) > 90000:" in path.read_text(encoding="utf-8")


_TERMUX_TOOLCHAIN_TEXT = (
    "jobs:\n"
    "  termux-deb:\n"
    "    runs-on: ubuntu-24.04-arm\n"
    "    steps:\n"
    "      - uses: actions/checkout@f548e57e544e1ff5a4c46bf1e1b8685f8e4a348a # v7.0.1\n"
    "\n"
    "      - name: Set up the locked build toolchain\n"
    "        id: pm\n"
    "        uses: ./.github/actions/setup-pm\n"
    "        with:\n"
    "          toolchain: python\n"
    "          archive-inputs: true\n"
    "          cache-python: false\n"
    "\n"
    "      - name: Derive the channel from the tag\n"
    "        run: echo ok\n"
)


def _termux_toolchain_candidate(tmp_path, *, text=None):
    candidate = tmp_path / "candidate"
    path = candidate / _TERMUX_BUILD_TOOLCHAIN_REL
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(_TERMUX_TOOLCHAIN_TEXT if text is None else text, encoding="utf-8")
    return candidate, path


def test_termux_build_toolchain_installs_the_locked_node(tmp_path):
    """The TUI build runs bare ``node``; without the locked Node it is the runner's 22."""
    candidate, path = _termux_toolchain_candidate(tmp_path)

    assert _reconcile_termux_build_toolchain(str(candidate)) is True

    text = path.read_text(encoding="utf-8")
    assert "          toolchain: all\n" in text
    assert "          toolchain: python\n" not in text
    assert "cache-python: false\n" in text  # the rest of the block is untouched


def test_termux_build_toolchain_leaves_every_other_byte_alone(tmp_path):
    candidate, path = _termux_toolchain_candidate(tmp_path)
    assert _reconcile_termux_build_toolchain(str(candidate)) is True

    text = path.read_text(encoding="utf-8")
    restored = text.replace(_TERMUX_BUILD_TOOLCHAIN_AFTER, _TERMUX_BUILD_TOOLCHAIN_BEFORE, 1)
    assert restored == _TERMUX_TOOLCHAIN_TEXT


def test_termux_build_toolchain_is_a_fixed_point(tmp_path):
    candidate, path = _termux_toolchain_candidate(tmp_path)
    assert _reconcile_termux_build_toolchain(str(candidate)) is True
    once = path.read_text(encoding="utf-8")
    assert _reconcile_termux_build_toolchain(str(candidate)) is False
    assert path.read_text(encoding="utf-8") == once


def test_termux_build_toolchain_raises_when_the_step_moves(tmp_path):
    """A moved anchor stops the sync instead of shipping a build that cannot resolve Node."""
    text = _TERMUX_TOOLCHAIN_TEXT.replace(
        "          toolchain: python\n", "          toolchain: python3\n"
    )
    candidate, path = _termux_toolchain_candidate(tmp_path, text=text)

    with pytest.raises(TermuxBuildToolchainError) as excinfo:
        _reconcile_termux_build_toolchain(str(candidate))

    message = str(excinfo.value)
    assert _TERMUX_BUILD_TOOLCHAIN_REL in message
    assert "node 22.23.3" in message
    assert path.read_text(encoding="utf-8") == text


def test_termux_build_toolchain_stands_down_when_the_job_is_gone(tmp_path):
    bare = "jobs:\n  lint:\n    runs-on: ubuntu-latest\n"
    candidate, path = _termux_toolchain_candidate(tmp_path, text=bare)
    assert _reconcile_termux_build_toolchain(str(candidate)) is False
    assert path.read_text(encoding="utf-8") == bare


def test_termux_build_toolchain_absent_file_is_a_no_op(tmp_path):
    candidate = tmp_path / "candidate"
    candidate.mkdir()
    assert _reconcile_termux_build_toolchain(str(candidate)) is False


def test_termux_build_toolchain_registered_in_reconcile_tree():
    """``reconcile_tree`` must dispatch it; the real workflow carries other rules' anchors."""
    assert _reconcile_termux_build_toolchain.__name__ in _names_called_inside(
        updates, "reconcile_tree"
    )


_TERMUX_TUI_TEXT = (
    "import type { SetupStatusResponse } from './types'\n"
    "\n"
    "export function useSessionLifecycle(gw: Gateway, rpc: Rpc) {\n"
    "  const create = async () => {\n"
    "    try {\n"
    "        const setup = gw.isCanonical ? null : "
    "await rpc<SetupStatusResponse>('setup.status', {})\n"
    "      if (setup?.provider_configured === false) {\n"
    "        return null\n"
    "      }\n"
    "    } catch {\n"
    "      return null\n"
    "    }\n"
    "  }\n"
    "  const resume = async (id: string) => {\n"
    "      return (gw.isCanonical ? Promise.resolve(null) : "
    "rpc<SetupStatusResponse>('setup.status', {}))\n"
    "      .then(setup => setup)\n"
    "  }\n"
    "  return { create, resume }\n"
    "}\n"
)


def _termux_tui_candidate(tmp_path, *, text=None):
    candidate = tmp_path / "candidate"
    path = candidate / _TERMUX_TUI_SETUP_GATE_REL
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(_TERMUX_TUI_TEXT if text is None else text, encoding="utf-8")
    return candidate, path


def test_termux_tui_setup_gate_asks_every_transport(tmp_path):
    """A canonical TUI that skips ``setup.status`` creates a session with no model."""
    candidate, path = _termux_tui_candidate(tmp_path)

    assert _reconcile_termux_tui_setup_gate(str(candidate)) != []

    text = path.read_text(encoding="utf-8")
    for before, after in _TERMUX_TUI_SETUP_GATE_EDITS:
        assert before not in text
        assert after in text or after.strip() in text


def test_termux_tui_setup_gate_leaves_every_other_byte_alone(tmp_path):
    candidate, path = _termux_tui_candidate(tmp_path)
    assert _reconcile_termux_tui_setup_gate(str(candidate)) != []

    text = path.read_text(encoding="utf-8")
    for before, after in _TERMUX_TUI_SETUP_GATE_EDITS:
        text = text.replace(after, before, 1)
    assert text == _TERMUX_TUI_TEXT


def test_termux_tui_setup_gate_is_a_fixed_point(tmp_path):
    candidate, path = _termux_tui_candidate(tmp_path)
    assert _reconcile_termux_tui_setup_gate(str(candidate)) != []
    once = path.read_text(encoding="utf-8")
    assert _reconcile_termux_tui_setup_gate(str(candidate)) == []
    assert path.read_text(encoding="utf-8") == once


def test_termux_tui_setup_gate_raises_when_one_site_moves(tmp_path):
    """Half a gate is worse than none: a moved site stops the sync."""
    text = _TERMUX_TUI_TEXT.replace(
        "      return (gw.isCanonical ? Promise.resolve(null) : "
        "rpc<SetupStatusResponse>('setup.status', {}))\n",
        "      return lookupSetup()\n",
    )
    candidate, path = _termux_tui_candidate(tmp_path, text=text)

    with pytest.raises(TermuxTuiSetupGateError) as excinfo:
        _reconcile_termux_tui_setup_gate(str(candidate))

    assert _TERMUX_TUI_SETUP_GATE_REL in str(excinfo.value)
    assert "storage_unavailable" in str(excinfo.value)
    assert path.read_text(encoding="utf-8") == text


def test_termux_tui_resume_edit_stands_down_to_upstreams_route_design(tmp_path):
    """Upstream's shared-gateway redesign supersedes the fork's resume-path edit.

    The stored session's frozen policy carries its own route, so only a failed
    resume asks -- upstream's ``blankInstallSetupRequired.test.ts`` asserts the
    canonical transport resumes with no panel and a failing resume surfaces
    ``error: storage_unavailable``. The engine's second edit must not fire when
    that comment is upstream's current spelling, while the new-session gate
    still applies.
    """
    text = _TERMUX_TUI_TEXT.replace(
        "      return (gw.isCanonical ? Promise.resolve(null) : "
        "rpc<SetupStatusResponse>('setup.status', {}))\n",
        "      // The legacy transport builds the resumed agent from the profile's config. On the shared\n"
        "      // gateway the stored session's frozen policy carries its own route, so only a failed resume asks.\n"
        "      return (gw.isCanonical ? Promise.resolve(null) : "
        "rpc<SetupStatusResponse>('setup.status', {}))\n",
    )
    candidate, path = _termux_tui_candidate(tmp_path, text=text)

    # The resume site keeps upstream's canonical skip: the edit stands down,
    # while the new-session gate (whose after-form upstream has not adopted in
    # this shape) still applies.
    assert _reconcile_termux_tui_setup_gate(str(candidate)) != []
    text_now = path.read_text(encoding="utf-8")
    assert "only a failed resume asks" in text_now
    assert (
        "      return (gw.isCanonical ? Promise.resolve(null) : "
        "rpc<SetupStatusResponse>('setup.status', {}))\n"
    ) in text_now
    assert (
        "        const setup = await rpc<SetupStatusResponse>('setup.status', {})\n"
    ) in text_now

    # ... while the new-session gate on the same design still applies.
    text_both = _TERMUX_TUI_TEXT.replace(
        "        const setup = gw.isCanonical ? null : "
        "await rpc<SetupStatusResponse>('setup.status', {})\n",
        "        const setup = await rpc<SetupStatusResponse>('setup.status', {})\n",
    ).replace(
        "      return (gw.isCanonical ? Promise.resolve(null) : "
        "rpc<SetupStatusResponse>('setup.status', {}))\n",
        "      // The legacy transport builds the resumed agent from the profile's config. On the shared\n"
        "      // gateway the stored session's frozen policy carries its own route, so only a failed resume asks.\n"
        "      return (gw.isCanonical ? Promise.resolve(null) : "
        "rpc<SetupStatusResponse>('setup.status', {}))\n",
    )
    candidate2, path2 = _termux_tui_candidate(tmp_path, text=text_both)
    assert _reconcile_termux_tui_setup_gate(str(candidate2)) == []
    assert "only a failed resume asks" in path2.read_text(encoding="utf-8")


def test_termux_tui_setup_gate_raises_when_one_call_is_rewritten(tmp_path):
    """A half-applied gate is worse than none: it stops the sync."""
    text = _TERMUX_TUI_TEXT.replace(
        "        const setup = gw.isCanonical ? null : "
        "await rpc<SetupStatusResponse>('setup.status', {})\n",
        "        const setup = await lookupSetup()\n",
    )
    candidate, path = _termux_tui_candidate(tmp_path, text=text)
    assert "gw.isCanonical ? null" not in text
    assert "gw.isCanonical ? Promise.resolve(null)" in text
    with pytest.raises(TermuxTuiSetupGateError):
        _reconcile_termux_tui_setup_gate(str(candidate))


def test_termux_tui_setup_gate_stands_down_when_upstream_dropped_the_skip(tmp_path):
    """Neither guarded call left: upstream owns the gate again."""
    bare = (
        "export function useSessionLifecycle(gw: Gateway, rpc: Rpc) {\n"
        "  const setup = await rpc<SetupStatusResponse>('setup.status', {})\n"
        "  return setup\n"
        "}\n"
    )
    candidate, path = _termux_tui_candidate(tmp_path, text=bare)
    assert _reconcile_termux_tui_setup_gate(str(candidate)) == []
    assert path.read_text(encoding="utf-8") == bare


def test_termux_tui_setup_gate_absent_file_is_a_no_op(tmp_path):
    candidate = tmp_path / "candidate"
    candidate.mkdir()
    assert _reconcile_termux_tui_setup_gate(str(candidate)) == []


_CANONICAL_STUB_TEXT = (
    "  const request = vi.fn((method: string) => {\n"
    "    if (method === 'session.detach') {\n"
    "      return Promise.resolve({ detached: true })\n"
    "    }\n"
    "\n"
    "    throw new Error(`unexpected viewer operation: ${wire.method}`)\n"
    "  })\n"
)


def test_termux_tui_setup_gate_teaches_the_canonical_viewer_fakes(tmp_path):
    """The canonical suites' fake viewer rejects unknown operations; setup.status is now one."""
    candidate, path = _termux_tui_candidate(tmp_path)
    stub_rel = _TERMUX_TUI_SETUP_GATE_STUBS[0]
    stub = candidate / stub_rel
    stub.parent.mkdir(parents=True, exist_ok=True)
    stub.write_text(_CANONICAL_STUB_TEXT, encoding="utf-8")

    changed = _reconcile_termux_tui_setup_gate(str(candidate))
    # Every file the rule writes must be reported: one missing from result.fixed is an
    # unexplained rewrite, and the pipeline gate fails on exactly that (3 files, #162).
    assert sorted(changed) == sorted([_TERMUX_TUI_SETUP_GATE_REL, stub_rel])

    text = stub.read_text(encoding="utf-8")
    assert "wire.method === 'setup.status'" in text
    assert "provider_configured: true" in text
    assert _TERMUX_TUI_STUB_AFTER in text
    assert text.count(_TERMUX_TUI_STUB_BEFORE) == 1  # the throw still guards everything else
    assert _reconcile_termux_tui_setup_gate(str(candidate)) == []
    assert stub.read_text(encoding="utf-8") == text


def test_termux_tui_setup_gate_raises_when_a_viewer_stub_moves(tmp_path):
    candidate, _ = _termux_tui_candidate(tmp_path)
    stub = candidate / _TERMUX_TUI_SETUP_GATE_STUBS[1]
    stub.parent.mkdir(parents=True, exist_ok=True)
    moved = _CANONICAL_STUB_TEXT.replace("unexpected viewer operation", "unknown viewer operation")
    stub.write_text(moved, encoding="utf-8")

    with pytest.raises(TermuxTuiSetupGateError) as excinfo:
        _reconcile_termux_tui_setup_gate(str(candidate))

    assert _TERMUX_TUI_SETUP_GATE_STUBS[1] in str(excinfo.value)
    assert stub.read_text(encoding="utf-8") == moved


#: The two resume-path fakes exactly as upstream writes them -- ``inkResumeSnapshotFence`` hands
#: the lifecycle a bare ``vi.fn()`` and ``resumeEpochRenderer`` queues every viewer call into a
#: ledger it resolves by hand.  Both are copied from the upstream file's own bytes, because the
#: proof these tests are worth is that the rule fires on what upstream actually says.
_TERMUX_TUI_FENCE_TEXT = (
    "  function Harness() {\n"
    "    lifecycle = useSessionLifecycle({ colsRef: { current: 80 }, "
    "composerActions: { setComposerTokens: vi.fn() }, gw, rpc: vi.fn(),\n"
    "      scrollRef: { current: null }, panel: vi.fn(), sys: vi.fn() } as any)\n"
    "    return <Text>session</Text>\n"
    "  }\n"
)
_TERMUX_TUI_LEDGER_TEXT = (
    "  const pending: Array<{ method: string; params: any; resolve: (value: any) => void }> = []\n"
    "\n"
    "  const request = vi.fn((method: string, params: any) =>\n"
    "    new Promise(resolve => pending.push({ method, params, resolve })))\n"
    "\n"
    "  lifecycle.resumeById('a')\n"
    "  await vi.waitFor(() => expect(pending).toHaveLength(1))\n"
    "  pending.shift()!.resolve(result('a', 'sub-a'))\n"
)


def _termux_tui_resume_candidate(tmp_path, *, skip=()):
    """A gated lifecycle plus the two resume-path fakes, minus any path named in ``skip``."""
    candidate, _ = _termux_tui_candidate(tmp_path)
    for rel, _, _ in _TERMUX_TUI_GATE_FAKE_EDITS:
        if rel in skip:
            continue
        path = candidate / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        text = _TERMUX_TUI_FENCE_TEXT if "SnapshotFence" in rel else _TERMUX_TUI_LEDGER_TEXT
        path.write_text(text, encoding="utf-8")
    return candidate


def test_termux_tui_setup_gate_teaches_the_resume_path_fakes(tmp_path):
    """The gate opens on the canonical resume, so both fakes have to answer ``setup.status``."""
    candidate = _termux_tui_resume_candidate(tmp_path)
    fence_rel, fence_before, fence_after = _TERMUX_TUI_GATE_FAKE_EDITS[0]
    ledger_rel, ledger_before, ledger_after = _TERMUX_TUI_GATE_FAKE_EDITS[1]

    changed = _reconcile_termux_tui_setup_gate(str(candidate))
    assert sorted(changed) == sorted([_TERMUX_TUI_SETUP_GATE_REL, fence_rel, ledger_rel])

    fence = (candidate / fence_rel).read_text(encoding="utf-8")
    ledger = (candidate / ledger_rel).read_text(encoding="utf-8")
    for before, after, text in (
        (fence_before, fence_after, fence),
        (ledger_before, ledger_after, ledger),
    ):
        assert before not in text
        assert after in text

    # A second pass changes nothing: the marker is the after-image itself.
    assert _reconcile_termux_tui_setup_gate(str(candidate)) == []
    assert (candidate / fence_rel).read_text(encoding="utf-8") == fence
    assert (candidate / ledger_rel).read_text(encoding="utf-8") == ledger


def test_termux_tui_setup_gate_resume_edits_leave_every_other_byte_alone(tmp_path):
    candidate = _termux_tui_resume_candidate(tmp_path)

    assert _reconcile_termux_tui_setup_gate(str(candidate)) != []

    for rel, before, after in _TERMUX_TUI_GATE_FAKE_EDITS:
        pre = _TERMUX_TUI_FENCE_TEXT if "SnapshotFence" in rel else _TERMUX_TUI_LEDGER_TEXT
        assert (candidate / rel).read_text(encoding="utf-8") == pre.replace(before, after, 1)


def test_termux_tui_setup_gate_ledger_answers_setup_without_a_queue_slot(tmp_path):
    """The ledger is how that file proves detach ordering; the setup reply must not enter it."""
    candidate = _termux_tui_resume_candidate(tmp_path)

    assert _reconcile_termux_tui_setup_gate(str(candidate)) != []

    text = (candidate / _TERMUX_TUI_GATE_FAKE_EDITS[1][0]).read_text(encoding="utf-8")
    assert text.count("pending.push(") == 1  # one ledger, and only ever for a session RPC
    assert text.index("'setup.status'") < text.index("pending.push(")
    assert "return Promise.resolve({ provider_configured: true })" in text
    assert text.count("toHaveLength(1)") == 1  # the resume count the test asserts is unchanged
    assert text.startswith("  const pending: Array<")  # the ledger's own shape is untouched


def test_termux_tui_setup_gate_fence_fake_still_answers_like_a_viewer(tmp_path):
    """The bare ``vi.fn()`` becomes an answering one, so ``.mock`` and the gate's read both hold."""
    candidate = _termux_tui_resume_candidate(tmp_path)

    assert _reconcile_termux_tui_setup_gate(str(candidate)) != []

    text = (candidate / _TERMUX_TUI_GATE_FAKE_EDITS[0][0]).read_text(encoding="utf-8")
    assert "rpc: vi.fn(async () => ({ provider_configured: true }))," in text
    assert "rpc: vi.fn()," not in text
    assert "provider_configured: false" not in text  # the fake must not trip the Setup Required arm
    assert "scrollRef: { current: null }, panel: vi.fn(), sys: vi.fn() } as any)" in text


def test_termux_tui_setup_gate_raises_when_a_resume_fake_moves(tmp_path):
    candidate = _termux_tui_resume_candidate(tmp_path)
    fence_rel = _TERMUX_TUI_GATE_FAKE_EDITS[0][0]
    path = candidate / fence_rel
    drift = _TERMUX_TUI_FENCE_TEXT.replace(", gw, rpc: vi.fn(),", ", gw, rpc: viewer,")
    path.write_text(drift, encoding="utf-8")

    with pytest.raises(TermuxTuiSetupGateError) as excinfo:
        _reconcile_termux_tui_setup_gate(str(candidate))

    assert fence_rel in str(excinfo.value)
    assert "885f30b6" in str(excinfo.value)  # the run that showed what this miss costs
    assert path.read_text(encoding="utf-8") == drift


@pytest.mark.parametrize(
    "missing", [fake_rel for fake_rel, _, _ in _TERMUX_TUI_GATE_FAKE_EDITS]
)
def test_termux_tui_setup_gate_still_gates_when_one_resume_fake_is_gone(tmp_path, missing):
    """Upstream owns these files: if it deletes one, the gate and the other fake still move."""
    candidate = _termux_tui_resume_candidate(tmp_path, skip=(missing,))

    changed = _reconcile_termux_tui_setup_gate(str(candidate))

    assert missing not in changed
    assert _TERMUX_TUI_SETUP_GATE_REL in changed
    assert not (candidate / missing).exists()


def test_termux_tui_setup_gate_registered_in_reconcile_tree():
    assert _reconcile_termux_tui_setup_gate.__name__ in _names_called_inside(
        updates, "reconcile_tree"
    )


_CANARY_WORKFLOW_TEXT = (
    "on:\n"
    "  workflow_dispatch:\n"
    "    inputs:\n"
    "      tag:\n"
    "        type: string\n"
    "      upload_release:\n"
    "        description: 'Upload artifacts to the R2 release bucket (staging + feeds)'\n"
    "        required: false\n"
    "        type: boolean\n"
    "        default: false\n"
    "\n"
    "permissions:\n"
    "  contents: write\n"
)
_CANARY_RELEASE_TEXT = (
    "def dispatch(tag, canary):\n"
    '    workflow = "stable-release.yml"\n'
    '    cmd = ["gh", "workflow", "run", workflow, "--ref", "main", "-f", f"tag={tag}"]\n'
    '    if gh_repo:\n'
    '        cmd += ["--repo", gh_repo]\n'
    "    return cmd\n"
)


def _canary_candidate(tmp_path, *, workflow=None, release_py=None):
    candidate = tmp_path / "candidate"
    wf = candidate / ".github/workflows/desktop-bundled-release.yml"
    rp = candidate / "scripts/release.py"
    wf.parent.mkdir(parents=True, exist_ok=True)
    rp.parent.mkdir(parents=True, exist_ok=True)
    wf.write_text(_CANARY_WORKFLOW_TEXT if workflow is None else workflow, encoding="utf-8")
    rp.write_text(_CANARY_RELEASE_TEXT if release_py is None else release_py, encoding="utf-8")
    return candidate, wf, rp


def test_canary_unsigned_dispatch_exposes_skip_signed_and_passes_it(tmp_path):
    """A dispatched unsigned fork must be able to say so, or it stops at the credential gates."""
    candidate, wf, rp = _canary_candidate(tmp_path)

    changed = _reconcile_canary_unsigned_dispatch(str(candidate))

    assert sorted(changed) == [
        ".github/workflows/desktop-bundled-release.yml",
        "scripts/release.py",
    ]
    assert _CANARY_DISPATCH_INPUT_AFTER.strip() in wf.read_text(encoding="utf-8")
    assert _CANARY_RELEASE_PY_AFTER.strip() in rp.read_text(encoding="utf-8")


def test_canary_unsigned_dispatch_leaves_every_other_byte_alone(tmp_path):
    candidate, wf, rp = _canary_candidate(tmp_path)
    _reconcile_canary_unsigned_dispatch(str(candidate))
    assert wf.read_text(encoding="utf-8").replace(
        _CANARY_DISPATCH_INPUT_AFTER, _CANARY_DISPATCH_INPUT_BEFORE, 1
    ) == _CANARY_WORKFLOW_TEXT
    assert rp.read_text(encoding="utf-8").replace(
        _CANARY_RELEASE_PY_AFTER, _CANARY_RELEASE_PY_BEFORE, 1
    ) == _CANARY_RELEASE_TEXT


def test_canary_unsigned_dispatch_is_a_fixed_point(tmp_path):
    candidate, wf, rp = _canary_candidate(tmp_path)
    assert _reconcile_canary_unsigned_dispatch(str(candidate)) != []
    once = (wf.read_text(encoding="utf-8"), rp.read_text(encoding="utf-8"))
    assert _reconcile_canary_unsigned_dispatch(str(candidate)) == []
    assert (wf.read_text(encoding="utf-8"), rp.read_text(encoding="utf-8")) == once


def test_canary_unsigned_dispatch_raises_when_the_dispatch_moves(tmp_path):
    text = _CANARY_RELEASE_TEXT.replace('workflow = "stable-release.yml"', 'workflow = "stable-release.yaml"')
    candidate, wf, rp = _canary_candidate(tmp_path, release_py=text)

    with pytest.raises(CanaryUnsignedDispatchError) as excinfo:
        _reconcile_canary_unsigned_dispatch(str(candidate))

    assert "release.py" in str(excinfo.value)
    assert "CSC_LINK" in str(excinfo.value) or "AZURE_SIGN" in str(excinfo.value)
    assert rp.read_text(encoding="utf-8") == text


def test_canary_unsigned_dispatch_absent_files_are_a_no_op(tmp_path):
    candidate = tmp_path / "candidate"
    candidate.mkdir()
    assert _reconcile_canary_unsigned_dispatch(str(candidate)) == []


_CANARY_PIN_TEXT = (
    "    assert dispatch == [\n"
    '        "gh", "workflow", "run", "stable-release.yml", "--ref", "main",\n'
    '        "-f", f"tag={tag}", "--repo", "fixture/release",\n'
    "    ]\n"
)


def test_canary_unsigned_dispatch_aligns_the_test_that_pins_the_argv(tmp_path):
    """The canary test asserts the exact argv; the flag and its pin move together."""
    candidate, _, _ = _canary_candidate(tmp_path)
    pin = candidate / _CANARY_DISPATCH_TEST_REL
    pin.parent.mkdir(parents=True, exist_ok=True)
    pin.write_text(_CANARY_PIN_TEXT, encoding="utf-8")

    changed = _reconcile_canary_unsigned_dispatch(str(candidate))

    assert sorted(changed) == [
        ".github/workflows/desktop-bundled-release.yml",
        "scripts/release.py",
        _CANARY_DISPATCH_TEST_REL,
    ]
    text = pin.read_text(encoding="utf-8")
    assert '"-f", "skip-signed=true",' in text
    assert _CANARY_DISPATCH_TEST_AFTER in text
    assert _CANARY_DISPATCH_TEST_BEFORE not in text
    assert _reconcile_canary_unsigned_dispatch(str(candidate)) == []


def test_canary_unsigned_dispatch_raises_when_the_pin_moves(tmp_path):
    candidate, _, _ = _canary_candidate(tmp_path)
    pin = candidate / _CANARY_DISPATCH_TEST_REL
    pin.parent.mkdir(parents=True, exist_ok=True)
    moved = _CANARY_PIN_TEXT.replace("stable-release.yml", "stable-release.yaml")
    pin.write_text(moved, encoding="utf-8")

    with pytest.raises(CanaryUnsignedDispatchError) as excinfo:
        _reconcile_canary_unsigned_dispatch(str(candidate))

    assert _CANARY_DISPATCH_TEST_REL in str(excinfo.value)
    assert pin.read_text(encoding="utf-8") == moved


def test_canary_unsigned_dispatch_registered_in_reconcile_tree():
    assert _reconcile_canary_unsigned_dispatch.__name__ in _names_called_inside(
        updates, "reconcile_tree"
    )


def test_windows_real_git_locate_picks_every_git_for_windows_layout(tmp_path):
    """The trampoline swap must not depend on ``libexec\\git-core\\git.exe``.

    Git for Windows 2.56 (the windows-latest image) no longer ships that copy,
    so the old one-path-per-arch candidate list returned ``None`` on a healthy
    install and every Windows update degraded to the ZIP path.  The patched
    locator enumerates every layout Git for Windows has shipped and lets the
    fork-bomb probe pick the real binary.
    """
    candidate = tmp_path / "candidate"
    path = candidate / "nastech_cli" / "update_cmd_git.py"
    path.parent.mkdir(parents=True)
    path.write_text(
        "from contextlib import suppress\n"
        "from pathlib import Path\n\n\n"
        "def _locate_real_git() -> Optional[Path]:\n"
        "    candidates = [\n"
        '        Path(base) / "Git" / arch / "libexec" / "git-core" / "git.exe"\n'
        '        for base in (r"C:\\Program Files", r"C:\\Program Files (x86)")\n'
        '        for arch in ("clangarm64", "mingw64", "mingw32")\n'
        "    ] + _portable_git_candidates()\n"
        "    return next(c for c in candidates)\n",
        encoding="utf-8",
    )

    assert _reconcile_windows_real_git_locate(str(candidate)) is True
    text = path.read_text(encoding="utf-8")
    # Every layout the patch enumerates, not just the dropped legacy one.
    for pattern in (
        '"bin/git.exe"',
        '"cmd/git.exe"',
        '"*/bin/git.exe"',
        '"*/libexec/git-core/git.exe"',
    ):
        assert pattern in text, pattern
    assert "git_root.glob(pattern)" in text
    # The legacy one-path-per-arch list is gone: no dependency on that exact path.
    assert 'for arch in ("clangarm64", "mingw64", "mingw32")' not in text
    # Idempotent (fixed point) and brand-clean for the first-party audit.
    assert _reconcile_windows_real_git_locate(str(candidate)) is False
    assert BrandingRules().transform_text(text) == text


def test_windows_real_git_locate_noop_without_the_file_and_raises_on_shape_move(tmp_path):
    candidate = tmp_path / "candidate"
    # No upstream counterpart at all: a silent no-op, never an error.
    assert _reconcile_windows_real_git_locate(str(candidate)) is False

    # File exists but carries neither the legacy list nor the patched block:
    # upstream reformatted it, so fail loudly at sync time (a ValueError, which
    # conformance catches) rather than shipping an unpatched locator.
    path = candidate / "nastech_cli" / "update_cmd_git.py"
    path.parent.mkdir(parents=True)
    path.write_text(
        "def _locate_real_git():\n"
        "    return _candidates_from_unknown_shape()\n",
        encoding="utf-8",
    )
    with pytest.raises(WindowsRealGitLocateError) as excinfo:
        _reconcile_windows_real_git_locate(str(candidate))
    # Must be a ValueError so hundredways.conformance reports it, not crashes.
    assert isinstance(excinfo.value, ValueError)
    assert "update_cmd_git.py" in str(excinfo.value)


def test_sync_wait_budgets_widen_the_four_new_probes(tmp_path):
    """Widen the four 7bda2a33 probes that assume an idle host, once each."""
    candidate = tmp_path / "candidate"

    def write(rel: str, text: str) -> None:
        path = candidate / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    write(
        "tests/agent/test_run_agent.py",
        "class TestRunConversation:\n"
        "    def test_redirect_from_input_thread_cancels_live_model_request(self, agent):\n"
        "        def _fake_api_call(_api_kwargs):\n"
        "                deadline = time.time() + 2\n"
        "            return final\n"
        "            assert entered.wait(timeout=2)\n"
        "            worker.join(timeout=5)\n",
    )
    write(
        "tests/test_session_daemon_reaper.py",
        "def test_session_teardown_terminates_daemons_under_the_session_basetemp_only(tmp_path):\n"
        "        wait_until(lambda: x <= y,\n"
        "            [basetemp, elsewhere])), timeout=10, what='both detached children started')\n",
    )
    write(
        "tests/gateway/fixtures/local_recovery_probe.py",
        "async def rpc(ws, method, **params):\n"
        "    async with asyncio.timeout(20):\n",
    )
    write(
        "tests/nastech_cli/test_gateway_chat_native.py",
        "        result = tmux(\"new-session\", text=True, timeout=10, check=False)\n"
        "    def until(text, timeout=45):\n",
    )

    changed = _reconcile_sync_wait_budgets(str(candidate))
    assert changed == [
        "tests/agent/test_run_agent.py",
        "tests/test_session_daemon_reaper.py",
        "tests/gateway/fixtures/local_recovery_probe.py",
        "tests/nastech_cli/test_gateway_chat_native.py",
    ]
    # Each bounded poll grows to the fork's standard-runner budget; the red is
    # the timeout, so a genuine regression still fails loudly.
    assert "assert entered.wait(timeout=15)" in (candidate / "tests/agent/test_run_agent.py").read_text(encoding="utf-8")
    assert "worker.join(timeout=30)" in (candidate / "tests/agent/test_run_agent.py").read_text(encoding="utf-8")
    assert "timeout=30, what='both detached children started'" in (candidate / "tests/test_session_daemon_reaper.py").read_text(encoding="utf-8")
    assert "async with asyncio.timeout(60)" in (candidate / "tests/gateway/fixtures/local_recovery_probe.py").read_text(encoding="utf-8")
    assert "def until(text, timeout=90)" in (candidate / "tests/nastech_cli/test_gateway_chat_native.py").read_text(encoding="utf-8")
    # Fixed point: a second pass rewrites nothing.
    assert _reconcile_sync_wait_budgets(str(candidate)) == []
    # Brand-clean for the first-party audit on every edited file.
    rules = BrandingRules()
    for rel in changed:
        assert rules.transform_text((candidate / rel).read_text(encoding="utf-8")) == (candidate / rel).read_text(encoding="utf-8")


def test_windows_git_locate_and_sync_wait_budgets_run_from_reconcile_tree(tmp_path):
    """A new reconcile only runs if ``reconcile_tree`` dispatches it."""
    root = tmp_path / "candidate"
    path = root / "nastech_cli" / "update_cmd_git.py"
    path.parent.mkdir(parents=True)
    path.write_text(
        "def _locate_real_git():\n"
        "    candidates = [\n"
        '        Path(base) / "Git" / arch / "libexec" / "git-core" / "git.exe"\n'
        '        for base in (r"C:\\Program Files", r"C:\\Program Files (x86)")\n'
        '        for arch in ("clangarm64", "mingw64", "mingw32")\n'
        "    ] + _portable_git_candidates()\n",
        encoding="utf-8",
    )
    probe = root / "tests" / "gateway" / "fixtures" / "local_recovery_probe.py"
    probe.parent.mkdir(parents=True)
    probe.write_text(
        "async def rpc(ws, method, **params):\n"
        "    async with asyncio.timeout(20):\n",
        encoding="utf-8",
    )

    result = reconcile_tree(str(root))
    assert "nastech_cli/update_cmd_git.py" in result.fixed
    assert "tests/gateway/fixtures/local_recovery_probe.py" in result.fixed
    # Both are fixed points on the next run.
    assert _reconcile_windows_real_git_locate(str(root)) is False
    assert _reconcile_sync_wait_budgets(str(root)) == []


def test_install_ps1_store_guard_test_collapses_host_wrapping(tmp_path):
    candidate = tmp_path / "candidate"
    path = candidate / "scripts" / "tests" / "test-install-ps1-store-guard.ps1"
    path.parent.mkdir(parents=True)
    path.write_text(
        "try {\n"
        "    Assert-True ($r.All -match 'tool store would land inside the checkout') "
        "'refusal names the tool-store cause'\n"
        "}\n",
        encoding="utf-8",
    )
    assert _reconcile_install_ps1_store_guard_test(str(candidate)) is True
    text = path.read_text(encoding="utf-8")
    assert "($r.All -replace '\\s+', ' ') -match" in text
    assert _reconcile_install_ps1_store_guard_test(str(candidate)) is False


def test_desktop_skin_alias_resolves_by_theme_name(tmp_path):
    candidate = tmp_path / "candidate"
    path = candidate / "apps" / "desktop" / "src" / "themes" / "use-skin-command.ts"
    path.parent.mkdir(parents=True)
    path.write_text(
        "const ALIASES = { default: 'nastech', nastech: 'classic' }\n"
        "export function useSkinCommand() {\n"
        "  return (rawArg: string) => {\n"
        "      const arg = rawArg.trim()\n"
        "      const normalized = arg.toLowerCase()\n"
        "      const targetName = ALIASES[normalized] || normalized\n"
        "\n"
        "      const target = availableThemes.find(\n"
        "        t => t.name.toLowerCase() === targetName || t.label.toLowerCase() === normalized\n"
        "      )\n"
        "      return target\n"
        "  }\n"
        "}\n",
        encoding="utf-8",
    )
    assert _reconcile_desktop_skin_alias(str(candidate)) is True
    text = path.read_text(encoding="utf-8")
    assert "const alias = ALIASES[normalized]" in text
    assert "(!alias && t.label" in text
    assert _reconcile_desktop_skin_alias(str(candidate)) is False


def test_desktop_path_fixtures_use_branded_suffix(tmp_path):
    candidate = tmp_path / "candidate"
    electron = candidate / "apps" / "desktop" / "electron"
    scripts = candidate / "apps" / "desktop" / "scripts"
    electron.mkdir(parents=True)
    scripts.mkdir(parents=True)
    data_paths = electron / "data-paths.test.ts"
    data_paths.write_text("const expected = 'hermesmagic-test'\n", encoding="utf-8")
    bundle_env = scripts / "bundle-env.test.mjs"
    bundle_env.write_text("child: 'hermesmagic-test'\n", encoding="utf-8")

    changed = _reconcile_desktop_path_fixtures(str(candidate))
    assert set(changed) == {
        "apps/desktop/electron/data-paths.test.ts",
        "apps/desktop/scripts/bundle-env.test.mjs",
    }
    assert "hermesmagic-test" not in data_paths.read_text(encoding="utf-8")
    assert "nastechmagic-test" in data_paths.read_text(encoding="utf-8")
    assert "nastechmagic-test" in bundle_env.read_text(encoding="utf-8")
    assert _reconcile_desktop_path_fixtures(str(candidate)) == []


def test_desktop_notification_timer_survives_jsdom_teardown(tmp_path):
    candidate = tmp_path / "candidate"
    path = candidate / "apps" / "desktop" / "src" / "store" / "notifications.ts"
    path.parent.mkdir(parents=True)
    path.write_text(
        "  if (duration > 0) {\n"
        "    timers.set(\n"
        "      id,\n"
        "      window.setTimeout(() => dismissNotification(id), duration)\n"
        "    )\n"
        "  }\n",
        encoding="utf-8",
    )

    assert _reconcile_desktop_notification_timer_teardown(str(candidate)) is True
    text = path.read_text(encoding="utf-8")
    # Braced body: eslint ``curly: ['error', 'all']`` rejects the single-statement
    # form, so the guard must open a block.
    assert "if (typeof window !== 'undefined') {\n" in text
    assert "          dismissNotification(id)\n" in text
    assert "if (typeof window !== 'undefined') dismissNotification(id)" not in text
    assert "window.setTimeout(() => dismissNotification(id), duration)" not in text
    # Idempotent: the guarded callback no longer matches the unguarded needle.
    assert _reconcile_desktop_notification_timer_teardown(str(candidate)) is False


def test_desktop_notification_timer_reconcile_skips_missing_file(tmp_path):
    assert _reconcile_desktop_notification_timer_teardown(str(tmp_path)) is False


def test_locale_key_order_restores_generated_sort(tmp_path):
    candidate = tmp_path / "candidate"
    locales = candidate / "locales"
    locales.mkdir(parents=True)
    tui_keys = ["slashCmd.usage.old", "composer.hermesBalance", "settings.ares"]
    (locales / "_keys.tui.json").write_text(
        json.dumps(tui_keys, indent=2) + "\n", encoding="utf-8"
    )
    desktop_keys = ["skills.nastech_not_connected", "composer.missing_app"]
    (locales / "_keys.desktop.json").write_text(
        json.dumps({"surface": "desktop", "keys": desktop_keys}, indent=2) + "\n",
        encoding="utf-8",
    )

    changed = _reconcile_locale_key_order(str(candidate))
    assert changed == [
        "locales/_keys.desktop.json",
        "locales/_keys.tui.json",
    ]
    assert json.loads((locales / "_keys.tui.json").read_text(encoding="utf-8")) == sorted(
        tui_keys
    )
    assert json.loads((locales / "_keys.desktop.json").read_text(encoding="utf-8")) == {
        "surface": "desktop",
        "keys": sorted(desktop_keys),
    }
    assert _reconcile_locale_key_order(str(candidate)) == []


def test_reconcile_preserves_fixed_width_credential_mask_assertion(tmp_path):
    candidate = tmp_path / "candidate"
    target = candidate / "tests" / "nastech_cli" / "test_show_config_credential.py"
    target.parent.mkdir(parents=True)
    target.write_text(
        'agent_key="nastech-REALKEY-abcdef9876"\n'
        'assert "nastech-REA" in out\n',
        encoding="utf-8",
    )

    assert _reconcile_credential_display_test(str(candidate)) == 1
    updated = target.read_text(encoding="utf-8")
    assert 'agent_key="nastech-REALKEY-abcdef9876"' in updated
    assert 'assert "nastech-" in out' in updated
    assert 'assert "nastech-REA" in out' not in updated
    assert _reconcile_credential_display_test(str(candidate)) == 0


def test_text_content_branded_binary_locked_untouched(tmp_path):
    hermes = _hermes_repo(tmp_path)
    updates_dir = str(tmp_path / "Updates-Commits")
    res = UpdateManager(updates_dir, hermes_url=hermes).run()
    readme = os.path.join(res.dir, "README.md")
    with open(readme, encoding="utf-8") as fh:
        text = fh.read()
    assert "Nastech Agent" in text
    assert "Nastech Research" in text
    assert "hermes" not in text.lower()


def test_sequential_numbering_across_runs(tmp_path):
    hermes = _hermes_repo(tmp_path)
    updates_dir = str(tmp_path / "Updates-Commits")
    mgr = UpdateManager(updates_dir, hermes_url=hermes)
    r1 = mgr.run()
    assert r1.number == 1
    assert os.path.basename(r1.dir) == "Nastech-Update#1"
    r2 = mgr.run()
    assert r2.number == 2
    assert os.path.basename(r2.dir) == "Nastech-Update#2"
    assert next_update_number(updates_dir) == 3


def test_partial_run_dir_does_not_skip_numbering(tmp_path):
    hermes = _hermes_repo(tmp_path)
    updates_dir = str(tmp_path / "Updates-Commits")
    os.makedirs(updates_dir)
    # an interrupted run leaves a dir without manifest.json
    orphan = update_path(updates_dir, 1)
    os.makedirs(orphan)
    with open(os.path.join(orphan, "README.md"), "w") as fh:
        fh.write("partial")
    assert next_update_number(updates_dir) == 1
    res = UpdateManager(updates_dir, hermes_url=hermes).run()
    assert res.number == 1
    assert os.path.isfile(os.path.join(res.dir, "manifest.json"))


def test_zip_has_project_folder_and_reports_outside(tmp_path):
    hermes = _hermes_repo(tmp_path)
    updates_dir = str(tmp_path / "Updates-Commits")
    zip_path = str(tmp_path / "release.zip")
    res = UpdateManager(updates_dir, hermes_url=hermes).run(zip_path=zip_path)
    assert res.gate
    assert os.path.isfile(zip_path)
    with zipfile.ZipFile(zip_path) as zf:
        names = zf.namelist()
    assert "nastech-agent/README.md" in names
    assert "nastech-agent/nastech_cli/nastech_runner.py" in names
    assert "UPDATE-REPORT.md" in names
    assert "GATE-REPORT.md" in names
    assert not any(n.startswith("nastech-agent/") and n.endswith("REPORT.md") for n in names)


def test_reports_written_in_snapshot(tmp_path):
    hermes = _hermes_repo(tmp_path)
    updates_dir = str(tmp_path / "Updates-Commits")
    res = UpdateManager(updates_dir, hermes_url=hermes).run()
    assert os.path.isfile(os.path.join(res.dir, "UPDATE-REPORT.md"))
    assert os.path.isfile(os.path.join(res.dir, "GATE-REPORT.md"))
    with open(os.path.join(res.dir, "UPDATE-REPORT.md"), encoding="utf-8") as fh:
        report = fh.read()
    assert "# Nastech Update Report #1" in report
    assert "## Stages" in report
    assert all(stage in report for stage in STAGES)


def test_cli_emit_outputs_writes_github_outputs(tmp_path):
    hermes = _hermes_repo(tmp_path)
    updates_dir = str(tmp_path / "Updates-Commits")
    out_path = str(tmp_path / "outputs.json")
    repo = tmp_path / "fork"  # empty checkout: owned-assets + forkcheck no-op
    repo.mkdir()
    env = dict(os.environ)
    env.pop("OLLAMA_API_KEY", None)
    env.pop("SYNCBRIDGE_AI_MODEL", None)
    subprocess.run(
        [sys.executable, "-m", "hundredways.cli", "--repo", str(repo), "update",
         "--updates-dir", updates_dir,
         "--hermes-url", hermes,
         "--zip", str(tmp_path / "release.zip"),
         "--project-name", "nastech-agent",
         "--emit-outputs", out_path],
        check=True, env=env,
        cwd=str(tmp_path),
    )
    with open(out_path, encoding="utf-8") as fh:
        out = json.load(fh)
    assert out["gate"] == "PASS"
    assert out["update_number"] == 1
    assert len(out["upstream_sha"]) == 40



def test_manifest_records_pipeline(tmp_path):
    hermes = _hermes_repo(tmp_path)
    updates_dir = str(tmp_path / "Updates-Commits")
    res = UpdateManager(updates_dir, hermes_url=hermes).run()
    assert os.path.isfile(res.manifest_path)
    import json

    with open(res.manifest_path, encoding="utf-8") as fh:
        manifest = json.load(fh)
    assert manifest["number"] == 1
    assert manifest["gate"] is True
    assert manifest["stages"] == STAGES
    assert manifest["verify"]["passed"] > 0
    assert manifest["source_provenance"]["acquisition"] == "fresh-direct-clone"
    assert manifest["source_provenance"]["remote_url"] == str(hermes).replace("hermes", "nastech")
    assert manifest["source_provenance"]["fetched_at"].endswith("+00:00")
    assert manifest["commit_subjects_file"] == "commit-subjects.jsonl"
    assert manifest["commit_subject_count"] >= 0
    assert isinstance(read_manifest_with_subjects(res.manifest_path)["commit_subjects"], list)
    assert isinstance(manifest["changed_areas"], dict)
    assert manifest["reconciliation_actions"] == ["tests/pm/test_client_worker_wait.py"]


def test_compare_trees_reports_missing(tmp_path):
    hermes = _hermes_repo(tmp_path)
    updates_dir = str(tmp_path / "Updates-Commits")
    res = UpdateManager(updates_dir, hermes_url=hermes).run()
    rules = BrandingRules()
    # drop a file from the branded tree -> compare must flag it missing
    os.remove(os.path.join(res.dir, "nastech_cli", "nastech_runner.py"))
    diff = compare_trees(os.path.join(updates_dir, "hermes-agent"), res.dir, rules)
    assert any(e.action == "missing" for e in diff.entries)
    verify = verify_branded(os.path.join(updates_dir, "hermes-agent"), res.dir, rules)
    assert verify.failed


def test_brand_tree_brands_npmrc_comments_but_not_directives(tmp_path):
    """The real upstream root ``.npmrc`` must ship with no upstream brand.

    ``brand_tree`` used to copy it verbatim because ``.npmrc`` is locked, so the
    shipped comment named ``Docker's /opt/hermes`` -- false for a fork that
    installs into ``/opt/nastech`` -- and ``weekly_sync.audit_first_party_brand``
    refused the candidate with exactly that line.  Comment lines are branded;
    ``engine-strict=true`` stays byte-identical.
    """
    from hundredways.weekly_sync import audit_first_party_brand

    upstream = (
        "# npm treats this folder as a project of its own and would resolve it from the registry,\n"
        "# past pnpm-workspace.yaml's overrides and release-age gate. engines.npm in package.json is\n"
        "# no valid range, and engine-strict turns that into a refusal for every command that builds\n"
        "# a dependency tree here (install, ci, update, dedupe, uninstall, link, --package-lock-only,\n"
        "# --ignore-scripts, --force). npx, npm exec and npm run do not check it. pnpm ignores both.\n"
        "# This root file also covers every checkout folder without a package.json (agent/, tools/,\n"
        "# Docker's /opt/hermes): there npx refuses, not warns, when the package or any non-optional\n"
        "# dependency it installs declares engines this Node or npm does not satisfy.\n"
        "engine-strict=true\n"
    )
    src = tmp_path / "src"
    dst = tmp_path / "dst"
    src.mkdir()
    (src / ".npmrc").write_text(upstream, encoding="utf-8")

    brand_tree(str(src), str(dst), BrandingRules())
    branded = (dst / ".npmrc").read_text(encoding="utf-8")

    assert "hermes" not in branded.lower()
    assert "/opt/nastech" in branded
    assert branded.splitlines()[-1] == "engine-strict=true"
    assert len(branded.splitlines()) == len(upstream.splitlines())
    # The publisher's trust boundary accepts the candidate, and the verifier
    # agrees the tree is exactly the deterministic candidate.
    assert audit_first_party_brand(str(dst)) == []
    assert verify_branded(str(src), str(dst), BrandingRules()).failed == []
    diff = compare_trees(str(src), str(dst), BrandingRules())
    assert [e.action for e in diff.entries] == ["identical"]


def test_brand_tree_renames_folders_and_files(tmp_path):
    src = tmp_path / "src"
    dst = tmp_path / "dst"
    os.makedirs(src / "hermes_cli")
    (src / "hermes_cli" / "hermes_main.py").write_text("HERMES\n")
    brand_tree(str(src), str(dst), BrandingRules())
    assert (dst / "nastech_cli" / "nastech_main.py").exists()
    assert (dst / "nastech_cli" / "nastech_main.py").read_text() == "NASTECH\n"


def test_package_zip_excludes_reports_from_project(tmp_path):
    snapshot = tmp_path / "snap"
    os.makedirs(snapshot / "app")
    (snapshot / "app" / "main.py").write_text("x\n")
    (snapshot / "UPDATE-REPORT.md").write_text("rep1\n")
    (snapshot / "GATE-REPORT.md").write_text("rep2\n")
    (snapshot / "manifest.json").write_text('{"upstream_sha": "%s"}\n' % ("a" * 40))
    (snapshot / "commit-subjects.jsonl").write_text("abc subject\n")
    (snapshot / "PUBLICATION-AUTHORIZATION-RECEIPT.json").write_text("{}\n")
    out = str(tmp_path / "out.zip")
    package_zip(str(snapshot), out, {"UPDATE-REPORT.md": "rep1\n", "GATE-REPORT.md": "rep2\n"})
    with zipfile.ZipFile(out) as zf:
        names = zf.namelist()
    assert "nastech-agent/app/main.py" in names
    assert "UPDATE-REPORT.md" in names
    assert not any(n.startswith("nastech-agent/") and n.endswith("REPORT.md") for n in names)
    # Run metadata never rides the product archive -- the exact property
    # audit_candidate_archive now enforces (the gate receipt rejects it).
    assert not any(n.startswith("nastech-agent/manifest.json") for n in names)
    assert not any(n.startswith("nastech-agent/commit-subjects.jsonl") for n in names)
    assert not any(n.startswith("nastech-agent/PUBLICATION-AUTHORIZATION-RECEIPT") for n in names)
    from hundredways.integrity import audit_candidate_archive

    assert audit_candidate_archive(out) == []


def test_contributor_emails_are_mapped_without_data_loss(tmp_path):
    hermes = tmp_path / "hermes-agent"
    hermes.mkdir()
    subprocess.run(["git", "init", "-q", str(hermes)], check=True)
    subprocess.run(["git", "-C", str(hermes), "config", "user.email", "t@t"], check=True)
    subprocess.run(["git", "-C", str(hermes), "config", "user.name", "t"], check=True)
    emails = hermes / "contributors" / "emails"
    names = hermes / "contributors" / "names"
    emails.mkdir(parents=True)
    names.mkdir(parents=True)
    (emails / "hermesagent424@gmail.com").write_text("Hermes Agent contact\n")
    (emails / "mchermes@edu.example").write_text("mchermes@edu.example\n")
    (names / "Hermes Person").write_text("Hermes Person\n")
    (hermes / "README.md").write_text("# Hermes Agent\n")
    subprocess.run(["git", "-C", str(hermes), "add", "-A"], check=True)
    subprocess.run(["git", "-C", str(hermes), "commit", "-q", "-m", "fake hermes"], check=True)
    updates_dir = str(tmp_path / "Updates-Commits")
    res = UpdateManager(updates_dir, hermes_url=str(hermes)).run()
    assert res.gate
    mapped = os.path.join(res.dir, "contributors", "emails", "nastechagent424@gmail.com")
    assert os.path.isfile(mapped)
    assert open(mapped, encoding="utf-8").read() == "Nastech Agent contact\n"
    embedded = os.path.join(res.dir, "contributors", "emails", "mcnastech@edu.example")
    assert open(embedded, encoding="utf-8").read() == "mcnastech@edu.example\n"
    # The sole identity exception is contributor names.
    assert os.path.isfile(os.path.join(res.dir, "contributors", "names", "Hermes Person"))
    with open(os.path.join(res.dir, "README.md"), encoding="utf-8") as fh:
        assert "Nastech Agent" in fh.read()


def test_cli_banner_reconciliation_removes_opaque_upstream_art(tmp_path):
    from hundredways.updates import _reconcile_cli_banner_identity

    root = tmp_path / "candidate"
    cli = root / "nastech_cli"
    cli.mkdir(parents=True)
    (cli / "banner.py").write_text(
        'NASTECH_AGENT_LOGO = """OLD BLOCK ART"""\n\n'
        'NASTECH_CADUCEUS = """OLD SYMBOL"""\n\n\n# section\n'
        "_logo = _bskin.banner_logo if _bskin and hasattr(_bskin, 'banner_logo') and _bskin.banner_logo else NASTECH_AGENT_LOGO\n"
    )
    (cli / "skin_engine.py").write_text(
        'SKIN = {"banner_logo": """OPAQUE UPSTREAM ART""", "name": "default"}\n'
    )

    fixed = _reconcile_cli_banner_identity(str(root))
    banner = (cli / "banner.py").read_text(encoding="utf-8")
    skin = (cli / "skin_engine.py").read_text(encoding="utf-8")
    assert fixed == ["nastech_cli/banner.py", "nastech_cli/skin_engine.py"]
    assert "NASTECH AGENT" in banner
    assert "𓄃" in banner
    assert "OLD BLOCK ART" not in banner
    assert "OLD SYMBOL" not in banner
    assert "_logo = NASTECH_AGENT_LOGO" in banner
    assert "NASTECH AGENT 𓄃" in skin
    assert "OPAQUE UPSTREAM ART" not in skin


def test_cli_banner_reconciliation_handles_getattr_skin_logo_form(tmp_path):
    from hundredways.updates import _reconcile_cli_banner_identity

    root = tmp_path / "candidate"
    cli = root / "nastech_cli"
    cli.mkdir(parents=True)
    (cli / "banner.py").write_text(
        'NASTECH_AGENT_LOGO = """OLD BLOCK ART"""\n\n'
        'NASTECH_CADUCEUS = """OLD SYMBOL"""\n\n\n'
        '        console.print(getattr(_bskin, "banner_logo", None) or NASTECH_AGENT_LOGO)\n'
    )

    fixed = _reconcile_cli_banner_identity(str(root))
    banner = (cli / "banner.py").read_text(encoding="utf-8")
    assert fixed == ["nastech_cli/banner.py"]
    assert "_logo = NASTECH_AGENT_LOGO" in banner
    assert 'getattr(_bskin, "banner_logo"' not in banner
    # The print has to be a statement of its own, not text swallowed by the
    # comment above it: a literal ``\n`` here published a banner with no logo.
    lines = banner.splitlines()
    assert any(line.strip() == "console.print(_logo)" for line in lines)
    assert not any("#" in line and "console.print(_logo)" in line for line in lines)


def test_cli_defaults_have_no_machine_paths():
    """CLI defaults must not bake in developer-machine paths (breaks CI)."""
    from hundredways.cli import build_parser

    parser = build_parser()
    for sub in ("update", "pull", "dashboard", "achievements"):
        p = parser._subparsers._group_actions[0].choices[sub]
        sd = p.get_default("state-dir")
        assert sd in (None, ""), f"{sub} --state-dir default leaks a machine path: {sd!r}"


def _owned_registry(tmp_path):
    """A config/owned-assets/ registry: manifest.json + one owned binary."""
    root = tmp_path / "config" / "owned-assets"
    root.mkdir(parents=True)
    asset = root / "banner.png"
    asset.write_bytes(b"OUR-BANNER-BYTES")
    (root / "manifest.json").write_text(
        json.dumps({"static/img/banner.png": "banner.png"})
    )
    return str(root)


def test_owned_assets_override_upstream_bytes_in_brand(tmp_path):
    """brand_tree must write OUR asset (not upstream's renamed copy) for an owned path."""
    src = tmp_path / "src"
    dst = tmp_path / "dst"
    os.makedirs(src / "static" / "img")
    (src / "static" / "img" / "banner.png").write_bytes(b"HERMES-BANNER-BYTES")
    (src / "static" / "img" / "other.png").write_bytes(b"HERMES-OTHER")
    owned = OwnedAssets(_owned_registry(tmp_path))
    res = brand_tree(str(src), str(dst), BrandingRules(), owned)
    assert res.owned == 1
    assert (dst / "static" / "img" / "banner.png").read_bytes() == b"OUR-BANNER-BYTES"
    assert (dst / "static" / "img" / "other.png").read_bytes() == b"HERMES-OTHER"


def test_owned_assets_verify_passes_only_against_our_bytes(tmp_path):
    """verify_branded compares owned paths to our registry, not upstream."""
    src = tmp_path / "src"
    dst = tmp_path / "dst"
    os.makedirs(src / "static" / "img")
    (src / "static" / "img" / "banner.png").write_bytes(b"HERMES-BANNER-BYTES")
    owned = OwnedAssets(_owned_registry(tmp_path))

    # correct: destination holds OUR asset -> passes
    brand_tree(str(src), str(dst), BrandingRules(), owned)
    report = verify_branded(str(src), str(dst), BrandingRules(), owned)
    assert not report.failed
    assert report.passed == report.total

    # wrong: upstream bytes land in the snapshot -> parity must fail
    dst2 = tmp_path / "dst2"
    brand_tree(str(src), str(dst2), BrandingRules())
    report2 = verify_branded(str(src), str(dst2), BrandingRules(), owned)
    assert report2.failed, "upstream bytes must FAIL verify against our registry"
    assert any("owned" in r.note for r in report2.failed)


def test_owned_assets_flagged_in_compare(tmp_path):
    src = tmp_path / "src"
    dst = tmp_path / "dst"
    os.makedirs(src / "static" / "img")
    (src / "static" / "img" / "banner.png").write_bytes(b"HERMES-BANNER-BYTES")
    owned = OwnedAssets(_owned_registry(tmp_path))
    brand_tree(str(src), str(dst), BrandingRules(), owned)
    diff = compare_trees(str(src), str(dst), BrandingRules(), owned)
    owned_entries = [e for e in diff.entries if e.action == "owned"]
    assert len(owned_entries) == 1
    assert owned_entries[0].mapped_path == "static/img/banner.png"


def test_update_manager_threads_owned_into_all_stages(tmp_path):
    hermes = _hermes_repo(tmp_path)
    src = os.path.join(str(tmp_path), "hermes-agent")
    img_dir = os.path.join(src, "static", "img")
    os.makedirs(img_dir)
    with open(os.path.join(img_dir, "banner.png"), "wb") as fh:
        fh.write(b"HERMES-BANNER-BYTES")
    subprocess.run(["git", "-C", src, "add", "-A"], check=True)
    subprocess.run(["git", "-C", src, "commit", "-q", "-m", "add banner"], check=True)

    owned = OwnedAssets(_owned_registry(tmp_path))
    updates_dir = str(tmp_path / "Updates-Commits")
    res = UpdateManager(updates_dir, hermes_url=hermes, owned=owned).run()
    assert res.gate
    snap_banner = os.path.join(res.dir, "static", "img", "banner.png")
    assert os.path.isfile(snap_banner)
    assert open(snap_banner, "rb").read() == b"OUR-BANNER-BYTES"
    assert res.brand.owned == 1


def _hermes_repo_with_reconcile_patterns(tmp_path):
    """A fake hermes repo carrying the exact patterns that need reconciliation:
    a uv.lock whose root record names hermes-agent, a package-lock.json with a
    root name, and a Dockerfile FTS5 trigram self-test written against hermes."""
    hermes = _hermes_repo(tmp_path)
    import pathlib
    hermes_path = pathlib.Path(hermes)
    (hermes_path / "pyproject.toml").write_text('name = "hermes-agent"\nversion = "0.20.1"\n')
    (hermes_path / "package.json").write_text('{"name": "hermes-agent", "version": "1.0.0"}\n')
    (hermes_path / "uv.lock").write_text(
        'version = 1\n'
        '[[package]]\n'
        'name = "hermes-agent"\n'
        'version = "0.20.1"\n'
        'source = { editable = "." }\n'
        'dependencies = [\n'
        '    { name = "certifi" },\n'
        ']\n'
    )
    (hermes_path / "package-lock.json").write_text(
        '{\n'
        '  "name": "hermes-agent",\n'
        '  "version": "1.0.0",\n'
        '  "lockfileVersion": 3\n'
        '}\n'
    )
    (hermes_path / "Dockerfile").write_text(
        'FROM python:3.11\n'
        'RUN python3 -c "import sqlite3, sys; \\\n'
        '    db = sqlite3.connect(\':memory:\'); \\\n'
        '    db.execute(\\"CREATE VIRTUAL TABLE docs USING fts5(content, tokenize=\'trigram\')\\"); \\\n'
        '    db.execute(\\"INSERT INTO docs VALUES (\'hermes\')\\"); \\\n'
        '    sys.exit(\'SQLite FTS5 trigram self-test failed\') if db.execute(\\"SELECT count(*) FROM docs WHERE docs MATCH \'erm\'\\").fetchone()[0] != 1 else None"\n'
    )
    runtime = hermes_path / "tests" / "docker" / "test_sqlite_runtime.py"
    runtime.parent.mkdir(parents=True)
    runtime.write_text(
        "db.execute(\\\"CREATE VIRTUAL TABLE docs USING fts5(content, tokenize='trigram')\\\")\n"
        "db.execute(\\\"INSERT INTO docs VALUES ('hermes')\\\")\n"
        "assert db.execute(\\\"SELECT count(*) FROM docs WHERE docs MATCH 'erm'\\\").fetchone()[0] == 1\n"
    )
    subprocess.run(["git", "-C", hermes, "add", "-A"], check=True)
    subprocess.run(["git", "-C", hermes, "commit", "-q", "-m", "add reconcile patterns"], check=True)
    return hermes


def test_reconcile_fixes_lockfile_roots_and_dockerfile_trigram(tmp_path):
    hermes = _hermes_repo_with_reconcile_patterns(tmp_path)
    updates_dir = str(tmp_path / "Updates-Commits")
    res = UpdateManager(updates_dir, hermes_url=hermes).run()
    assert res.gate, f"gate FAILED: {[s for s in res.stages if s.status == 'fail']}"
    assert set(res.reconcile.fixed) == {
        "Dockerfile",
        "package-lock.json",
        "tests/docker/test_sqlite_runtime.py",
        "tests/pm/test_client_worker_wait.py",
        "uv.lock",
    }

    root_record = [l.strip() for l in open(os.path.join(res.dir, "uv.lock"), encoding="utf-8")
                   if l.strip().startswith("name =")]
    assert root_record[:1] == ['name = "nastech-agent"']

    with open(os.path.join(res.dir, "package-lock.json"), encoding="utf-8") as fh:
        plock = fh.read()
    assert '"name": "nastech-agent"' in plock
    assert "hermes" not in plock

    with open(os.path.join(res.dir, "Dockerfile"), encoding="utf-8") as fh:
        dockerfile = fh.read()
    assert "MATCH 'erm'" not in dockerfile
    assert "'nastech'" in dockerfile
    trigrams = {"nas", "ast", "ste", "tec", "ech"}
    import re
    match = re.search(r"MATCH '([^']{3})'", dockerfile)
    assert match and match.group(1) in trigrams, dockerfile
    runtime = open(os.path.join(res.dir, "tests", "docker", "test_sqlite_runtime.py"), encoding="utf-8").read()
    runtime_match = re.search(r"MATCH '([^']{3})'", runtime)
    assert runtime_match and runtime_match.group(1) in trigrams, runtime
    assert "MATCH 'erm'" not in runtime

    # every stage is green and counted
    assert [s.name for s in res.stages] == STAGES
    assert all(s.status in {"ok", "skip"} for s in res.stages)
    by_name = {s.name: s for s in res.stages}
    assert by_name["report"].status == "ok"
    assert by_name["manifest"].status == "ok"


def test_reconcile_renames_workspace_and_registry_lock_records(tmp_path):
    """package-lock.json workspace/symlink/registry records follow branding.

    The lock is a LOCKED file (byte-copied from upstream), so branding
    leaves workspace names like ``@hermes/shared``, symlink keys like
    ``node_modules/hermes-tui`` and the republished ``@nous-research/ui``
    record intact - and npm ci then fails with "Missing ... from lock file"
    for every renamed workspace.  Reconcile must rename all of them by exact
    match while leaving real registry packages (``hermes-parser``,
    ``hermes-estree``) untouched.
    """
    hermes = _hermes_repo(tmp_path)
    import pathlib
    hermes_path = pathlib.Path(hermes)

    def _mkdir(p):
        (hermes_path / p).mkdir(parents=True, exist_ok=True)

    workspaces = [
        ("apps/bootstrap-installer", "package.json", '{"name": "@hermes/bootstrap-installer", "version": "0.0.1"}'),
        ("apps/desktop", "package.json", '{"name": "hermes", "version": "0.17.0"}'),
        ("apps/shared", "package.json", '{"name": "@hermes/shared", "version": "0.0.0"}'),
        ("tests-js", "package.json", '{"name": "@hermes/root-tests", "version": "0.0.1"}'),
        ("ui-tui", "package.json", '{"name": "hermes-tui", "version": "0.0.1"}'),
        ("ui-tui/packages/hermes-ink", "package.json", '{"name": "@hermes/ink", "version": "0.0.1"}'),
        ("web", "package.json", '{"name": "web", "version": "0.0.0"}'),
    ]
    for dirpath, fname, content in workspaces:
        _mkdir(dirpath)
        (hermes_path / dirpath / fname).write_text(content)

    (hermes_path / "package.json").write_text(
        '{"name": "hermes-agent", "version": "1.0.0", "workspaces": ['
        '"apps/*", "ui-tui", "ui-tui/packages/*", "web", "tests-js"]}'
    )
    lock = {
        "name": "hermes-agent",
        "version": "1.0.0",
        "lockfileVersion": 3,
        "packages": {
            "": {"name": "hermes-agent", "version": "1.0.0", "workspaces": ["apps/*", "ui-tui", "ui-tui/packages/*", "web", "tests-js"]},
            "apps/bootstrap-installer": {"name": "@hermes/bootstrap-installer", "version": "0.0.1", "dependencies": {"@nous-research/ui": "0.18.2"}},
            "apps/desktop": {"name": "hermes", "version": "0.17.0", "dependencies": {"@hermes/shared": "file:../shared", "@nous-research/ui": "0.18.2"}},
            "apps/shared": {"name": "@hermes/shared", "version": "0.0.0"},
            "tests-js": {"name": "@hermes/root-tests", "version": "0.0.1"},
            "ui-tui": {"name": "hermes-tui", "version": "0.0.1", "dependencies": {"@hermes/ink": "file:./packages/hermes-ink", "@hermes/shared": "file:../apps/shared"}},
            "ui-tui/packages/hermes-ink": {"name": "@hermes/ink", "version": "0.0.1"},
            "web": {"name": "web", "version": "0.0.0", "dependencies": {"@hermes/shared": "file:../apps/shared", "@nous-research/ui": "0.18.2"}},
            "node_modules/@hermes/bootstrap-installer": {"resolved": "apps/bootstrap-installer", "link": True},
            "node_modules/@hermes/ink": {"resolved": "ui-tui/packages/hermes-ink", "link": True},
            "node_modules/@hermes/root-tests": {"resolved": "tests-js", "link": True},
            "node_modules/@hermes/shared": {"resolved": "apps/shared", "link": True},
            "node_modules/hermes": {"resolved": "apps/desktop", "link": True},
            "node_modules/hermes-tui": {"resolved": "ui-tui", "link": True},
            "node_modules/@nous-research/ui": {"version": "0.18.2", "resolved": "https://registry.npmjs.org/@nous-research/ui/-/ui-0.18.2.tgz", "integrity": "sha512-OLDUPSTREAM=="},
            "node_modules/hermes-parser": {"version": "0.25.1", "resolved": "https://registry.npmjs.org/hermes-parser/-/hermes-parser-0.25.1.tgz", "integrity": "sha512-REALHERMES==A", "dependencies": {"hermes-estree": "0.25.1"}},
            "node_modules/hermes-estree": {"version": "0.25.1", "resolved": "https://registry.npmjs.org/hermes-estree/-/hermes-estree-0.25.1.tgz", "integrity": "sha512-REALESTREE==B"},
        },
    }
    (hermes_path / "package-lock.json").write_text(json.dumps(lock, indent=2))

    subprocess.run(["git", "-C", hermes, "add", "-A"], check=True)
    subprocess.run(["git", "-C", hermes, "commit", "-q", "-m", "add npm workspaces"], check=True)

    updates_dir = str(tmp_path / "Updates-Commits")
    res = UpdateManager(updates_dir, hermes_url=hermes).run()
    assert res.gate, f"gate FAILED: {[s for s in res.stages if s.status == 'fail']}"
    assert "package-lock.json" in res.reconcile.fixed

    with open(os.path.join(res.dir, "package-lock.json"), encoding="utf-8") as fh:
        plock = json.load(fh)
    packages = plock["packages"]
    assert plock["name"] == "nastech-agent"
    assert packages[""]["name"] == "nastech-agent"

    # workspace records renamed by exact match
    assert packages["apps/bootstrap-installer"]["name"] == "@nastech/bootstrap-installer"
    assert packages["apps/desktop"]["name"] == "nastech"
    assert packages["apps/shared"]["name"] == "@nastech/shared"
    assert packages["tests-js"]["name"] == "@nastech/root-tests"
    assert packages["ui-tui"]["name"] == "nastech-tui"
    assert packages["ui-tui/packages/nastech-ink"]["name"] == "@nastech/ink"
    assert "ui-tui/packages/hermes-ink" not in packages

    # symlink keys renamed, resolved paths followed
    assert "node_modules/@nastech/bootstrap-installer" in packages
    assert "node_modules/@nastech/ink" in packages
    assert "node_modules/@nastech/root-tests" in packages
    assert "node_modules/@nastech/shared" in packages
    assert "node_modules/nastech" in packages
    assert "node_modules/nastech-tui" in packages
    assert packages["node_modules/@nastech/ink"]["resolved"] == "ui-tui/packages/nastech-ink"

    # dependency references renamed, including file: paths to the renamed dir
    desktop = packages["apps/desktop"]["dependencies"]
    assert desktop == {"@nastech/shared": "file:../shared", "@nastech-research/ui": "0.18.2"}
    tui = packages["ui-tui"]["dependencies"]
    assert tui == {"@nastech/ink": "file:./packages/nastech-ink", "@nastech/shared": "file:../apps/shared"}

    # registry record republished by the fork: key + tarball + integrity
    ui = packages.get("node_modules/@nastech-research/ui")
    assert ui is not None
    assert "node_modules/@nous-research/ui" not in packages
    assert ui["version"] == "0.18.2"
    assert ui["resolved"] == "https://registry.npmjs.org/@nastech-research/ui/-/ui-0.18.2.tgz"
    assert ui["integrity"].startswith("sha512-P7H8")

    # real registry packages are never touched
    assert "node_modules/hermes-parser" in packages
    assert "node_modules/hermes-estree" in packages
    assert packages["node_modules/hermes-parser"]["dependencies"] == {"hermes-estree": "0.25.1"}

    assert all(s.status in {"ok", "skip"} for s in res.stages)
    by_name = {s.name: s for s in res.stages}
    assert by_name["report"].status == "ok"
    assert by_name["manifest"].status == "ok"


def test_reconcile_noop_when_no_patterns(tmp_path):
    hermes = _hermes_repo(tmp_path)
    updates_dir = str(tmp_path / "Updates-Commits")
    res = UpdateManager(updates_dir, hermes_url=hermes).run()
    assert res.gate
    assert res.reconcile.fixed == ["tests/pm/test_client_worker_wait.py"]


def _hermes_repo_with_domains(tmp_path):
    """A fake hermes repo carrying .com domains that must migrate to github.io."""
    hermes = _hermes_repo(tmp_path)
    import pathlib
    hermes_path = pathlib.Path(hermes)
    (hermes_path / "README.md").write_text(
        "# Hermes Agent\n"
        "Powered by Nous Research.\n"
        "Docs: https://hermes-agent.nousresearch.com/docs\n"
        "Portal: https://portal.nousresearch.com\n"
        "Inference: https://inference-api.nousresearch.com/v1\n"
        "Email: hermes@nousresearch.com\n"
        "Cloud regex: /ares-3009\\.agents\\.nastechresearch\\.com/i\n"
        "Assets: https://hermes-assets.nousresearch.com/upstream/sha256/abc\n"
        "Legacy assets: https://nastech-assets.nastechresearch.github.io/releases/x\n"
        "Lookalike: https://inference-api.nousresearch.com.attacker.test/v1\n"
    )
    subprocess.run(["git", "-C", hermes, "add", "-A"], check=True)
    subprocess.run(["git", "-C", hermes, "commit", "-q", "-m", "add domains"], check=True)
    return hermes


def test_reconcile_migrates_com_domains_to_github_io(tmp_path):
    hermes = _hermes_repo_with_domains(tmp_path)
    updates_dir = str(tmp_path / "Updates-Commits")
    res = UpdateManager(updates_dir, hermes_url=hermes).run()
    assert res.gate, f"gate FAILED: {[s for s in res.stages if s.status == 'fail']}"
    assert "README.md" in res.reconcile.fixed

    with open(os.path.join(res.dir, "README.md"), encoding="utf-8") as fh:
        text = fh.read()

    # No .com *URL* survives; a mailbox keeps its domain, because an address
    # is not a website and ``@nastechresearch.github.io`` has no MX record.
    assert "https://nastechresearch.com" not in text
    assert "nastechresearch.com/" not in text
    assert "NastechResearch.com/" not in text

    # docs compound (org/repo path style, not a subdomain)
    assert "https://nastechresearch.github.io/nastech-agent/docs" in text
    # subdomain forms keep their prefix on github.io
    assert "https://portal.nastechresearch.github.io" in text
    assert "https://inference-api.nastechresearch.github.io/v1" in text
    # An address is not a website: ``github.io`` has no MX record, so a
    # mailbox must not be dragged onto it (this used to be asserted as the
    # desired migration -- see ``.mailmap`` and the electron-builder author
    # field, where a dead address silently breaks attribution).
    assert "nastech@nastechresearch.com" in text
    assert "nastech@nastechresearch.github.io" not in text
    # regex-escaped hostnames follow the same migration as literal URLs.
    assert r"ares-3009\.agents\.nastechresearch\.github\.io" in text
    assert r"ares-3009\.agents\.nastechresearch\.com" not in text
    # assets compound migrates to the R2-backed worker, never to github.io
    # (the Pages assets subdomain is a dead TLS origin)
    assert "https://nastech-assets.nastechresearch.workers.dev/upstream/sha256/abc" in text
    assert "nastech-assets.nastechresearch.com" not in text
    assert "nastech-assets.nastechresearch.github.io" not in text
    # lookalike fixture keeps its attacker suffix and stays a different host
    assert "https://inference-api.nastechresearch.github.io.attacker.test/v1" in text

    assert all(s.status in {"ok", "skip"} for s in res.stages)
    by_name = {s.name: s for s in res.stages}
    assert by_name["report"].status == "ok"
    assert by_name["manifest"].status == "ok"


def _hermes_repo_with_plugin_search_table(tmp_path):
    """A fake hermes repo whose plugins_cmd builds a Name column without a
    min_width — the pattern that truncates branded plugin names at 80 cols."""
    hermes = _hermes_repo(tmp_path)
    import pathlib
    hermes_path = pathlib.Path(hermes)
    (hermes_path / "hermes_cli" / "plugins_cmd.py").write_text(
        'def cmd_search(term):\n'
        '    table = Table(title="Community plugins")\n'
        '    table.add_column("Name", style="bold")\n'
        '    table.add_column("Description")\n'
    )
    subprocess.run(["git", "-C", hermes, "add", "-A"], check=True)
    subprocess.run(["git", "-C", hermes, "commit", "-q", "-m", "add plugin search table"], check=True)
    return hermes


def test_reconcile_gives_plugin_search_name_column_min_width(tmp_path):
    hermes = _hermes_repo_with_plugin_search_table(tmp_path)
    updates_dir = str(tmp_path / "Updates-Commits")
    res = UpdateManager(updates_dir, hermes_url=hermes).run()
    assert res.gate, f"gate FAILED: {[s for s in res.stages if s.status == 'fail']}"
    assert "nastech_cli/plugins_cmd.py" in res.reconcile.fixed

    with open(os.path.join(res.dir, "nastech_cli", "plugins_cmd.py"), encoding="utf-8") as fh:
        text = fh.read()

    assert 'table.add_column("Name", style="bold", min_width=21)' in text

    assert all(s.status in {"ok", "skip"} for s in res.stages)
    by_name = {s.name: s for s in res.stages}
    assert by_name["report"].status == "ok"
    assert by_name["manifest"].status == "ok"


def _hermes_repo_with_skill_description(tmp_path):
    """A fake hermes repo whose bundled skill description is exactly 60 chars
    — branding Hermes->Nastech pushes it to 61 and trips the fork's hardline."""
    hermes = _hermes_repo(tmp_path)
    import pathlib
    hermes_path = pathlib.Path(hermes)
    skill = hermes_path / "skills" / "autonomous-ai-agents" / "hermes-agent"
    skill.mkdir(parents=True)
    (skill / "SKILL.md").write_text(
        '---\n'
        'name: hermes-agent\n'
        'description: "Use, configure, theme, extend, and orchestrate Hermes Agent."\n'
        'version: 1.0.0\n'
        '---\n'
    )
    subprocess.run(["git", "-C", hermes, "add", "-A"], check=True)
    subprocess.run(["git", "-C", hermes, "commit", "-q", "-m", "add skill"], check=True)
    return hermes


def test_reconcile_trims_skill_description_to_fork_bytes(tmp_path):
    hermes = _hermes_repo_with_skill_description(tmp_path)
    updates_dir = str(tmp_path / "Updates-Commits")
    res = UpdateManager(updates_dir, hermes_url=hermes).run()
    assert res.gate, f"gate FAILED: {[s for s in res.stages if s.status == 'fail']}"
    assert "skills/autonomous-ai-agents/nastech-agent/SKILL.md" in res.reconcile.fixed

    path = os.path.join(res.dir, "skills", "autonomous-ai-agents", "nastech-agent", "SKILL.md")
    with open(path, encoding="utf-8") as fh:
        text = fh.read()

    assert (
        'description: "Configure, theme, extend, and orchestrate Nastech Agent."'
        in text
    )
    desc = text.splitlines()[1]
    assert len(desc) <= 60

    assert all(s.status in {"ok", "skip"} for s in res.stages)
    by_name = {s.name: s for s in res.stages}
    assert by_name["report"].status == "ok"
    assert by_name["manifest"].status == "ok"




def _pages_workflow_fixture(root, staging=True):
    workflow = root / ".github" / "workflows" / "deploy-site.yml"
    workflow.parent.mkdir(parents=True)
    (root / "scripts").mkdir(parents=True, exist_ok=True)
    (root / "scripts" / "install.sh").write_text("#!/usr/bin/env bash\n")
    body = "      - name: Stage deployment\n        run: |\n"
    if staging:
        body += "          mkdir -p _site/docs\n          cp -r website/build/* _site/docs/\n"
    workflow.write_text(body)
    return workflow


def test_reconcile_pages_workflow_publishes_installer_and_root_redirect(tmp_path):
    root = tmp_path / "branded"
    workflow = _pages_workflow_fixture(root)
    (root / "scripts" / "install.ps1").write_text("# PowerShell\n")

    result = reconcile_tree(str(root))
    text = workflow.read_text()

    assert ".github/workflows/deploy-site.yml" in result.fixed
    assert "cp scripts/install.sh _site/install.sh" in text
    assert "cat > _site/index.html <<'HTML'" in text
    assert "url=./docs/" in text


def test_reconcile_pages_workflow_stages_the_windows_installer_readme_documents(tmp_path):
    """Every README locale tells Windows users to fetch ``.../install.ps1``.

    A staged artifact without that file is a documented 404, so the staging
    step has to copy it beside ``install.sh`` -- and a second pass must not
    copy it twice.
    """
    root = tmp_path / "branded"
    workflow = _pages_workflow_fixture(root)
    (root / "scripts" / "install.ps1").write_text("# PowerShell\n")

    assert reconcile_tree(str(root)).fixed.count(
        ".github/workflows/deploy-site.yml"
    ) == 1
    text = workflow.read_text()
    assert text.count("cp scripts/install.ps1 _site/install.ps1") == 1
    assert text.index("cp scripts/install.sh") < text.index("cp scripts/install.ps1")

    again = reconcile_tree(str(root))
    assert ".github/workflows/deploy-site.yml" not in again.fixed
    assert workflow.read_text() == text


def test_reconcile_pages_workflow_upgrades_a_tree_staged_before_the_windows_copy(
    tmp_path,
):
    """The legacy injection staged only the POSIX installer.

    Re-running the sync on a fork already carrying that block must add the
    Windows copy rather than insert a second whole block.
    """
    root = tmp_path / "branded"
    workflow = _pages_workflow_fixture(root)
    workflow.write_text(
        workflow.read_text()
        + "          cp scripts/install.sh _site/install.sh\n"
        + "          cat > _site/index.html <<'HTML'\n          HTML\n"
    )
    (root / "scripts" / "install.ps1").write_text("# PowerShell\n")

    assert reconcile_tree(str(root)).fixed.count(
        ".github/workflows/deploy-site.yml"
    ) == 1
    text = workflow.read_text()
    assert text.count("cp scripts/install.sh _site/install.sh") == 1
    assert text.count("cp scripts/install.ps1 _site/install.ps1") == 1


def test_reconcile_pages_workflow_skips_a_missing_windows_installer(tmp_path):
    """``cp`` of a file upstream stopped shipping would red the docs deploy.

    The step runs under ``set -euo pipefail``, so the copy is only staged when
    the branded tree really carries the script.
    """
    root = tmp_path / "branded"
    workflow = _pages_workflow_fixture(root)

    assert reconcile_tree(str(root)).fixed.count(
        ".github/workflows/deploy-site.yml"
    ) == 1
    text = workflow.read_text()
    assert "cp scripts/install.sh _site/install.sh" in text
    assert "install.ps1" not in text


def test_reconcile_pages_workflow_stand_down_when_upstream_rewrites_staging(tmp_path):
    root = tmp_path / "branded"
    workflow = _pages_workflow_fixture(root, staging=False)
    (root / "scripts" / "install.ps1").write_text("# PowerShell\n")

    result = reconcile_tree(str(root))
    assert ".github/workflows/deploy-site.yml" not in result.fixed
    assert "install.ps1" not in workflow.read_text()


def test_reconcile_quickstart_hardware_fixture(tmp_path):
    root = tmp_path / "branded"
    test_path = root / "tests" / "nastech_cli" / "test_local_quickstart.py"
    test_path.parent.mkdir(parents=True)
    test_path.write_text(
        "def test_quickstart_runs_all_three_legs(client, monkeypatch, tmp_path):\n"
        "    calls: list[str] = []\n\n"
        "    # Leg 1:\n"
        "    monkeypatch.setattr(\n"
        "        \\\"nastech_cli.local_runtime.binaries.installed_tags\\\", lambda: [])\n\n"
        "def test_quickstart_skips_satisfied_legs(client, monkeypatch):\n"
        "    calls: list[str] = []\n\n"
        "    monkeypatch.setattr(\n"
        "        \\\"nastech_cli.local_runtime.binaries.installed_tags\\\", lambda: [\\\"b10362\\\"])\n"
    )
    result = reconcile_tree(str(root))
    assert result.fixed == ["tests/nastech_cli/test_local_quickstart.py", "tests/pm/test_client_worker_wait.py"]
    text = test_path.read_text()
    assert text.count("100WAYS: hardware-independent quickstart fixture") == 2
    assert text.count("catalog.select_variant") == 2


def test_reconcile_target_ci_compatibility_fixes_are_audited(tmp_path):
    root = tmp_path / "branded"
    website = root / "website"
    paths = root / "ui-tui" / "src" / "domain"
    website.mkdir(parents=True)
    paths.mkdir(parents=True)
    (website / "docusaurus.config.ts").write_text(
        "url: 'https://nastechresearch.github.io',\n"
        "baseUrl: '/docs/',\n"
    )
    (paths / "paths.ts").write_text(
        "if (remaining < 8) {\n"
        "    return shortProject(project, max)\n"
        "}\n"
    )
    runner = root / "scripts" / "run_tests.sh"
    runner.parent.mkdir(parents=True)
    runner.write_text("#!/usr/bin/env bash\n")
    os.chmod(runner, 0o644)
    (root / "eslint.config.shared.mjs").write_text(
        "      'perfectionist/sort-imports': [\n"
        "        'error',\n"
        "      ],\n"
        "      'perfectionist/sort-named-exports': ['error', { order: 'asc', type: 'natural' }],\n"
        "      'perfectionist/sort-named-imports': ['error', { order: 'asc', type: 'natural' }],\n"
    )

    result = reconcile_tree(str(root))

    assert set(result.fixed) >= {
        "scripts/run_tests.sh",
        "website/docusaurus.config.ts",
        "ui-tui/src/domain/paths.ts",
        "eslint.config.shared.mjs",
    }
    assert os.stat(runner).st_mode & 0o111
    docs_config = (website / "docusaurus.config.ts").read_text()
    assert f"url: '{_DOCS_PUBLIC_ORIGIN}'," in docs_config
    assert "url: 'https://nastechresearch.github.io/nastech-agent'," not in docs_config
    assert "baseUrl: '/nastech-agent/docs/'," in docs_config
    assert "return project" in (paths / "paths.ts").read_text()
    lint_config = (root / "eslint.config.shared.mjs").read_text()
    assert "'perfectionist/sort-imports': [\n        'warn'," in lint_config
    assert "'perfectionist/sort-named-exports': ['warn'" in lint_config
    assert "'perfectionist/sort-named-imports': ['warn'" in lint_config


def test_reconcile_plugin_guard_trusted_installer_hosts(tmp_path):
    root = tmp_path / "branded"
    tools = root / "tools"
    tools.mkdir(parents=True)
    target = tools / "plugin_guard_context.py"
    target.write_text(
        "_TRUSTED_INSTALLER_HOSTS = {\n"
        '    "nastechresearch.github.io/nastech-agent", "ollama.com", "bun.sh",\n'
        '    "get.docker.com", "sh.rustup.rs", "deno.land", "astral.sh", "app.factory.ai",\n'
        "}\n"
    )

    assert _reconcile_plugin_guard_trusted_installer_hosts(str(root)) == [
        "tools/plugin_guard_context.py"
    ]
    text = target.read_text()
    assert '"nastechresearch.github.io", "ollama.com", "bun.sh",' in text
    assert '"nastechresearch.github.io/nastech-agent",' not in text

    # Idempotent once the allowlist carries the bare host.
    assert _reconcile_plugin_guard_trusted_installer_hosts(str(root)) == []


def test_reconcile_plugin_guard_trusted_installer_hosts_new_scanner_layout(tmp_path):
    """Upstream moved the allowlist into plugins_install_scan_context.py; retarget it there.

    Regression for PR #201 head 13103f3: the old path is gone, so the rule was a
    no-op and the branded install URL stayed a compound host in the allowlist,
    making test_benign_catalog_shape_installs_safe read ``caution`` instead of
    ``safe`` under fork CI.
    """
    root = tmp_path / "branded"
    cli = root / "nastech_cli"
    cli.mkdir(parents=True)
    target = cli / "plugins_install_scan_context.py"
    target.write_text(
        "_URL_IN_LINE = re.compile(r'https?://([^\\s/\"\\'`)]+)([^\\s\"\\'`)]*)')\n"
        "_TRUSTED_INSTALLER_HOSTS = {\n"
        '    "nastechresearch.github.io/nastech-agent", "ollama.com", "bun.sh",\n'
        '    "get.docker.com", "sh.rustup.rs", "deno.land", "astral.sh", "app.factory.ai",\n'
        "}\n"
    )

    assert _reconcile_plugin_guard_trusted_installer_hosts(str(root)) == [
        "nastech_cli/plugins_install_scan_context.py"
    ]
    text = target.read_text()
    assert '"nastechresearch.github.io", "ollama.com", "bun.sh",' in text
    assert '"nastechresearch.github.io/nastech-agent",' not in text
    # The URL-extraction regex and every other trusted host are untouched.
    assert "_URL_IN_LINE = re.compile" in text
    assert '"get.docker.com", "sh.rustup.rs", "deno.land", "astral.sh", "app.factory.ai",' in text
    assert _reconcile_plugin_guard_trusted_installer_hosts(str(root)) == []


def test_reconcile_plugin_guard_trusted_installer_hosts_both_layouts(tmp_path):
    """If both generations of the scanner file are present, both get fixed."""
    root = tmp_path / "branded"
    old = root / "tools" / "plugin_guard_context.py"
    new = root / "nastech_cli" / "plugins_install_scan_context.py"
    old.parent.mkdir(parents=True)
    new.parent.mkdir(parents=True)
    entry = (
        "_TRUSTED_INSTALLER_HOSTS = {\n"
        '    "nastechresearch.github.io/nastech-agent", "ollama.com", "bun.sh",\n'
        "}\n"
    )
    old.write_text(entry)
    new.write_text(entry)

    assert set(_reconcile_plugin_guard_trusted_installer_hosts(str(root))) == {
        "tools/plugin_guard_context.py",
        "nastech_cli/plugins_install_scan_context.py",
    }
    assert '"nastechresearch.github.io/nastech-agent",' not in old.read_text()
    assert '"nastechresearch.github.io/nastech-agent",' not in new.read_text()
    assert _reconcile_plugin_guard_trusted_installer_hosts(str(root)) == []


def test_reconcile_plugin_guard_trusted_installer_hosts_registered_in_reconcile_tree(tmp_path):
    """reconcile_tree must dispatch the new scanner layout or the scan stays red."""
    root = tmp_path / "branded"
    cli = root / "nastech_cli"
    cli.mkdir(parents=True)
    (cli / "plugins_install_scan_context.py").write_text(
        "_TRUSTED_INSTALLER_HOSTS = {\n"
        '    "nastechresearch.github.io/nastech-agent", "ollama.com", "bun.sh",\n'
        "}\n"
    )
    result = reconcile_tree(str(root))
    assert "nastech_cli/plugins_install_scan_context.py" in result.fixed


def test_reconcile_catalog_redirect_host_test(tmp_path):
    """The fake's ``request.url.host`` is a bare hostname; the domain pass
    rewrote the comparison into the docs compound (host plus path), so the
    redirect test's handler always returned 200 and the refusal it asserts
    never happened. Only the comparison is rewritten back to the bare host --
    the compound stays correct everywhere else in the file.
    """
    root = tmp_path / "branded"
    tests = root / "tests" / "nastech_cli"
    tests.mkdir(parents=True)
    target = tests / "test_plugin_catalog.py"
    target.write_text(
        "def _redirecting_to(target: str, doc: dict):\n"
        "    import httpx\n"
        "\n"
        "    def handler(request):\n"
        '        if request.url.host == "nastechresearch.github.io/nastech-agent":\n'
        '            return httpx.Response(301, headers={"location": target})\n'
        "        return httpx.Response(200, json=doc)\n"
        "    return handler\n"
        "\n"
        "\n"
        "def test_the_docs_host_redirect_to_github_pages_is_followed(tmp_path, monkeypatch):\n"
        "    cache = _fresh_cache(tmp_path, monkeypatch, {\"entries\": [], \"removed\": []})\n"
        "    cache.unlink()\n"
        '    monkeypatch.setattr(pc, "LIVE_CATALOG_URL", '
        '"https://nastechresearch.github.io/nastech-agent/docs/api/plugin-catalog.json")\n'
        '    pages = "https://nastechresearch.github.io/nastech-agent/docs/api/plugin-catalog.json"\n'
        "    _serve_with(monkeypatch, _redirecting_to(pages, {\"entries\": [_entry(\"published\")], \"removed\": []}))\n"
        "\n"
        "\n"
        "def test_a_redirect_off_the_catalog_hosts_is_a_failed_fetch(tmp_path, monkeypatch):\n"
        "    cache = _fresh_cache(tmp_path, monkeypatch, {\"entries\": [], \"removed\": []})\n"
        "    cache.unlink()\n"
        '    monkeypatch.setattr(pc, "LIVE_CATALOG_URL", '
        '"https://nastechresearch.github.io/nastech-agent/docs/api/plugin-catalog.json")\n'
    )

    assert _reconcile_catalog_redirect_host_test(str(root)) == 1
    text = target.read_text()
    assert 'request.url.host == "nastechresearch.github.io"' in text
    assert 'request.url.host == "nastechresearch.github.io/nastech-agent"' not in text
    # the fake answers the final hop by full URL, not by host
    assert "if str(request.url) == target:" in text
    # the followed hop starts on the bare host and lands on the docs URL
    assert '"https://nastechresearch.github.io/docs/api/plugin-catalog.json"' in text
    assert 'pages = "https://nastechresearch.github.io/nastech-agent/docs/api/plugin-catalog.json"' in text
    # the failed-fetch test keeps the full docs URL as its catalog
    assert text.count(
        'LIVE_CATALOG_URL", "https://nastechresearch.github.io/nastech-agent/docs/api/plugin-catalog.json")'
    ) >= 1
    # the real catalog URL keeps its docs path elsewhere in the file
    assert "nastechresearch.github.io/nastech-agent/docs/api/plugin-catalog.json" in text

    # Idempotent once the fake carries the branded shape.
    assert _reconcile_catalog_redirect_host_test(str(root)) == 0


def test_reconcile_sqlite3_cli_refusal_test(tmp_path):
    """The lost-and-found refusal test reads the module-global refusal that the
    same file's import-time ``HAVE_SQLITE3_CLI`` probe cached; on a runner whose
    only sqlite3 CLI carries the WAL-reset bug that cached refusal routes the
    raise through the WAL branch, whose message never names ``.recover``. The
    refusal lookup is pinned empty next to the patched probe, and the file
    imports it inside the function so the patch is seen.
    """
    root = tmp_path / "branded"
    tests = root / "tests" / "nastech_cli"
    tests.mkdir(parents=True)
    target = tests / "test_session_recovery_lost_and_found.py"
    target.write_text(
        "HAVE_SQLITE3_CLI = find_sqlite3_cli() is not None\n"
        "\n"
        "\n"
        "def test_unreadable_schema_without_cli_names_the_sqlite3_requirement(tmp_path, monkeypatch):\n"
        "    source = tmp_path / 'schemaless.db'\n"
        "    import nastech_cli.session_lost_and_found as laf\n"
        "\n"
        "    monkeypatch.setattr(laf, \"find_sqlite3_cli\", lambda: None)\n"
        "    with pytest.raises(SessionRecoverySourceError) as excinfo:\n"
        "        recover_session_database(source, output, allow_partial=True)\n"
        "    assert \".recover\" in str(excinfo.value)\n"
    )

    assert _reconcile_sqlite3_cli_refusal_test(str(root)) == 1
    text = target.read_text()
    assert 'monkeypatch.setattr(laf, "find_sqlite3_cli", lambda: None)' in text
    assert 'monkeypatch.setattr(laf, "find_sqlite3_cli_refusal", lambda: {})' in text
    # The refusal pin sits directly after the probe pin it mirrors.
    probe = text.index('monkeypatch.setattr(laf, "find_sqlite3_cli", lambda: None)')
    refusal = text.index('monkeypatch.setattr(laf, "find_sqlite3_cli_refusal", lambda: {})')
    assert text[probe:refusal].count("\n") <= 4
    # Everything else in the file is untouched.
    assert text.startswith("HAVE_SQLITE3_CLI = find_sqlite3_cli() is not None\n")
    assert text.count("find_sqlite3_cli_refusal") == 1

    # Idempotent once the test carries the pinned refusal.
    assert _reconcile_sqlite3_cli_refusal_test(str(root)) == 0


def test_reconcile_sqlite3_cli_refusal_test_absent_or_moved(tmp_path):
    """A file without the needle, or without the file at all, is a no-op."""
    root = tmp_path / "branded"
    tests = root / "tests" / "nastech_cli"
    tests.mkdir(parents=True)
    (tests / "test_session_recovery_lost_and_found.py").write_text(
        "def test_other(): pass\n"
    )
    assert _reconcile_sqlite3_cli_refusal_test(str(root)) == 0
    assert _reconcile_sqlite3_cli_refusal_test(str(tmp_path / "empty")) == 0


def test_serve_handler_ledger_rows_follow_the_renamed_sort(tmp_path):
    """The generator sorts rows by ``(kind is rpc, handler)``; the rename moves
    ``/api/hermes/update`` rows past ``/api/m*`` without re-sorting the JSON,
    and the ledger test refuses the stale render. The rows' facts stay
    untouched -- only the rendered order is regenerated.
    """
    root = tmp_path / "branded"
    tests = root / "tests" / "nastech_cli"
    tests.mkdir(parents=True)
    target = tests / "serve_handler_ledger.json"
    stale = (
        '{\n'
        ' "counts": {"http": {"undecided": 2}, "rpc": {"undecided": 1}},\n'
        ' "decisions": ["undecided"],\n'
        ' "generated_by": "scripts/gen_serve_handler_ledger.py",\n'
        ' "handlers": [\n'
        '  {"current_path": "b", "decision": "undecided", "handler": "GET /api/nastech/update/check", '
        '"kind": "http", "ref": ""},\n'
        '  {"current_path": "a", "decision": "undecided", "handler": "GET /api/host/identity", '
        '"kind": "http", "ref": ""},\n'
        '  {"current_path": "c", "decision": "undecided", "handler": "POST /api/model/set", '
        '"kind": "http", "ref": ""},\n'
        '  {"current_path": "d", "decision": "undecided", "handler": "gateway.ping2", "kind": "rpc", "ref": ""}\n'
        ' ],\n'
        ' "refs": "#145171 (EP-1)"\n'
        '}\n'
    )
    target.write_text(stale)

    assert _reconcile_serve_handler_ledger(str(root)) == 1
    text = target.read_text()
    # the renamed row moved past POST /api/model/set, per the generator's key
    assert text.index('"GET /api/host/identity"') < text.index('"GET /api/nastech/update/check"')
    assert text.index('"GET /api/nastech/update/check"') < text.index('"POST /api/model/set"')
    # rpc rows still sort after every http row, and rows keep their facts
    assert text.index('"POST /api/model/set"') < text.index('"gateway.ping2"')
    assert '"current_path": "b"' in text
    import json as _json
    data = _json.loads(text)
    assert data["counts"] == {"http": {"undecided": 3}, "rpc": {"undecided": 1}}
    assert data["refs"] == "#145171 (EP-1)"

    # Idempotent once the rows are in the generator's order.
    assert _reconcile_serve_handler_ledger(str(root)) == 0
    assert target.read_text() == text


def test_gateway_contract_openrpc_resorts_renamed_schema_keys(tmp_path):
    """Branding renames a ``$defs`` key in place; the generator re-sorts it.

    ``HermesUsageBar`` -> ``NastechUsageBar`` used to sort before
    ``NoticePayload`` (H < N) but now sorts after it (Na < No).  The committed
    artifact keeps the old slot and ``test_generated_files_are_current`` sees
    a byte-stale file.  Only key order is rebuilt; every schema's facts stay.
    """
    import json as _json

    root = tmp_path / "branded"
    target = root / "apps" / "shared" / "src" / "gateway-contract.openrpc.json"
    target.parent.mkdir(parents=True)
    doc = {
        "openrpc": "1.3.2",
        "components": {
            "schemas": {
                "NoticePayload": {"title": "NoticePayload"},
                "NastechUsageBar": {"title": "NastechUsageBar"},
                "ConnectorErrorReason": {"type": "string", "enum": ["a"]},
                "NastechUsageDollars": {"title": "NastechUsageDollars"},
            }
        },
    }
    # The stale render mirrors the generator's json.dumps(indent=2) spelling.
    target.write_text(_json.dumps(doc, indent=2, sort_keys=False) + "\n", encoding="utf-8")

    assert _reconcile_gateway_contract_openrpc(str(root)) == 1
    text = target.read_text(encoding="utf-8")
    keys = list(_json.loads(text)["components"]["schemas"])
    # Nastech* keys belong before Notice* now; ConnectorErrorReason stays last.
    assert keys == [
        "NastechUsageBar",
        "NastechUsageDollars",
        "NoticePayload",
        "ConnectorErrorReason",
    ]
    # The renderer's exact spelling is preserved, so the test's regeneration
    # equals the committed bytes.
    assert text == _json.dumps(_json.loads(text), indent=2, sort_keys=False) + "\n"
    assert _json.loads(text)["openrpc"] == "1.3.2"

    # Idempotent once the keys are in generator order.
    assert _reconcile_gateway_contract_openrpc(str(root)) == 0
    assert target.read_text(encoding="utf-8") == text


def test_gateway_contract_openrpc_ignores_missing_or_malformed(tmp_path):
    root = tmp_path / "branded"
    target = root / "apps" / "shared" / "src" / "gateway-contract.openrpc.json"
    assert _reconcile_gateway_contract_openrpc(str(root)) == 0
    target.parent.mkdir(parents=True)
    target.write_text("not json", encoding="utf-8")
    assert _reconcile_gateway_contract_openrpc(str(root)) == 0
    assert target.read_text(encoding="utf-8") == "not json"


def test_reconcile_plugin_guard_leaves_install_paths_untouched(tmp_path):
    root = tmp_path / "branded"
    tools = root / "tools"
    tools.mkdir(parents=True)
    target = tools / "plugin_guard_context.py"
    original = 'url = "https://nastechresearch.github.io/nastech-agent/install.sh"\n'
    target.write_text(original)

    # A docs/install URL keeps the path form and must not be rewritten; only the
    # trusted-installer allowlist entry collapses to the bare host.
    assert _reconcile_plugin_guard_trusted_installer_hosts(str(root)) == []
    assert target.read_text() == original


def test_reconcile_docusaurus_site_config_subpath_url_collapses(tmp_path):
    root = tmp_path / "branded"
    website = root / "website"
    website.mkdir(parents=True)
    target = website / "docusaurus.config.ts"
    target.write_text(
        "url: 'https://nastechresearch.github.io/nastech-agent',\n"
        "baseUrl: '/docs/',\n"
    )

    # The fork serves docs at the project path /nastech-agent/docs/ (Pages
    # project site); Docusaurus 3.10 rejects a sub-path inside `url`, so the
    # reconcile collapses the branded origin to the bare Pages host and moves
    # the project path into baseUrl.
    assert _reconcile_docusaurus_site_config(str(root)) == 1
    text = target.read_text()
    assert f"url: '{_DOCS_PUBLIC_ORIGIN}'," in text
    assert "url: 'https://nastechresearch.github.io/nastech-agent'," not in text
    assert "baseUrl: '/nastech-agent/docs/'," in text
    assert "baseUrl: '/docs/'," not in text

    # Idempotent once the config carries the project-pages contract.
    assert _reconcile_docusaurus_site_config(str(root)) == 0


_ALGOLIA_CONFIG = (
    "    algolia: {\n"
    "      appId: '2JLBVEYZN5',\n"
    "      apiKey: '9629ec26628d1a126535fd5ef408990d',\n"
    "      indexName: 'hermes docs',\n"
    "      contextualSearch: true,\n"
    "    },\n"
)


def _algolia_tree(tmp_path):
    root = tmp_path / "branded"
    website = root / "website"
    website.mkdir(parents=True)
    target = website / "docusaurus.config.ts"
    target.write_text(_ALGOLIA_CONFIG)
    return root, target


def test_reconcile_algolia_docsearch_credentials_rewrites_full_triple(tmp_path, monkeypatch):
    root, target = _algolia_tree(tmp_path)
    monkeypatch.setenv("HUNDREDWAYS_ALGOLIA_APP_ID", "OWNAPP123")
    monkeypatch.setenv("HUNDREDWAYS_ALGOLIA_SEARCH_KEY", "ownersearchonlykey")
    monkeypatch.setenv("HUNDREDWAYS_ALGOLIA_INDEX_NAME", "nastech docs")

    assert _reconcile_algolia_docsearch_credentials(str(root)) == 1
    text = target.read_text()
    assert "appId: 'OWNAPP123'," in text
    assert "apiKey: 'ownersearchonlykey'," in text
    assert "indexName: 'nastech docs'," in text
    assert "contextualSearch: true," in text  # unrelated key preserved
    assert "2JLBVEYZN5" not in text
    assert "hermes docs" not in text

    # Idempotent once the triple matches.
    assert _reconcile_algolia_docsearch_credentials(str(root)) == 0


def test_reconcile_algolia_docsearch_credentials_noop_without_full_triple(tmp_path, monkeypatch):
    root, target = _algolia_tree(tmp_path)
    monkeypatch.delenv("HUNDREDWAYS_ALGOLIA_APP_ID", raising=False)
    monkeypatch.delenv("HUNDREDWAYS_ALGOLIA_SEARCH_KEY", raising=False)
    monkeypatch.delenv("HUNDREDWAYS_ALGOLIA_INDEX_NAME", raising=False)

    # Nothing configured: inherited triple is left untouched.
    assert _reconcile_algolia_docsearch_credentials(str(root)) == 0
    assert target.read_text() == _ALGOLIA_CONFIG

    # A partial triple would split app/key/index, so it is ignored too.
    monkeypatch.setenv("HUNDREDWAYS_ALGOLIA_APP_ID", "OWNAPP123")
    monkeypatch.setenv("HUNDREDWAYS_ALGOLIA_SEARCH_KEY", "ownersearchonlykey")
    assert _reconcile_algolia_docsearch_credentials(str(root)) == 0
    assert target.read_text() == _ALGOLIA_CONFIG


def test_reconcile_algolia_docsearch_credentials_ignores_malformed_value(tmp_path, monkeypatch):
    root, target = _algolia_tree(tmp_path)
    monkeypatch.setenv("HUNDREDWAYS_ALGOLIA_APP_ID", "OWN'APP")
    monkeypatch.setenv("HUNDREDWAYS_ALGOLIA_SEARCH_KEY", "ownersearchonlykey")
    monkeypatch.setenv("HUNDREDWAYS_ALGOLIA_INDEX_NAME", "nastech docs")

    # A quote in a value would break the generated TS string literal; safer to
    # leave the inherited triple intact than to write invalid config.
    assert _reconcile_algolia_docsearch_credentials(str(root)) == 0
    assert target.read_text() == _ALGOLIA_CONFIG


# The Docs Search Monitor's live probe, as the branded tree carries it today.
# The fixture is byte-identical to the fork's website/scripts/
# check-live-search.mjs (its lines 145-172 are byte-identical to upstream), so
# the anchors pinned below are the ones the reconcile reads on a real sync.
_DOCS_SEARCH_FIXTURE = os.path.join(os.path.dirname(__file__), "fixtures", "docs_search")
_DOCS_SEARCH_REL = "website/scripts/check-live-search.mjs"
_DOCS_SEARCH_URL = "https://nastechresearch.github.io/nastech-agent/docs"

# Pre-image: the probe clicks the server-rendered button the moment
# ``domcontentloaded`` fired, with no mount gate between the two lines.
_DOCS_SEARCH_PRE_ANCHOR = (
    "    await page.goto(`${DOCS_URL}/`, "
    "{ waitUntil: 'domcontentloaded', timeout: 30_000 });\n"
    "    await page.locator('.DocSearch-Button').first()"
    ".click({ timeout: 20_000 });\n"
)

# Post-image: the same click, now behind a wait for the mounted render's
# ``<kbd>`` hint, bounded by the file's own REQUEST_TIMEOUT_MS.  Every timeout
# in it is the one upstream wrote -- the gate only adds a line.
_DOCS_SEARCH_POST_ANCHOR = (
    "    await page.goto(`${DOCS_URL}/`, "
    "{ waitUntil: 'domcontentloaded', timeout: 30_000 });\n"
    "    // The server render carries this button, but on a cold Pages CDN\n"
    "    // DocSearch mounts its handler seconds later, and a click before\n"
    "    // that is dropped: .DocSearch-Input is then never created and the\n"
    "    // fill below times out.  The <kbd> hints inside\n"
    "    // .DocSearch-Button-Keys exist only in the mounted render, so\n"
    "    // waiting for one is the readiness a visitor already has.  A site\n"
    "    // that never hydrates still fails here, red.\n"
    "    await page.locator('.DocSearch-Button-Keys kbd').first()"
    ".waitFor({ timeout: REQUEST_TIMEOUT_MS });\n"
    "    await page.locator('.DocSearch-Button').first()"
    ".click({ timeout: 20_000 });\n"
)


def _live_search_probe_source():
    with open(
        os.path.join(_DOCS_SEARCH_FIXTURE, "check-live-search.pre.mjs"), encoding="utf-8"
    ) as fh:
        return fh.read()


def _write_live_search_probe(root, text):
    scripts = root / "website" / "scripts"
    scripts.mkdir(parents=True)
    probe = scripts / "check-live-search.mjs"
    probe.write_text(text, encoding="utf-8")
    return probe


def test_reconcile_docs_search_hydration_gate(tmp_path):
    """The probe must not click the docs search button before it is mounted."""
    pre = _live_search_probe_source()
    assert pre.count(_DOCS_SEARCH_PRE_ANCHOR) == 1, "the anchor is one exact place"

    root = tmp_path / "branded"
    probe = _write_live_search_probe(root, pre)
    assert _reconcile_docs_search_hydration_gate(str(root)) is True

    text = probe.read_text(encoding="utf-8")
    expected = pre.replace(_DOCS_SEARCH_PRE_ANCHOR, _DOCS_SEARCH_POST_ANCHOR, 1)
    # Byte-for-byte: the gate is the only change the rule makes to the probe.
    assert text == expected
    assert text.count(_DOCS_SEARCH_POST_ANCHOR) == 1, "the replacement is one place"
    assert _DOCS_SEARCH_PRE_ANCHOR not in text
    # No guard moved: the click, the fill, the hit wait and the goto budgets.
    assert ".click({ timeout: 20_000 });" in text
    assert ".fill(QUERIES[0], { timeout: 10_000 });" in text
    assert ".waitFor({ timeout: 15_000 });" in text
    assert "timeout: 30_000 });" in text
    assert "PROBE_DEADLINE_MS = 240_000;" in text

    # Fixed point: the gate line marks the patched file, so a second pass is a
    # no-op rather than a second wait.
    assert _reconcile_docs_search_hydration_gate(str(root)) is False
    assert probe.read_text(encoding="utf-8") == text


def test_reconcile_docs_search_hydration_gate_skips_missing_file(tmp_path):
    assert _reconcile_docs_search_hydration_gate(str(tmp_path)) is False


def test_reconcile_docs_search_hydration_gate_flags_a_moved_anchor(tmp_path):
    """A probe that no longer clicks straight after the goto must stop the sync.

    Returning ``False`` here would be the same return as "already gated", so the
    fork would ship an ungated monitor and the only sign would be the next red
    Docs Search run -- the failure mode this rule exists to prevent.
    """
    pre = _live_search_probe_source()
    mutated = pre.replace(
        "{ waitUntil: 'domcontentloaded', timeout: 30_000 }",
        "{ waitUntil: 'networkidle', timeout: 60_000 }",
    )
    root = tmp_path / "branded"
    probe = _write_live_search_probe(root, mutated)

    with pytest.raises(DocsSearchHydrationGateError) as excinfo:
        _reconcile_docs_search_hydration_gate(str(root))
    # The raise carries the evidence, so the stop is arguable at sync time.
    assert "run 40211574851" in str(excinfo.value)
    assert "locator.fill: Timeout 10000ms exceeded" in str(excinfo.value)
    assert probe.read_text(encoding="utf-8") == mutated

    with pytest.raises(DocsSearchHydrationGateError):
        reconcile_tree(str(root))


def test_reconcile_docs_search_hydration_gate_yields_to_upstreams_own_fix(tmp_path):
    """Upstream's ``checkBrowser`` now clicks inside a
    ``while (!(await input.isVisible()))`` loop under a 30 s deadline -- the
    same cure this gate applied, from the source project's side.  A tree
    branded from that shape needs no gate, and raising on it would stop every
    sync until someone retargets an anchor there is nothing left to retarget.
    """
    root = tmp_path / "branded"
    probe = _write_live_search_probe(root, (
        "async function checkBrowser() {\n"
        "  try {\n"
        "    await page.goto(`${DOCS_URL}/`, { waitUntil: 'domcontentloaded', timeout: 30_000 });\n"
        "    const input = page.locator('.DocSearch-Input');\n"
        "    const deadline = Date.now() + 30_000;\n"
        "    while (!(await input.isVisible())) {\n"
        "      if (Date.now() > deadline) {\n"
        "        fail('search button never opened the search modal within 30s');\n"
        "        return;\n"
        "      }\n"
        "      await page.locator('.DocSearch-Button').first().click({ timeout: 20_000 });\n"
        "      await input.waitFor({ state: 'visible', timeout: 2_000 }).catch(() => {});\n"
        "    }\n"
        "    await input.fill(QUERIES[0], { timeout: 10_000 });\n"
        "  } finally {\n"
        "    await browser.close();\n"
        "  }\n"
        "}\n"
    ))

    assert _reconcile_docs_search_hydration_gate(str(root)) is False
    text = probe.read_text(encoding="utf-8")
    assert "DocSearch-Button-Keys kbd" not in text   # no gate injected
    assert "while (!(await input.isVisible())) {" in text


def test_reconcile_tree_gates_the_probe_after_the_domain_rewrite(tmp_path):
    """The gate runs after branding, and is recorded as a reconciled path."""
    root = tmp_path / "branded"
    probe = _write_live_search_probe(root, _live_search_probe_source())

    result = reconcile_tree(str(root))
    assert _DOCS_SEARCH_REL in result.fixed
    text = probe.read_text(encoding="utf-8")
    assert _DOCS_SEARCH_POST_ANCHOR in text

    source = open(
        sys.modules[_reconcile_docs_search_hydration_gate.__module__].__file__,
        encoding="utf-8",
    ).read()
    dispatch = source.split("def reconcile_tree", 1)[1].split("\ndef ", 1)[0]
    # ``_reconcile_domains`` is what gives this file its Pages ``DOCS_URL``; the
    # gate is a site-specific reference a global brand rule cannot decide, so it
    # has to be derived from the text that rewrite produced.
    assert dispatch.index("_reconcile_domains(") < dispatch.index(
        "_reconcile_docs_search_hydration_gate("
    )


def _run_live_search_probe(tmp_path, *, gated, hydrated):
    """Run the generated probe under node, with the world modelled outside it.

    Only two things are stubbed, both outside the script: ``fetch`` (preloaded
    with ``node --require``, so nothing reaches GitHub Pages or Algolia) and the
    browser driver (resolved through the probe's own
    ``createRequire(PLAYWRIGHT_DIR)`` seam, and switched between the measured
    mounted render and the measured server render).  The script itself is the
    engine's output, byte for byte, and its exit code, its failure reason and
    the timeouts it passes to every locator are what these tests read.
    """
    node = shutil.which("node")
    if node is None:
        pytest.skip("node is not available")

    root = tmp_path / "branded"
    probe = _write_live_search_probe(root, _live_search_probe_source())
    if gated:
        assert _reconcile_docs_search_hydration_gate(str(root)) is True

    calls = tmp_path / "calls.jsonl"
    calls.write_text("", encoding="utf-8")
    env = {
        **os.environ,
        "DOCS_URL": _DOCS_SEARCH_URL,
        "PLAYWRIGHT_DIR": os.path.join(_DOCS_SEARCH_FIXTURE, "pw"),
        "STUB_HYDRATED": "1" if hydrated else "0",
        "STUB_CALL_LOG": str(calls),
    }
    env.pop("GITHUB_ACTIONS", None)
    env.pop("GITHUB_STEP_SUMMARY", None)
    proc = subprocess.run(
        [
            node,
            "--require",
            os.path.join(_DOCS_SEARCH_FIXTURE, "net-stub.cjs"),
            str(probe),
        ],
        cwd=tmp_path,
        env=env,
        capture_output=True,
        text=True,
        timeout=120,
    )
    return {
        "code": proc.returncode,
        "out": proc.stdout,
        "err": proc.stderr,
        "calls": [json.loads(line) for line in calls.read_text(encoding="utf-8").splitlines()],
    }


def test_ungated_probe_crashes_on_the_never_hydrating_site(tmp_path):
    """The harness reproduces run 40211574851 before it proves the fix.

    The click resolves, the fill dies, and the last step of the monitor is red:
    that is the measured failing state, so a green result on the gated probe
    below cannot be an artefact of the double.
    """
    result = _run_live_search_probe(tmp_path, gated=False, hydrated=False)

    assert result["code"] == 1
    assert "browser check crashed: locator.fill: Timeout 10000ms exceeded." in result["err"]
    assert [c["op"] for c in result["calls"]] == ["goto", "click", "fill", "close"]


def test_never_hydrating_site_still_crashes_the_probe_red(tmp_path):
    """The gate is a hard await: a site that never mounts DocSearch still fails.

    Nothing was weakened to make the fork green -- the wait is a plain ``await``
    inside ``checkBrowser``, so its rejection escapes exactly as the fill's did,
    the browser is still closed in the ``finally``, and the probe still exits 1
    with a reason naming the real cause and its own budget.
    """
    result = _run_live_search_probe(tmp_path, gated=True, hydrated=False)

    assert result["code"] == 1
    assert "browser check crashed: locator.waitFor: Timeout 20000ms exceeded." in result["err"]
    # The gate fires before the click, so the dropped click never happens.
    assert [c.get("timeout") for c in result["calls"]] == [30_000, 20_000, None]
    assert [c["op"] for c in result["calls"]] == ["goto", "waitFor", "close"]
    assert not any(c["sel"] == ".DocSearch-Button" for c in result["calls"])


def test_hydrating_site_passes_with_every_budget_untouched(tmp_path):
    """The mounted render goes green, and each step keeps upstream's timeout."""
    result = _run_live_search_probe(tmp_path, gated=True, hydrated=True)

    assert result["code"] == 0, result["err"]
    assert 'ok   browser: search modal lists 5 results for "telegram"' in result["out"]
    assert [(c["sel"], c["op"], c.get("timeout")) for c in result["calls"]] == [
        ("page", "goto", 30_000),
        (".DocSearch-Button-Keys kbd", "waitFor", 20_000),
        (".DocSearch-Button", "click", 20_000),
        (".DocSearch-Input", "fill", 10_000),
        (".DocSearch-Hit", "waitFor", 15_000),
        ("browser", "close", None),
    ]


def test_reconcile_prompt_surface_snapshot(tmp_path):
    root = tmp_path / "branded"
    snap = root / "tests" / "fixtures" / "prompt_surface"
    prompts = snap / "prompts"
    tools = snap / "tools"
    prompts.mkdir(parents=True)
    tools.mkdir(parents=True)

    stable = "System prompt header.\nBe helpful.\n"
    context = "Context block.\n"
    volatile = (
        "# installed skills\n"
        "  software-development:\n"
        "    - github: GitHub via gh CLI: PRs, issues, reviews, repos, auth.\n"
        "    - nastech-agent-skill-authoring: Author in-repo SKILL.md files: frontmatter and structure.\n"
        "    - inspecting-nastech-desktop-dom: Read the live Nastech desktop DOM/CSS over CDP.\n"
        "  autonomous-ai-agents:\n"
        "    - nastech-agent: Use, configure, theme, extend, and orchestrate Nastech Agent.\n"
    )
    (prompts / "cli.claude.txt").write_text(
        "===== stable =====\n"
        f"{stable}\n\n"
        "===== context =====\n"
        f"{context}\n\n"
        "===== volatile =====\n"
        f"{volatile}\n",
        encoding="utf-8",
    )
    tool_schema = {
        "name": "frobnicate",
        "description": "Do things.",
        "parameters": {"type": "object", "properties": {}},
    }
    (tools / "frobnicate.json").write_text(
        json.dumps(tool_schema, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    (snap / "surfaces.json").write_text(
        json.dumps(
            {
                "cli.claude": {
                    # Stale token counts: branding moved the text but upstream
                    # numbers were never folded back (the engine's signature).
                    "prompt_tokens": {"context": 3, "stable": 3, "volatile": 3},
                    "tool_tokens": 3,
                    "tools": ["frobnicate"],
                }
            },
            indent=2,
            sort_keys=True,
        )
        + "\n",
        encoding="utf-8",
    )

    changed = _reconcile_prompt_surface_snapshot(str(root))
    assert changed == [
        "tests/fixtures/prompt_surface/prompts/cli.claude.txt",
        "tests/fixtures/prompt_surface/surfaces.json",
    ]

    text = (prompts / "cli.claude.txt").read_text(encoding="utf-8")
    assert _SKILL_DESC_FULL_NEW in text
    assert _SKILL_DESC_FULL_OLD not in text
    assert text.index("    - inspecting-nastech-desktop-dom:") < text.index(
        "    - nastech-agent-skill-authoring:"
    )

    expected_volatile = (
        "# installed skills\n"
        "  software-development:\n"
        "    - github: GitHub via gh CLI: PRs, issues, reviews, repos, auth.\n"
        "    - inspecting-nastech-desktop-dom: Read the live Nastech desktop DOM/CSS over CDP.\n"
        "    - nastech-agent-skill-authoring: Author in-repo SKILL.md files: frontmatter and structure.\n"
        "  autonomous-ai-agents:\n"
        f"    - nastech-agent: {_SKILL_DESC_FULL_NEW}.\n"
    )
    expected = {
        "cli.claude": {
            # The renderer's own length formulas (scripts/ci/prompt_surface.py
            # _write_snapshot): len(tier)//4 and len(json.dumps(tools,
            # sort_keys=True))//4, reproduced from the corrected prompt text.
            "prompt_tokens": {
                "context": len(context) // 4,
                "stable": len(stable) // 4,
                "volatile": len(expected_volatile) // 4,
            },
            "tool_tokens": len(json.dumps({"frobnicate": tool_schema}, sort_keys=True)) // 4,
            "tools": ["frobnicate"],
        }
    }
    assert json.loads((snap / "surfaces.json").read_text(encoding="utf-8")) == expected

    # Idempotent once the snapshot carries the branded render.
    assert _reconcile_prompt_surface_snapshot(str(root)) == []


# ---------------------------------------------------------------------------
# Brand-length guard on set_theme's catalog line (candidate 7f790c348, upstream
# 5894e750c3; jobs 120743383196 and 120743383269).
# ---------------------------------------------------------------------------

# tools/set_theme_tool.py's first sentence as upstream ships it, and the same string after
# the brand map.  The measured delta is what the rule exists for, so it is pinned here rather
# than derived from the rule's own needles.
_UPSTREAM_SET_THEME_SENTENCE = (
    "Change how the Hermes desktop app looks: accent colour, light/dark mode, layout."
)
_BRANDED_SET_THEME_SENTENCE = _UPSTREAM_SET_THEME_SENTENCE.replace("Hermes", "Nastech")


def _clip_like_short_desc(text: str, max_chars: int = _SET_THEME_CATALOG_BUDGET) -> str:
    """``tools/tool_search_catalog._short_desc``'s clip, mirrored on one already-extracted sentence.

    Same arithmetic as upstream: over budget, cut at ``max_chars``, drop the trailing partial
    word, strip ``,;: `` and append the ellipsis the fork's guard forbids.
    """
    if len(text) <= max_chars:
        return text
    clipped = text[:max_chars]
    clipped = clipped.rsplit(" ", 1)[0] if " " in clipped else clipped
    return clipped.rstrip(",;: ") + "…"


def _set_theme_source(*, sentence: str = _BRANDED_SET_THEME_SENTENCE) -> str:
    return (
        "SET_THEME_SCHEMA = {\n"
        '    "name": "set_theme",\n'
        '    "description": (\n'
        f'        "{sentence} Pass the values "\n'
        '        "to apply them now; the result says what was applied."\n'
        "    ),\n"
        '    "parameters": {"type": "object", "properties": {}},\n'
        "}\n"
    )


def _set_theme_tree(tmp_path, *, sentence: str = _BRANDED_SET_THEME_SENTENCE):
    """A branded tree: the real source file plus a snapshot that quotes the same sentence."""
    root = tmp_path / "branded"
    (root / "tools").mkdir(parents=True)
    source = _set_theme_source(sentence=sentence)
    (root / "tools" / "set_theme_tool.py").write_text(source, encoding="utf-8")
    snap_tools = root / "tests" / "fixtures" / "prompt_surface" / "tools"
    snap_tools.mkdir(parents=True)
    listing = (
        "Search the tool catalog.\n"
        f"- set_theme: {sentence}\n"
        "- show_tip: Point at one desktop UI element with a small arrow bubble "
        "(no dimming or tour)."
    )
    (snap_tools / "tool_search.desktop.claude.json").write_text(
        json.dumps(
            {"name": "tool_search", "description": listing, "parameters": {}},
            indent=2,
            sort_keys=True,
            ensure_ascii=False,
        )
        + "\n",
        encoding="utf-8",
    )
    return root


def test_branding_pushes_the_sentence_over_the_catalog_budget():
    """The whole bug in two numbers: upstream fits, the brand does not."""
    assert len(_UPSTREAM_SET_THEME_SENTENCE) == _SET_THEME_CATALOG_BUDGET
    assert len(_BRANDED_SET_THEME_SENTENCE) == _SET_THEME_CATALOG_BUDGET + 1
    assert not _clip_like_short_desc(_UPSTREAM_SET_THEME_SENTENCE).endswith("…")
    assert _clip_like_short_desc(_BRANDED_SET_THEME_SENTENCE).endswith("…")


def test_reconcile_set_theme_catalog_line(tmp_path):
    """Shorten the branded sentence so the catalog line stays whole, in both files."""
    root = _set_theme_tree(tmp_path)

    changed = _reconcile_set_theme_catalog_line(str(root))
    assert changed == [
        _SET_THEME_SOURCE_REL,
        "tests/fixtures/prompt_surface/tools/tool_search.desktop.claude.json",
    ]

    text = (root / "tools" / "set_theme_tool.py").read_text(encoding="utf-8")
    assert _SET_THEME_SHORT in text
    assert _SET_THEME_LONG not in text
    compile(text, str(root / "tools" / "set_theme_tool.py"), "exec")

    snapshot = (
        root / "tests" / "fixtures" / "prompt_surface" / "tools" / "tool_search.desktop.claude.json"
    )
    listing = json.loads(snapshot.read_text(encoding="utf-8"))["description"]
    assert _SET_THEME_LONG not in listing
    line = next(row for row in listing.splitlines() if row.startswith("- set_theme: "))
    sentence = line[len("- set_theme: ") :]
    assert sentence == _SET_THEME_SHORT + " accent colour, light/dark mode, layout."
    assert len(sentence) <= _SET_THEME_CATALOG_BUDGET
    # The guard that was red: no catalog line may be clipped.
    assert not _clip_like_short_desc(sentence).endswith("…")

    # Idempotent: the shortened form is what the render now produces.
    assert _reconcile_set_theme_catalog_line(str(root)) == []


def test_reconcile_set_theme_catalog_line_skips_absent_files(tmp_path):
    assert _reconcile_set_theme_catalog_line(str(tmp_path)) == []


def test_reconcile_set_theme_catalog_line_leaves_a_short_line_alone(tmp_path):
    """Upstream rewording that already fits is a no-op, not a raise."""
    short = "Change how the Nastech desktop looks: accent colour, light/dark mode, layout."
    root = _set_theme_tree(tmp_path, sentence=short)

    assert _reconcile_set_theme_catalog_line(str(root)) == []


def test_reconcile_set_theme_catalog_line_flags_a_reworded_description(tmp_path):
    """A sentence this rule cannot see is a sync-time error, not a red fork lane days later."""
    root = tmp_path / "branded"
    (root / "tools").mkdir(parents=True)
    reworded = "Restyle the desktop in Nastech: pick an accent, mode and layout."
    (root / "tools" / "set_theme_tool.py").write_text(
        _set_theme_source(sentence=reworded),
        encoding="utf-8",
    )

    with pytest.raises(SetThemeCatalogLineError):
        _reconcile_set_theme_catalog_line(str(root))
    with pytest.raises(SetThemeCatalogLineError):
        reconcile_tree(str(root))


def test_reconcile_tree_registers_set_theme_catalog_line(tmp_path):
    """The rule actually runs inside ``reconcile_tree``."""
    root = _set_theme_tree(tmp_path)

    result = reconcile_tree(str(root))
    assert _SET_THEME_SOURCE_REL in result.fixed
    assert "tests/fixtures/prompt_surface/tools/tool_search.desktop.claude.json" in result.fixed
    assert _SET_THEME_LONG not in (root / "tools" / "set_theme_tool.py").read_text(encoding="utf-8")


def test_set_theme_line_is_shortened_before_the_surface_counts(tmp_path):
    """Ordering: ``surfaces.json`` counts the tool schemas on disk, so the rewrite must precede it.

    The fork's ``test_committed_prompt_surface_is_current`` byte-compares a fresh render against
    the manifest.  If the manifest is computed before the sentence is shortened it describes the
    pre-fix text and reports ``stale: surfaces.json`` -- which is the second red this rule clears.
    """
    root = _set_theme_tree(tmp_path)
    snap = root / "tests" / "fixtures" / "prompt_surface"
    prompts = snap / "prompts"
    prompts.mkdir(parents=True)
    stable = "System prompt header.\nBe helpful.\n"
    (prompts / "desktop.claude.txt").write_text("===== stable =====\n" + stable, encoding="utf-8")
    tools_dir = snap / "tools"
    long_schema = json.loads(
        (tools_dir / "tool_search.desktop.claude.json").read_text(encoding="utf-8")
    )
    stale_count = len(json.dumps({"tool_search": long_schema}, sort_keys=True)) // 4
    (snap / "surfaces.json").write_text(
        json.dumps(
            {
                "desktop.claude": {
                    "prompt_tokens": {"stable": len(stable) // 4},
                    "tool_tokens": stale_count,
                    "tools": ["tool_search"],
                }
            },
            indent=2,
            sort_keys=True,
        )
        + "\n",
        encoding="utf-8",
    )

    result = reconcile_tree(str(root))
    assert "tests/fixtures/prompt_surface/surfaces.json" in result.fixed
    manifest = json.loads((snap / "surfaces.json").read_text(encoding="utf-8"))
    fixed_schema = json.loads(
        (tools_dir / "tool_search.desktop.claude.json").read_text(encoding="utf-8")
    )
    expected = len(json.dumps({"tool_search": fixed_schema}, sort_keys=True)) // 4
    assert manifest["desktop.claude"]["tool_tokens"] == expected
    # Reordering the two rules would leave the manifest describing the clipped-brand text.
    assert expected != stale_count


def test_reconcile_drop_vercel_deploy_job(tmp_path):
    root = tmp_path / "branded"
    wf = root / ".github" / "workflows"
    wf.mkdir(parents=True)
    target = wf / "deploy-site.yml"
    target.write_text(
        "name: Deploy Site\n"
        "jobs:\n"
        "  deploy-vercel:\n"
        "    # Triggered automatically on release publish (production cuts) and\n"
        "    # manually via `gh workflow run deploy-site.yml` when an out-of-band\n"
        "    # main commit needs to ship live before the next release tag \u2014 e.g.\n"
        "    # a skills-index PR that doesn't touch website/** paths and so\n"
        "    # doesn't auto-deploy via the deploy-docs path.\n"
        "    if: github.event_name == 'release' || github.event_name == 'workflow_dispatch'\n"
        "    runs-on: ubuntu-latest\n"
        "    timeout-minutes: 30\n"
        "    steps:\n"
        "      - name: Trigger Vercel Deploy\n"
        '        run: curl -fsS --retry 3 --retry-delay 10 -X POST "${{ secrets.VERCEL_DEPLOY_HOOK }}"\n'
        "\n"
        "  deploy-docs:\n"
        "    runs-on: ubuntu-latest\n"
    )

    assert _reconcile_drop_vercel_deploy_job(str(root)) == 1
    text = target.read_text()
    assert "deploy-vercel" not in text
    assert "VERCEL_DEPLOY_HOOK" not in text
    assert "deploy-docs:" in text
    assert text.startswith("name: Deploy Site\njobs:\n  deploy-docs:\n")

    # Idempotent once the job is gone.
    assert _reconcile_drop_vercel_deploy_job(str(root)) == 0


def test_reconcile_anon_surface_copy_neutralizes_chat_copy(tmp_path):
    candidate = tmp_path / "candidate"
    root = candidate / "nastech_cli"
    root.mkdir(parents=True)
    (root / "anon_sign_in.py").write_text(
        'UPGRADE_REASON_COPY = {\n'
        '    "user_declined": "No problem, you\'re still on the free Nastech service. Sign in whenever you\'re ready.",\n'
        '}\n'
        'UPGRADE_SERVICE_BUSY = ("Signing in couldn\'t finish because the Nastech service is busy. "\n'
        '                        "Try again in {wait}. Your session is still here in the meantime.")\n'
        'UPGRADE_SERVICE_UNREACHABLE = ("The Nastech service couldn\'t be reached to finish signing you in. "\n'
        '                               "Check your internet connection and try again. Your session is still here.")\n',
        encoding="utf-8",
    )
    (root / "anon_auth.py").write_text(
        'ANON_FAILURE_COPY = {\n'
        '    "gate_closed": f"This version can\'t be used without a Nastech account. {_SIGNIN_IS_FREE}",\n'
        '    "gate_paused": f"Using Nastech without signing in is paused for a moment. {_SIGNIN_IS_FREE}",\n'
        '    "pow": "The Nastech server asked for a proof of work, but that isn\'t implemented in your "\n'
        '    "Agent yet. Sign in with a Nastech account to continue.",\n'
        '    "unreachable": "The Nastech service couldn\'t be reached. Check your internet connection and try again.",\n'
        '    "server_error": "The Nastech service had a hiccup. Try again in a moment.",\n'
        '}\n'
        'FREE_TIER_AVAILABLE_NOTICE = "Free Nastech inference and connectors are now available. "\n'
        'FREE_TIER_STATUS_LINE = f"{FREE_TIER_LABEL} · free tier · nastech/welcome · /login to sign in"\n',
        encoding="utf-8",
    )
    (root / "nastech_account.py").write_text(
        'FREE_TIER_NEEDS_ACCOUNT_CHAT = "This needs a Nastech account. Use /login to sign in."\n',
        encoding="utf-8",
    )
    gateway = candidate / "gateway"
    gateway.mkdir()
    (gateway / "run_notifications.py").write_text(
        'startup = "Inference: Nastech free tier (nastech/welcome). Sign in for more: /login"\n',
        encoding="utf-8",
    )
    tests_gateway = candidate / "tests" / "gateway"
    tests_gateway.mkdir(parents=True)
    (tests_gateway / "test_free_tier_startup_notice.py").write_text(
        'FREE_TIER_LINE = "Inference: Nastech free tier (nastech/welcome). Sign in for more: /login"\n'
        'assert lines[1:] == [FREE_TIER_LINE]\n',
        encoding="utf-8",
    )
    tests = candidate / "tests" / "nastech_cli"
    tests.mkdir(parents=True)
    (tests / "test_anon_failure_modes.py").write_text(
        '(anon_auth.ANON_GATE_CLOSED, 0, False, "Nastech account"),\n'
        'assert "Nastech account" in str(err) and "free" in str(err)\n'
        'assert str(err).startswith("The Nastech server asked for a proof of work, but that isn\'t implemented")\n',
        encoding="utf-8",
    )
    (tests / "test_anon_surfaces.py").write_text(
        '    assert all("/login" in text for text in command_copy)\n'
        '    for text in (*command_copy, *refusal_copy):\n'
        '        # The ruled refusal uses Nastech as the grammatical subject; only that exact product-name\n'
        '        # phrase is exempt from the broad top-level-command gate.\n'
        '        assert "nastech " not in text.replace("this Nastech can", "this product can").lower()\n',
        encoding="utf-8",
    )

    fixed = _reconcile_anon_surface_copy(str(candidate))
    assert set(fixed) == {
        "nastech_cli/anon_sign_in.py",
        "nastech_cli/anon_auth.py",
        "nastech_cli/nastech_account.py",
        "gateway/run_notifications.py",
        "tests/gateway/test_free_tier_startup_notice.py",
        "tests/nastech_cli/test_anon_failure_modes.py",
        "tests/nastech_cli/test_anon_surfaces.py",
    }

    sign_in = (root / "anon_sign_in.py").read_text(encoding="utf-8")
    assert "free service" in sign_in
    assert "because the service is busy" in sign_in
    assert "The service couldn't be reached" in sign_in
    assert "Nastech service" not in sign_in

    anon_auth = (root / "anon_auth.py").read_text(encoding="utf-8")
    assert "without an account" in anon_auth
    assert "Using the free tier without" in anon_auth
    assert '"The server asked for a proof of work' in anon_auth
    assert "Sign in with an account to continue" in anon_auth
    assert "The service couldn't be reached" in anon_auth
    assert "The service had a hiccup" in anon_auth
    assert "Free inference and connectors" in anon_auth
    # Cross-surface status line keeps the brand.
    assert "FREE_TIER_STATUS_LINE" in anon_auth
    assert "Nastech " not in anon_auth.replace("Using the free tier without", "Using X without")

    account = (root / "nastech_account.py").read_text(encoding="utf-8")
    assert "This needs an account" in account
    assert "Nastech account" not in account

    startup = (gateway / "run_notifications.py").read_text(encoding="utf-8")
    assert "Inference: Free tier" in startup
    assert "Nastech free tier" not in startup

    startup_test = (tests_gateway / "test_free_tier_startup_notice.py").read_text(encoding="utf-8")
    assert 'FREE_TIER_LINE = "Inference: Free tier' in startup_test
    assert "Nastech free tier" not in startup_test

    failure_modes = (tests / "test_anon_failure_modes.py").read_text(encoding="utf-8")
    assert '"an account"),' in failure_modes
    assert 'assert "an account" in str(err)' in failure_modes
    assert 'startswith("The server asked' in failure_modes
    assert "Nastech account" not in failure_modes

    anon_surfaces = (tests / "test_anon_surfaces.py").read_text(encoding="utf-8")
    assert "cross_surface = {anon_auth.FREE_TIER_STATUS_LINE}" in anon_surfaces
    assert 'assert "https" not in text.lower()' in anon_surfaces
    assert "continue" in anon_surfaces

    # Idempotent: a second pass fixes nothing.
    assert _reconcile_anon_surface_copy(str(candidate)) == []


def test_reconcile_portal_override_test_collision(tmp_path):
    candidate = tmp_path / "candidate"
    target = candidate / "tests" / "nastech_cli" / "test_nastech_nonproduction_inference_host.py"
    target.parent.mkdir(parents=True)
    target.write_text(
        '    monkeypatch.setenv(var, "https://launch.example.nastechresearch.github.io")\n'
        '    monkeypatch.delenv("NASTECH_PORTAL_BASE_URL", raising=False)\n'
        '    assert helper() == "https://launch.example.nastechresearch.github.io"\n'
        '    monkeypatch.setenv("NASTECH_PORTAL_BASE_URL", NONPROD_PORTAL)\n'
        '    monkeypatch.delenv("NASTECH_INFERENCE_BASE_URL", raising=False)\n',
        encoding="utf-8",
    )

    assert _reconcile_portal_override_test_collision(str(candidate)) == 1
    updated = target.read_text(encoding="utf-8")
    assert 'monkeypatch.delenv("NASTECH_PORTAL_BASE_URL_LEGACY", raising=False)' in updated
    assert 'monkeypatch.delenv("NASTECH_INFERENCE_BASE_URL", raising=False)' in updated
    assert 'setenv("NASTECH_PORTAL_BASE_URL", NONPROD_PORTAL)' in updated
    # The collision line is gone; the second delete of the portal var must not remain.
    assert 'delenv("NASTECH_PORTAL_BASE_URL", raising=False)' not in updated
    # Idempotent.
    assert _reconcile_portal_override_test_collision(str(candidate)) == 0


def test_reconcile_telegram_mention_context_lengths(tmp_path):
    candidate = tmp_path / "candidate"
    target = candidate / "tests" / "gateway" / "test_telegram_mention_context.py"
    target.parent.mkdir(parents=True)
    target.write_text(
        'def test_sole_addressee_text_stays_clean_and_prompt_is_session_stable():\n'
        '    msg = _group_message("/new@nastech_bot", entities=[SimpleNamespace(type="bot_command", offset=0, length=15)])\n'
        '    text = "😀 @nastech_bot 2"\n'
        '    msg = _group_message(text, entities=[SimpleNamespace(type="mention", offset=3, length=11)])\n',
        encoding="utf-8",
    )

    assert _reconcile_telegram_mention_context_lengths(str(candidate)) == 1
    updated = target.read_text(encoding="utf-8")
    assert 'type="bot_command", offset=0, length=16' in updated
    assert 'type="mention", offset=3, length=12' in updated
    assert 'length=15' not in updated
    assert 'length=11' not in updated
    # Idempotent.
    assert _reconcile_telegram_mention_context_lengths(str(candidate)) == 0


def test_duplicate_publication_helpers_collapse_only_when_whitespace_separated():
    """Two copies of the fork's helper block are a hard F811 on every helper."""
    helpers = "def release_assets(root):\n    return []\n"
    other = "def main():\n    return None\n"

    assert _collapse_duplicate_publication_helpers(
        "head\n" + helpers + "\n\n\n" + helpers + "\n\n\n" + other,
        helpers,
    ) == "head\n" + helpers + "\n\n\n" + other

    # Real content between two copies means the texts differ; do not guess.
    mixed = "head\n" + helpers + "\n" + other + "\n" + helpers
    assert _collapse_duplicate_publication_helpers(mixed, helpers) == mixed


def test_fork_release_publication_is_reapplied_after_a_sync(tmp_path):
    """A shared release module must keep the fork's publication layer.

    The fork's preserved release tests import ``write_latest_manifest`` and
    friends from this module, and its canary path attaches the staged assets
    before flipping the draft.  A fresh upstream sync replaces the whole module
    with upstream's, which has neither -- so the layer is read from the fork
    checkout and re-applied instead of duplicated in the engine.
    """
    candidate = tmp_path / "candidate"
    fork = tmp_path / "fork"
    rel = "scripts/releases/channel_releases.py"
    (candidate / rel).parent.mkdir(parents=True)
    (fork / rel).parent.mkdir(parents=True)
    (fork / rel).write_text(
        'def verify_canary_outputs():\n'
        '    return None\n\n\n'
        '# Assets the release carries.\n'
        '_ASSET_SUFFIXES = (".zip",)\n\n\n'
        'def release_assets(root):\n'
        '    return []\n\n\n'
        'def publish_release(policy, env, root):\n'
        '    if policy == "canary-release":\n'
        '        upload_assets(env["TAG"], env["REPO"], root)\n'
        '    def release_gate(request):\n'
        '        return True\n',
        encoding="utf-8",
    )
    (candidate / rel).write_text(
        'def verify_canary_outputs():\n'
        '    return None\n\n\n'
        'def publish_release(policy, env, root):\n'
        '    if policy == "canary-release":\n'
        '        stable.output(["gh", "release", "edit", env["TAG"], "--draft=false"])\n'
        '    def release_gate(request):\n'
        '        return True\n',
        encoding="utf-8",
    )

    result = reconcile_tree(str(candidate), fork_root=str(fork))
    assert sorted(result.fixed) == sorted([rel, "tests/pm/test_client_worker_wait.py"])
    updated = (candidate / rel).read_text(encoding="utf-8")
    assert "_ASSET_SUFFIXES" in updated
    assert "def release_assets(root):" in updated
    assert "upload_assets(env[\"TAG\"], env[\"REPO\"], root)" in updated
    assert "--draft=false" not in updated
    # Idempotent: the second pass has nothing left to graft.
    assert rel not in reconcile_tree(str(candidate), fork_root=str(fork)).fixed


def test_a_fork_without_the_publication_layer_is_left_alone(tmp_path):
    candidate = tmp_path / "candidate"
    fork = tmp_path / "fork"
    rel = "scripts/releases/channel_releases.py"
    (candidate / rel).parent.mkdir(parents=True)
    (fork / rel).parent.mkdir(parents=True)
    body = (
        'def publish_release(policy, env, root):\n'
        '    if policy == "canary-release":\n'
        '        stable.output(["gh", "release", "edit", env["TAG"], "--draft=false"])\n'
        '    def release_gate(request):\n'
        '        return True\n'
    )
    (fork / rel).write_text(body, encoding="utf-8")
    (candidate / rel).write_text(body, encoding="utf-8")

    assert rel not in reconcile_tree(str(candidate), fork_root=str(fork)).fixed
    assert (candidate / rel).read_text(encoding="utf-8") == body


def test_fork_canary_test_additions_are_carried_with_the_publication_layer(tmp_path):
    """The test for the fork's publication layer travels with the module.

    The fork teaches this shared test's ``gh`` fixture the release calls its
    module makes and asserts the assets were attached.  Carrying the module
    without the test leaves that path running against upstream's older fixture,
    which rejects the upload (the canary test failed on exactly that).

    Each addition is read from the fork and inserted at its own anchor, so
    upstream's lines are never removed.
    """
    rel = "tests/ci/test_protected_canary_publication.py"
    candidate = tmp_path / "candidate" / rel
    fork = tmp_path / "fork" / rel
    candidate.parent.mkdir(parents=True)
    fork.parent.mkdir(parents=True)
    candidate.write_text(
        "def test_publish(tmp_path):\n"
        "    tools = tmp_path / \"tools\"\n"
        "    tools.mkdir()\n"
        "    release_state = tmp_path / \"github-release.json\"\n"
        "    release_state.write_text(\"{}\")\n"
        "    gh = tools / \"gh\"\n"
        "    gh.write_text(\n"
        "        \"import json,os,sys\\n\"\n"
        "        \"args=sys.argv[1:]\\nstate=Path(os.environ['FIXTURE_RELEASE'])\\n\"\n"
        "        \"if args[:1]==['api']: print('main')\\n\"\n"
        "        \"elif args[:2]==['release','view']: print(state.read_text())\\n\"\n"
        "        \"elif args[:2]==['release','edit']:\\n\"\n"
        "        \" data=json.loads(state.read_text());data['isDraft']=False;state.write_text(json.dumps(data))\\n\"\n"
        "        \"else: raise SystemExit('unexpected gh call: '+repr(args))\\n\"\n"
        "    )\n"
        "    env = {**os.environ,\n"
        "           \"FIXTURE_RELEASE\": str(release_state), \"FIXTURE_WINDOWS_VERSION\": windows_version, \"GITHUB_ACTIONS\": \"true\",\n"
        "           }\n"
        "    # upstream-only coverage the fork has not caught up with\n"
        "    assert env[\"GITHUB_ACTIONS\"] == \"true\"\n"
        "    resolved = ChannelReader(env[\"CLOUDFLARE_R2_PUBLIC_URL\"], repository=env[\"GITHUB_REPOSITORY\"]).resolve(\"canary\")\n",
        encoding="utf-8",
    )
    fork.write_text(
        "def test_publish(tmp_path):\n"
        "    tools = tmp_path / \"tools\"\n"
        "    tools.mkdir()\n"
        "    assets = tmp_path / \"release-assets\"\n"
        "    assets.mkdir()\n"
        "    release_state = tmp_path / \"github-release.json\"\n"
        "    release_state.write_text(\"{}\")\n"
        "    gh = tools / \"gh\"\n"
        "    gh.write_text(\n"
        "        \"import json,os,sys\\n\"\n"
        "        \"args=sys.argv[1:]\\nstate=Path(os.environ['FIXTURE_RELEASE'])\\n\"\n"
        "        \"assets=Path(os.environ['FIXTURE_ASSETS'])\\n\"\n"
        "        \"if args[:1]==['api']: print('main')\\n\"\n"
        "        \"elif args[:2]==['release','view']: print(state.read_text())\\n\"\n"
        "        # prune_canaries lists prereleases before deleting the ones past the keep window.\n"
        "        \"elif args[:2]==['release','list']: print('[]')\\n\"\n"
        "        \"elif args[:2]==['release','edit']:\\n\"\n"
        "        \" data=json.loads(state.read_text());data['isDraft']=False;state.write_text(json.dumps(data))\\n\"\n"
        "        # The release is the distribution point: attachments are recorded so the\n"
        "        # test can assert what a client and the updater would actually find.\n"
        "        \"elif args[:2]==['release','upload']:\\n\"\n"
        "        \" for path in [a for a in args[2:] if os.path.isabs(a)]:\\n\"\n"
        "        \"  (assets / Path(path).name).write_text(Path(path).name)\\n\"\n"
        "        \"elif args[:2]==['release','delete-asset']:\\n\"\n"
        "        \" (assets / args[3]).unlink(missing_ok=True)\\n\"\n"
        "        \"elif args[:2]==['release','delete']: pass\\n\"\n"
        "        \"else: raise SystemExit('unexpected gh call: '+repr(args))\\n\"\n"
        "    )\n"
        "    env = {**os.environ,\n"
        "           \"FIXTURE_RELEASE\": str(release_state), \"FIXTURE_ASSETS\": str(assets),\n"
        "           \"FIXTURE_WINDOWS_VERSION\": windows_version, \"GITHUB_ACTIONS\": \"true\",\n"
        "           }\n"
        "    # Publishing attaches the release's assets:\n"
        "    attached = []\n"
        "    assert any(name.endswith(\".dmg\") for name in attached)\n"
        "    assert any(name.endswith(\".blockmap\") for name in attached)\n"
        "    resolved = ChannelReader(env[\"CLOUDFLARE_R2_PUBLIC_URL\"], repository=env[\"GITHUB_REPOSITORY\"]).resolve(\"canary\")\n",
        encoding="utf-8",
    )

    result = reconcile_tree(str(tmp_path / "candidate"), fork_root=str(tmp_path / "fork"))

    assert rel in result.fixed
    updated = candidate.read_text(encoding="utf-8")
    # Every fork addition is present ...
    assert 'assets = tmp_path / "release-assets"' in updated
    assert "\"assets=Path(os.environ['FIXTURE_ASSETS'])\\n\"" in updated
    assert "\"elif args[:2]==['release','list']: print('[]')\\n\"" in updated
    assert "\"elif args[:2]==['release','upload']:\\n\"" in updated
    assert '"FIXTURE_ASSETS": str(assets),' in updated
    assert 'assert any(name.endswith(".blockmap") for name in attached)' in updated
    # ... and upstream's own line survives untouched.
    assert "upstream-only coverage" in updated
    # Idempotent.
    assert rel not in reconcile_tree(str(tmp_path / "candidate"), fork_root=str(tmp_path / "fork")).fixed


def test_fork_canary_test_reconcile_fails_closed_when_an_anchor_is_gone(tmp_path):
    """A candidate that no longer has the anchor must fail, not skip silently.

    Shipping the fork's publication module with upstream's test is what made
    the canary test fail in the first place, so a missing anchor is a hard
    error instead of a quiet no-op.
    """
    rel = "tests/ci/test_protected_canary_publication.py"
    candidate = tmp_path / "candidate" / rel
    fork = tmp_path / "fork" / rel
    candidate.parent.mkdir(parents=True)
    fork.parent.mkdir(parents=True)
    fork.write_text(
        "    assets = tmp_path / \"release-assets\"\n"
        "    assets.mkdir()\n"
        "    release_state = tmp_path / \"github-release.json\"\n"
        "    gh.write_text(\n"
        "        \"assets=Path(os.environ['FIXTURE_ASSETS'])\\n\"\n"
        "        \"if args[:1]==['api']: print('main')\\n\"\n"
        "        # prune_canaries lists prereleases before deleting the ones past the keep window.\n"
        "        \"elif args[:2]==['release','list']: print('[]')\\n\"\n"
        "        \"elif args[:2]==['release','edit']:\\n\"\n"
        "        # The release is the distribution point: attachments are recorded so the\n"
        "        \"elif args[:2]==['release','delete']: pass\\n\"\n"
        "        \"else: raise SystemExit('unexpected gh call: '+repr(args))\\n\"\n"
        "    )\n"
        "           \"FIXTURE_RELEASE\": str(release_state), \"FIXTURE_ASSETS\": str(assets),\n"
        "           \"FIXTURE_WINDOWS_VERSION\": windows_version,\n"
        "    # Publishing attaches the release's assets:\n"
        "    assert any(name.endswith(\".blockmap\") for name in attached)\n",
        encoding="utf-8",
    )
    # The candidate kept every anchor except the one the assertions hang from.
    candidate.write_text(
        "    release_state = tmp_path / \"github-release.json\"\n"
        "    gh.write_text(\n"
        "        \"if args[:1]==['api']: print('main')\\n\"\n"
        "        \"elif args[:2]==['release','edit']:\\n\"\n"
        "        \"else: raise SystemExit('unexpected gh call: '+repr(args))\\n\"\n"
        "    )\n"
        "           \"FIXTURE_RELEASE\": str(release_state), \"FIXTURE_WINDOWS_VERSION\": windows_version,\n",
        encoding="utf-8",
    )

    with pytest.raises(RuntimeError, match="cannot place the fork attached-assets span"):
        reconcile_tree(str(tmp_path / "candidate"), fork_root=str(tmp_path / "fork"))


def test_fork_canary_test_reconcile_uses_fork_file_when_upstream_rewrote_test(tmp_path):
    """If upstream rewrote the canary publication test, keep the fork's file.

    The span-graft model assumes the upstream test still has the same
    canary-publication shape.  When upstream replaces it with a different test
    (e.g. metadata receipt staging), grafting fork spans would produce a
    meaningless hybrid and the attached-assets anchor is gone.  The fork still
    owns the canary-publication behaviour, so the fork's file is authoritative.
    """
    rel = "tests/ci/test_protected_canary_publication.py"
    candidate = tmp_path / "candidate" / rel
    fork = tmp_path / "fork" / rel
    candidate.parent.mkdir(parents=True)
    fork.parent.mkdir(parents=True)
    fork_text = (
        "def test_published_canary_workflow_advances_only_after_every_gate():\n"
        "    assets = tmp_path / \"release-assets\"\n"
        "    assets.mkdir()\n"
        "    release_state = tmp_path / \"github-release.json\"\n"
        "    gh.write_text(\n"
        "        \"assets=Path(os.environ['FIXTURE_ASSETS'])\\n\"\n"
        "        \"if args[:1]==['api']: print('main')\\n\"\n"
        "        # prune_canaries lists prereleases before deleting the ones past the keep window.\n"
        "        \"elif args[:2]==['release','list']: print('[]')\\n\"\n"
        "        \"elif args[:2]==['release','edit']:\\n\"\n"
        "        # The release is the distribution point: attachments are recorded so the\n"
        "        \"elif args[:2]==['release','delete']: pass\\n\"\n"
        "        \"else: raise SystemExit('unexpected gh call: '+repr(args))\\n\"\n"
        "    )\n"
        "    env = {\n"
        "           \"FIXTURE_RELEASE\": str(release_state), \"FIXTURE_ASSETS\": str(assets),\n"
        "           \"FIXTURE_WINDOWS_VERSION\": windows_version,\n"
        "    }\n"
        "    # Publishing attaches the release's assets:\n"
        "    assert any(name.endswith(\".blockmap\") for name in attached)\n"
        "    resolved = ChannelReader(env[\"CLOUDFLARE_R2_PUBLIC_URL\"], repository=env[\"GITHUB_REPOSITORY\"]).resolve(\"canary\")\n"
    )
    fork.write_text(fork_text, encoding="utf-8")
    # Upstream rewrote the file to a different test shape (no fork gate, no
    # attached-assets anchor, different test name, no canary_publisher).
    candidate.write_text(
        "def test_canary_metadata_is_recorded_and_receipt_bound():\n"
        "    release_state = tmp_path / \"github-release.json\"\n"
        "    gh.write_text(\n"
        "        \"if args[:1]==['api']: print('main')\\n\"\n"
        "        \"elif args[:2]==['release','edit']:\\n\"\n"
        "        \"else: raise SystemExit('unexpected gh call: '+repr(args))\\n\"\n"
        "    )\n"
        "    env = {\n"
        "           \"FIXTURE_RELEASE\": str(release_state), \"FIXTURE_WINDOWS_VERSION\": windows_version,\n"
        "    }\n",
        encoding="utf-8",
    )

    result = reconcile_tree(str(tmp_path / "candidate"), fork_root=str(tmp_path / "fork"))

    assert rel in result.fixed
    assert candidate.read_text(encoding="utf-8") == fork_text
    # Idempotent.
    assert rel not in reconcile_tree(str(tmp_path / "candidate"), fork_root=str(tmp_path / "fork")).fixed


def test_reconcile_apt_pool_first_char_rewrites_stale_pool_dirs(tmp_path):
    """Branded deb names leave the test's hardcoded first-char pool dir stale.

    ``scripts/termux/stage_apt_repo.py`` derives the pool directory from
    ``deb.name[0].lower()``; branding renames the fixture deb but not the
    single-letter ``"h"`` literal in the expected paths.  The reconcile
    rewrites those literals to the branded package's first character, exactly
    mirroring the runtime derivation, and never touches consistent rows.
    """
    candidate = tmp_path / "candidate"
    target = candidate / "tests" / "scripts" / "test_stage_apt_repo.py"
    target.parent.mkdir(parents=True)
    target.write_text(
        'def _stage(pool, out, suite, pool_subdir=""):\n'
        '    return 3\n'
        '\n'
        'def _pool_keys(out, suite):\n'
        '    return set()\n'
        '\n'
        'def test_pool_subdir_is_in_the_path_and_the_index(tmp_path):\n'
        '    make_deb(pool / "nastech-agent_0.21.5_aarch64.deb", "nastech-agent", "0.21.5-1")\n'
        '    assert _stage(pool, out, "nastech-stable", pool_subdir="rc.2-v0.21.5") == 3\n'
        '    deb = out / "pool" / "rc.2-v0.21.5" / "h" / "nastech-agent_0.21.5_aarch64.deb"\n'
        '    assert deb.is_file()\n'
        '    assert _pool_keys(out, "nastech-stable") == {"pool/rc.2-v0.21.5/h/nastech-agent_0.21.5_aarch64.deb"}\n'
        '\n'
        'def test_no_pool_subdir_keeps_the_plain_layout(tmp_path):\n'
        '    make_deb(pool / "nastech-agent_1.2.3_aarch64.deb", "nastech-agent", "1.2.3-1")\n'
        '    assert (out / "pool" / "h" / "nastech-agent_1.2.3_aarch64.deb").is_file()\n'
        '    assert _pool_keys(out, "nastech-canary") == {"pool/h/nastech-agent_1.2.3_aarch64.deb"}\n'
        '\n'
        'def test_two_attempts_of_one_version_use_different_pool_keys(tmp_path):\n'
        '    keys = {"pool/rc.1-v0.21.5/h/nastech-agent_0.21.5_aarch64.deb",\n'
        '            "pool/rc.2-v0.21.5/h/nastech-agent_0.21.5_aarch64.deb"}\n'
        '    assert {k.split("/")[1] for k in keys} == {"rc.1-v0.21.5", "rc.2-v0.21.5"}\n',
        encoding="utf-8",
    )

    assert _reconcile_apt_pool_first_char(str(candidate)) is True
    updated = target.read_text(encoding="utf-8")
    # The stale "h" literals all become the branded package's first char.
    assert 'out / "pool" / "rc.2-v0.21.5" / "n" / "nastech-agent_0.21.5_aarch64.deb"' in updated
    assert '{"pool/rc.2-v0.21.5/n/nastech-agent_0.21.5_aarch64.deb"}' in updated
    assert '(out / "pool" / "n" / "nastech-agent_1.2.3_aarch64.deb").is_file()' in updated
    assert '{"pool/n/nastech-agent_1.2.3_aarch64.deb"}' in updated
    # The attempt-ref test only reads index 1, so its subdir literals stand.
    assert 'k.split("/")[1]' in updated
    # Idempotent: the second call is a fixed-point no-op.
    assert _reconcile_apt_pool_first_char(str(candidate)) is False


def test_reconcile_apt_pool_first_char_noops_on_consistent_rows(tmp_path):
    """Files whose pool dir already matches the deb's first char stay untouched."""
    candidate = tmp_path / "candidate"
    target = candidate / "tests" / "scripts" / "test_stage_apt_repo.py"
    target.parent.mkdir(parents=True)
    target.write_text(
        '    deb = out / "pool" / "rc.2-v0.21.5" / "n" / "nastech-agent_0.21.5_aarch64.deb"\n'
        '    assert _pool_keys(out, "nastech-stable") == {"pool/rc.2-v0.21.5/n/nastech-agent_0.21.5_aarch64.deb"}\n'
        '    make_deb(pool / "a.deb", "alpha", "1.0-1")\n'
        '    copied = out / "pool" / "a" / "a.deb"\n',
        encoding="utf-8",
    )
    before = target.read_text(encoding="utf-8")
    assert _reconcile_apt_pool_first_char(str(candidate)) is False
    assert target.read_text(encoding="utf-8") == before


def test_reconcile_fork_skill_catalogs_adds_row_and_resolves_link(tmp_path):
    """Fork-preserved skills invisible to the upstream catalog get a row.

    The upstream docs-contract test requires every shipped SKILL.md to have a
    catalog row whose link resolves.  A fork-only optional skill (blender-mcp)
    is preserved into the tree but absent from the upstream-derived catalog;
    the reconcile appends its row and links to the fork's existing docs page.
    """
    candidate = tmp_path / "candidate"
    cat = candidate / "website" / "docs" / "reference" / "optional-skills-catalog.md"
    cat.parent.mkdir(parents=True)
    cat.write_text(
        "---\n"
        "title: Optional Skills Catalog\n"
        "---\n"
        "\n"
        "# Optional Skills Catalog\n"
        "\n"
        "## creative\n"
        "\n"
        "| Skill | Description |\n"
        "|-------|-------------|\n"
        "| [**canvas-design**](../user-guide/skills/optional/creative/creative-canvas-design.md) | Design art. |\n",
        encoding="utf-8",
    )
    skill = candidate / "optional-skills" / "creative" / "blender-mcp" / "SKILL.md"
    skill.parent.mkdir(parents=True)
    skill.write_text(
        "---\n"
        "name: blender-mcp\n"
        "description: Drive Blender via the catalog blender MCP, with bpy recipes.\n"
        "---\n",
        encoding="utf-8",
    )
    fork_page = (
        candidate / "website" / "docs" / "user-guide" / "skills" / "optional" / "creative"
        / "creative-blender-mcp.md"
    )
    fork_page.parent.mkdir(parents=True)
    fork_page.write_text("# Blender MCP\n", encoding="utf-8")

    changed = _reconcile_fork_skill_catalogs(
        str(candidate), ["optional-skills/creative/blender-mcp/SKILL.md"]
    )
    assert changed == ["website/docs/reference/optional-skills-catalog.md"]
    updated = cat.read_text(encoding="utf-8")
    assert "| [**blender-mcp**](../user-guide/skills/optional/creative/creative-blender-mcp.md) | Drive Blender via the catalog blender MCP, with bpy recipes. |" in updated
    # Existing rows stay in place.
    assert "| [**canvas-design**]" in updated
    # New rows land inside the matching ## creative section.
    assert updated.index("## creative") < updated.index("blender-mcp")
    # Idempotent.
    assert (
        _reconcile_fork_skill_catalogs(
            str(candidate), ["optional-skills/creative/blender-mcp/SKILL.md"]
        )
        == []
    )


def test_reconcile_fork_skill_catalogs_creates_missing_page(tmp_path):
    """A fork skill with no docs page gets the generator-convention page."""
    candidate = tmp_path / "candidate"
    cat = candidate / "website" / "docs" / "reference" / "optional-skills-catalog.md"
    cat.parent.mkdir(parents=True)
    cat.write_text(
        "# Optional Skills Catalog\n\n## tts\n\n| Skill | Description |\n|-------|-------------|\n",
        encoding="utf-8",
    )
    skill = candidate / "optional-skills" / "tts" / "nastech-voice" / "SKILL.md"
    skill.parent.mkdir(parents=True)
    skill.write_text(
        "---\nname: nastech-voice\ndescription: Voice output for agents.\n---\n",
        encoding="utf-8",
    )

    changed = _reconcile_fork_skill_catalogs(str(candidate), ["optional-skills/tts/nastech-voice/SKILL.md"])
    page = candidate / "website" / "docs" / "user-guide" / "skills" / "optional" / "tts" / "tts-nastech-voice.md"
    assert page.is_file()
    assert "website/docs/user-guide/skills/optional/tts/tts-nastech-voice.md" in changed
    updated = cat.read_text(encoding="utf-8")
    assert "tts-nastech-voice.md" in updated
    assert "Voice output for agents." in updated
    # Links resolve relative to the catalog file.
    assert (
        "| [**nastech-voice**](../user-guide/skills/optional/tts/tts-nastech-voice.md)" in updated
    )


def test_reconcile_docs_posix_separators_normalizes_preserved_pages_and_catalogs(tmp_path):
    """A fork-preserved Windows-generated docs page is normalized in place.

    The docs-contract suite fails any generated page or catalog whose ``Path``
    row or relative ``.md`` link carries a backslash -- the signature of an
    artifact committed from a Windows host.  The fork preserves such a page
    byte-for-byte; the reconcile rewrites only the two flagged contexts and
    leaves every other byte (including literal ``\\n`` escapes in prose)
    untouched, and a second pass is a no-op.
    """
    candidate = tmp_path / "candidate"
    page_rel = (
        "website/docs/user-guide/skills/bundled/autonomous-ai-agents/"
        "autonomous-ai-agents-merge-reconciler.md"
    )
    page = candidate / page_rel
    page.parent.mkdir(parents=True)
    page.write_text(
        "| Path | `skills/autonomous-ai-agents\\merge-reconciler` |\n"
        "- [blender](../user-guide/skills/optional/creative\\creative-blender-mcp.md)\n"
        "# prose keeping a literal escape \\n must survive untouched\n",
        encoding="utf-8",
    )
    catalog_rel = "website/docs/reference/optional-skills-catalog.md"
    catalog = candidate / catalog_rel
    catalog.parent.mkdir(parents=True)
    catalog.write_text(
        "## creative\n\n"
        "| Skill | Description |\n"
        "|-------|-------------|\n"
        "| [**x**](../user-guide/skills/optional/creative\\x.md) | a |\n"
        "| Path | `skills/optional/creative\\x` |\n",
        encoding="utf-8",
    )

    changed = _reconcile_docs_posix_separators(str(candidate), [page_rel])

    assert sorted(changed) == sorted([page_rel, catalog_rel])
    page_text = page.read_text(encoding="utf-8")
    assert "skills/autonomous-ai-agents/merge-reconciler" in page_text
    assert "optional/creative/creative-blender-mcp.md" in page_text
    assert "skills/autonomous-ai-agents\\merge-reconciler" not in page_text
    assert "creative\\creative-blender-mcp.md" not in page_text
    # A literal escape in prose is not a flagged context and must survive.
    assert "# prose keeping a literal escape \\n must survive untouched" in page_text
    catalog_text = catalog.read_text(encoding="utf-8")
    assert "optional/creative/x.md" in catalog_text
    assert "skills/optional/creative/x" in catalog_text
    assert "\\" not in catalog_text
    # Idempotent.
    assert _reconcile_docs_posix_separators(str(candidate), [page_rel]) == []


def test_reconcile_docs_posix_separators_scopes_to_preserved_pages_and_catalogs(tmp_path):
    """Upstream-branded pages are never rewritten; catalogs always are.

    Preserved pages are the drift source (a fork inherits stale Windows
    artifacts); an upstream page is regenerated by upstream CI on Linux and is
    already clean.  Only preserved skill pages and the two reference catalogs
    are in scope.
    """
    candidate = tmp_path / "candidate"
    stale_upstream = (
        candidate
        / "website" / "docs" / "user-guide" / "skills" / "bundled" / "other" / "other.md"
    )
    stale_upstream.parent.mkdir(parents=True)
    stale_upstream.write_text("| Path | `skills/other\\stale` |\n", encoding="utf-8")

    changed = _reconcile_docs_posix_separators(str(candidate), [])

    assert changed == []
    assert "skills/other\\stale" in stale_upstream.read_text(encoding="utf-8")


def test_reconcile_preserved_brand_text_brands_fork_only_text(tmp_path):
    """A fork-only text file preserved verbatim is branded to a fixed point.

    ``preserve_fork_files`` copies fork-only files byte-for-byte, so a
    fork-authored workflow comment that says ``# Hermes runs this ...`` trips
    both ``first-party-brand`` and ``brand-text-not-fixed-point`` on the
    candidate.  The reconcile applies the canonical transform, leaves an
    already-clean file untouched, and skips locked/immutable paths.
    """
    candidate = tmp_path / "candidate"
    workflow_rel = ".github/workflows/windows-install-update-e2e.yml"
    workflow = candidate / workflow_rel
    workflow.parent.mkdir(parents=True)
    workflow.write_text(
        "# Hermes runs this on a 32-core windows-latest image (~17 min).\n"
        "name: windows-install-update-e2e\n",
        encoding="utf-8",
    )
    clean_rel = ".github/workflows/tests-os.yml"
    clean = candidate / clean_rel
    clean.write_text("name: tests-os\n", encoding="utf-8")
    locked_rel = "uv.lock"
    locked = candidate / locked_rel
    locked.write_text("source = 'NousResearch/misaki'\n", encoding="utf-8")

    changed = _reconcile_preserved_brand_text(
        str(candidate), [workflow_rel, clean_rel, locked_rel]
    )

    assert changed == [workflow_rel]
    branded = workflow.read_text(encoding="utf-8")
    assert "Hermes" not in branded
    assert "Nastech runs this" in branded
    # The rewritten file is a canonical fixed point, and locked files are
    # left byte-for-byte (the audit covers their residue with an allow-list).
    assert BrandingRules().transform_text(branded) == branded
    assert "NousResearch" in locked.read_text(encoding="utf-8")
    # Idempotent.
    assert (
        _reconcile_preserved_brand_text(
            str(candidate), [workflow_rel, clean_rel, locked_rel]
        )
        == []
    )


def test_reconcile_uv_lock_rewrites_misaki_source_to_the_fork(tmp_path):
    """uv.lock's third-party misaki Git source is rebranded to the fork.

    The lock is a LOCKED path (byte-copied, never token-branded), so the
    upstream ``NousResearch`` URL would survive branding and trip the audit.
    The fork serves the same pinned rev/hash, so reconcile rebrands just the
    host and preserves ``?rev=...`` + ``#sha`` exactly.
    """
    candidate = tmp_path / "candidate"
    candidate.mkdir()
    lock = candidate / "uv.lock"
    lock.write_text(
        'version = 1\n'
        '[[package]]\n'
        'name = "nastech-agent"\n'
        'version = "0.28.0"\n'
        'source = { editable = "." }\n'
        'dependencies = [\n'
        "{ name = \"misaki\", extras = [\"en\"], marker = \"sys_platform != 'win32'\", "
        'git = "https://github.com/NousResearch/misaki.git?rev=f03fd2be7346952a83d3d4845c217fc7667f322d" },\n'
        ']\n'
        '[[package]]\n'
        'name = "misaki"\n'
        'version = "0.5.4"\n'
        'source = { git = "https://github.com/NousResearch/misaki.git?rev=f03fd2be7346952a83d3d4845c217fc7667f322d#f03fd2be7346952a83d3d4845c217fc7667f322d" }\n'
    )

    assert _reconcile_uv_lock_file(str(lock), "nastech-agent") == 1

    text = lock.read_text(encoding="utf-8")
    assert "github.com/NastechResearch/misaki.git" in text
    assert "github.com/NousResearch/misaki.git" not in text
    # rev + sha untouched
    assert "?rev=f03fd2be7346952a83d3d4845c217fc7667f322d" in text
    assert "#f03fd2be7346952a83d3d4845c217fc7667f322d" in text

    # Idempotent fixed point.
    assert _reconcile_uv_lock_file(str(lock), "nastech-agent") == 0


def test_sigv4_vector_signature_port_matches_upstream_vectors():
    """The pure SigV4 port reproduces upstream's botocore-pinned vectors.

    These are external fixed-point fixtures (botocore 1.43.81 at a pinned
    timestamp/creds), so this asserts the fork's recompute path signs
    identically to the candidate's r2.py — the property that makes the
    vector reconcile safe to run on every branded tree.
    """
    vectors = [
        ("GET", "/", {}, "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855",
         "us-east-1/service", "33399fd3d4a9d6104710c7c04005f7c959f8b1f8bf41b823587ed36b079e453f"),
        ("PUT", "/hermes-releases/HermesBundled-0.28.0-win-x64.msix", {},
         "44ce7dd67c959e0d3524ffac1771dfbba87d2b6b4b4e99e42034a8b803f8b072", "auto/s3",
         "05ba50acfb54042fac330848af50877e5fb477c4f2063c2f77f9cc80855eb1e9"),
        ("GET", "/hermes-releases",
         {"list-type": "2", "prefix": "HermesBundled-0.28.0-", "max-keys": "1000"},
         "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855", "auto/s3",
         "3ec423c452a318664c85fbcc25667ad07201aedce688e3bb6b345b4baaa39d90"),
        ("DELETE", "/hermes-releases/HermesBundled-0.28.0+canary.20260818T000000Z-win-arm64.msix", {},
         "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855", "auto/s3",
         "40dba7bf7356837cf496d950605dfc2c62d82ca2b30aa45c8c0dc8dab7bc1bd1"),
    ]
    for method, path, query, payload, scope, expected in vectors:
        assert _sigv4_vector_signature(method, path, query, payload, scope) == expected


def test_reconcile_sigv4_vectors_recomputes_branded_hexes(tmp_path):
    """Branded r2 vector rows get their signature hex recomputed in place.

    Branding rewrites the path/query literals (``/hermes-releases`` ->
    ``/nastech-releases``) but hex constants are not brand tokens, so the
    precomputed signatures go stale.  Reconcile recomputes each row's
    signature from the branded inputs; rows with no brand tokens are
    unchanged, and a second pass is a no-op.
    """
    candidate = tmp_path / "candidate"
    target = candidate / "tests" / "scripts" / "test_release_r2.py"
    target.parent.mkdir(parents=True)
    target.write_text(
        'EMPTY_SHA = "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"\n'
        "AKID = \"AKIDEXAMPLE\"\n"
        "SECRET = \"wJalrXUtnFEMI/K7MDENG+bPxRfiCYEXAMPLEKEY\"\n"
        "NOW = \"20150830T123600Z\"\n"
        "@pytest.mark.parametrize('method,path,query,payload,scope,signature', [\n"
        "    ('GET', '/', {}, EMPTY_SHA, 'us-east-1/service',\n"
        "     '33399fd3d4a9d6104710c7c04005f7c959f8b1f8bf41b823587ed36b079e453f'),\n"
        "    ('PUT', '/nastech-releases/NastechBundled-0.28.0-win-x64.msix', {},\n"
        "     '44ce7dd67c959e0d3524ffac1771dfbba87d2b6b4b4e99e42034a8b803f8b072', 'auto/s3',\n"
        "     '05ba50acfb54042fac330848af50877e5fb477c4f2063c2f77f9cc80855eb1e9'),\n"
        "    ('GET', '/nastech-releases', {'list-type': '2', 'prefix': 'NastechBundled-0.28.0-', 'max-keys': '1000'},\n"
        "     EMPTY_SHA, 'auto/s3', '3ec423c452a318664c85fbcc25667ad07201aedce688e3bb6b345b4baaa39d90'),\n"
        "    ('DELETE', '/nastech-releases/NastechBundled-0.28.0+canary.20260818T000000Z-win-arm64.msix', {},\n"
        "     EMPTY_SHA, 'auto/s3', '40dba7bf7356837cf496d950605dfc2c62d82ca2b30aa45c8c0dc8dab7bc1bd1'),\n"
        "])\n"
    )

    assert _reconcile_sigv4_vectors(str(candidate)) is True
    text = target.read_text(encoding="utf-8")

    # GET '/' row has no brand tokens -> stored hex stays valid
    assert "33399fd3d4a9d6104710c7c04005f7c959f8b1f8bf41b823587ed36b079e453f" in text
    # branded rows recomputed: PUT / list / DELETE
    assert "2781cf57ac770a3175ba199468d272af2e0ad1d86ed150fae52cdb04cbd5ef22" in text
    assert "567516db50bdfecc6b7d2ce91fa5d18be90116a235663f58b313eeaf79314c58" in text
    assert "257071a42395280668f771db569fafc88aa65b63b16e5e44acc2c4c337d897a1" in text
    # stale hexes gone
    assert "05ba50acfb54042fac330848af50877e5fb477c4f2063c2f77f9cc80855eb1e9" not in text
    assert "3ec423c452a318664c85fbcc25667ad07201aedce688e3bb6b345b4baaa39d90" not in text
    assert "40dba7bf7356837cf496d950605dfc2c62d82ca2b30aa45c8c0dc8dab7bc1bd1" not in text

    # Idempotent fixed point.
    assert _reconcile_sigv4_vectors(str(candidate)) is False


def test_reconcile_sigv4_vectors_upstream_rows_are_a_noop(tmp_path):
    """An unskewed (upstream) vector table is already a fixed point."""
    candidate = tmp_path / "candidate"
    target = candidate / "tests" / "scripts" / "test_release_r2.py"
    target.parent.mkdir(parents=True)
    target.write_text(
        'EMPTY_SHA = "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"\n'
        "@pytest.mark.parametrize('method,path,query,payload,scope,signature', [\n"
        "    ('GET', '/', {}, EMPTY_SHA, 'us-east-1/service',\n"
        "     '33399fd3d4a9d6104710c7c04005f7c959f8b1f8bf41b823587ed36b079e453f'),\n"
        "    ('PUT', '/hermes-releases/HermesBundled-0.28.0-win-x64.msix', {},\n"
        "     '44ce7dd67c959e0d3524ffac1771dfbba87d2b6b4b4e99e42034a8b803f8b072', 'auto/s3',\n"
        "     '05ba50acfb54042fac330848af50877e5fb477c4f2063c2f77f9cc80855eb1e9'),\n"
        "])\n"
    )

    assert _reconcile_sigv4_vectors(str(candidate)) is False
    text = target.read_text(encoding="utf-8")
    assert "/hermes-releases/HermesBundled-0.28.0-win-x64.msix" in text
    assert "05ba50acfb54042fac330848af50877e5fb477c4f2063c2f77f9cc80855eb1e9" in text


def test_reconcile_skill_description_hardline_propagates_to_generated_docs(tmp_path):
    """The trim reaches every generated artifact the docs generator derives.

    docs-site-checks reruns website/scripts/generate-skill-docs.py and diffs;
    the catalog row and per-skill page embed the SKILL.md description, so
    trimming only the SKILL.md leaves the generated tree stale.
    """
    candidate = tmp_path / "candidate"
    old = "Use, configure, theme, extend, and orchestrate Nastech Agent"
    new = "Configure, theme, extend, and orchestrate Nastech Agent"

    skill = candidate / "skills" / "autonomous-ai-agents" / "nastech-agent" / "SKILL.md"
    skill.parent.mkdir(parents=True)
    skill.write_text(f'name: nastech-agent\ndescription: "{old}."\n', encoding="utf-8")

    catalog = candidate / "website" / "docs" / "reference" / "skills-catalog.md"
    catalog.parent.mkdir(parents=True)
    catalog.write_text(
        f"| [`nastech-agent`](x) | {old}. | `autonomous-ai-agents/nastech-agent` |\n",
        encoding="utf-8",
    )

    page = (
        candidate
        / "website"
        / "docs"
        / "user-guide"
        / "skills"
        / "bundled"
        / "autonomous-ai-agents"
        / "autonomous-ai-agents-nastech-agent.md"
    )
    page.parent.mkdir(parents=True)
    page.write_text(f'title: "Nastech Agent — {old}"\n\n{old}.\n', encoding="utf-8")

    changed = _reconcile_skill_description_hardline(str(candidate))
    assert "skills/autonomous-ai-agents/nastech-agent/SKILL.md" in changed
    assert "website/docs/reference/skills-catalog.md" in changed
    assert (
        "website/docs/user-guide/skills/bundled/autonomous-ai-agents/"
        "autonomous-ai-agents-nastech-agent.md" in changed
    )
    for path in (skill, catalog, page):
        text = path.read_text(encoding="utf-8")
        assert old not in text
        assert new in text
    assert _reconcile_skill_description_hardline(str(candidate)) == []


def test_reconcile_skill_description_hardline_propagates_after_source_trim(tmp_path):
    """The trim reaches the generated docs even once the SKILL.md is trimmed.

    An earlier sync trims the SKILL.md, so the source-side guard no longer
    fires; nesting the generated-docs propagation behind it made the reconcile
    silently stop propagating after the first sync — leaving a stale catalog
    row and page that fail docs-site-checks.
    """
    candidate = tmp_path / "candidate"
    old = _SKILL_DESC_FULL_OLD
    new = _SKILL_DESC_FULL_NEW

    skill = candidate / "skills" / "autonomous-ai-agents" / "nastech-agent" / "SKILL.md"
    skill.parent.mkdir(parents=True)
    skill.write_text(f'name: nastech-agent\ndescription: "{new}."\n', encoding="utf-8")

    catalog = candidate / "website" / "docs" / "reference" / "skills-catalog.md"
    catalog.parent.mkdir(parents=True)
    catalog.write_text(
        f"| [`nastech-agent`](x) | {old}. | `autonomous-ai-agents/nastech-agent` |\n",
        encoding="utf-8",
    )

    page = (
        candidate
        / "website"
        / "docs"
        / "user-guide"
        / "skills"
        / "bundled"
        / "autonomous-ai-agents"
        / "autonomous-ai-agents-nastech-agent.md"
    )
    page.parent.mkdir(parents=True)
    page.write_text(f'title: "Nastech Agent — {old}"\n\n{old}.\n', encoding="utf-8")

    changed = _reconcile_skill_description_hardline(str(candidate))
    assert "skills/autonomous-ai-agents/nastech-agent/SKILL.md" not in changed
    assert "website/docs/reference/skills-catalog.md" in changed
    assert (
        "website/docs/user-guide/skills/bundled/autonomous-ai-agents/"
        "autonomous-ai-agents-nastech-agent.md" in changed
    )
    for path in (catalog, page):
        text = path.read_text(encoding="utf-8")
        assert old not in text
        assert new in text
    # Idempotent: the trimmed SKILL.md is left untouched, nothing changes.
    assert _reconcile_skill_description_hardline(str(candidate)) == []


def test_reconcile_skill_docs_order_sorts_rows_and_sidebar_by_slug(tmp_path):
    """Branding renames change slugs, so the inherited order drifts.

    The generator sorts catalog sections and sidebar arrays by slug; this
    reconcile reproduces only that order and is idempotent.
    """
    candidate = tmp_path / "candidate"
    for slug in ("nastech-agent-skill-authoring", "inspecting-nastech-desktop-dom"):
        p = candidate / "skills" / "software-development" / slug / "SKILL.md"
        p.parent.mkdir(parents=True)
        p.write_text("name: x\n", encoding="utf-8")

    catalog = candidate / "website" / "docs" / "reference" / "skills-catalog.md"
    catalog.parent.mkdir(parents=True)
    catalog.write_text(
        "## software-development\n\n"
        "| Skill | Description | Path |\n"
        "|-------|-------------|------|\n"
        "| [`nastech-agent-skill-authoring`](x) | a | "
        "`software-development/nastech-agent-skill-authoring` |\n"
        "| [`inspecting-nastech-desktop-dom`](x) | b | "
        "`software-development/inspecting-nastech-desktop-dom` |\n",
        encoding="utf-8",
    )

    sidebar = candidate / "website" / "sidebars.ts"
    sidebar.parent.mkdir(parents=True, exist_ok=True)
    sidebar.write_text(
        "        {\n"
        "          type: 'category',\n"
        "          label: 'software-development',\n"
        "          key: 'skills-bundled-software-development',\n"
        "          items: [\n"
        "            'user-guide/skills/bundled/software-development/"
        "software-development-nastech-agent-skill-authoring',\n"
        "            'user-guide/skills/bundled/software-development/"
        "software-development-inspecting-nastech-desktop-dom',\n"
        "          ],\n"
        "        },\n",
        encoding="utf-8",
    )

    changed = _reconcile_skill_docs_order(str(candidate))
    assert "website/docs/reference/skills-catalog.md" in changed
    assert "website/sidebars.ts" in changed

    rows = [ln for ln in catalog.read_text().splitlines() if ln.startswith("| [`")]
    assert rows[0].startswith("| [`inspecting-nastech-desktop-dom`")
    assert rows[1].startswith("| [`nastech-agent-skill-authoring`")

    ids = [
        ln.strip().strip(",").strip("'")
        for ln in sidebar.read_text().splitlines()
        if "user-guide/skills" in ln
    ]
    assert ids[0].endswith("software-development-inspecting-nastech-desktop-dom")
    assert _reconcile_skill_docs_order(str(candidate)) == []


def test_reconcile_skill_docs_order_resolves_nested_optional_slugs(tmp_path):
    """A nested optional category (mlops/training/axolotl) sorts by slug.

    The page id is ``mlops-training-axolotl``; the sort key is the directory
    slug ``axolotl``, so the SKILL.md tree must be scanned, not string-split.
    """
    candidate = tmp_path / "candidate"
    for sub, slug in (("training", "axolotl"), ("research", "dspy")):
        p = candidate / "optional-skills" / "mlops" / sub / slug / "SKILL.md"
        p.parent.mkdir(parents=True)
        p.write_text("name: x\n", encoding="utf-8")

    catalog = candidate / "website" / "docs" / "reference" / "optional-skills-catalog.md"
    catalog.parent.mkdir(parents=True)
    catalog.write_text(
        "## mlops\n\n"
        "| Skill | Description |\n"
        "|-------|-------------|\n"
        "| [**dspy**](../user-guide/skills/optional/mlops/mlops-research-dspy.md) | d. |\n"
        "| [**axolotl**](../user-guide/skills/optional/mlops/mlops-training-axolotl.md) | a. |\n",
        encoding="utf-8",
    )

    changed = _reconcile_skill_docs_order(str(candidate))
    assert changed == ["website/docs/reference/optional-skills-catalog.md"]
    rows = [ln for ln in catalog.read_text().splitlines() if ln.startswith("| [**")]
    assert "axolotl" in rows[0]
    assert "dspy" in rows[1]
    assert _reconcile_skill_docs_order(str(candidate)) == []


def test_reconcile_fork_skill_sidebars_adds_missing_category_entry(tmp_path):
    """A fork-only skill preserved into the tree needs a sidebar doc id.

    The Skills sidebar is upstream-derived and lacks the entry; insert it as
    its own item line inside the category's items array (idempotent).
    """
    candidate = tmp_path / "candidate"
    skill = candidate / "optional-skills" / "creative" / "blender-mcp" / "SKILL.md"
    skill.parent.mkdir(parents=True)
    skill.write_text("name: blender-mcp\n", encoding="utf-8")

    sidebar = candidate / "website" / "sidebars.ts"
    sidebar.parent.mkdir(parents=True, exist_ok=True)
    sidebar.write_text(
        "        {\n"
        "          type: 'category',\n"
        "          label: 'creative',\n"
        "          key: 'skills-optional-creative',\n"
        "          items: [\n"
        "            'user-guide/skills/optional/creative/creative-archify',\n"
        "          ],\n"
        "        },\n",
        encoding="utf-8",
    )

    preserved = ["optional-skills/creative/blender-mcp/SKILL.md"]
    assert _reconcile_fork_skill_sidebars(str(candidate), preserved) == [
        "website/sidebars.ts"
    ]
    text = sidebar.read_text(encoding="utf-8")
    assert (
        "creative-archify',\n"
        "            'user-guide/skills/optional/creative/creative-blender-mcp',\n"
        "          ]," in text
    )
    assert _reconcile_fork_skill_sidebars(str(candidate), preserved) == []


def _upstream_prepare_package_json() -> str:
    payload = {"scripts": {"prepare": f'node -e "{_UPSTREAM_PREPARE_SCRIPT}"'}}
    return json.dumps(payload, indent=2) + "\n"


def test_reconcile_vercel_prepare_hardens_hook_install(tmp_path):
    """Vercel installs with .git present but no devDeps -> lefthook absent.

    The upstream ``prepare`` then exits 127 and fails the deployment before the
    build.  Harden it to probe lefthook, and remain idempotent.
    """
    candidate = tmp_path / "candidate"
    pkg = candidate / "package.json"
    pkg.parent.mkdir(parents=True)
    pkg.write_text(_upstream_prepare_package_json(), encoding="utf-8")

    assert _reconcile_vercel_prepare(str(candidate)) is True
    assert _reconcile_vercel_prepare(str(candidate)) is False
    script = json.loads(pkg.read_text(encoding="utf-8"))["scripts"]["prepare"]
    assert script == f'node -e "{_HARDENED_PREPARE_SCRIPT}"'
    assert "!existsSync('.git')" in script
    assert "['--version']" in script


def test_reconcile_vercel_prepare_leaves_fork_variant_untouched(tmp_path):
    """A fork-authored prepare script is never rewritten."""
    candidate = tmp_path / "candidate"
    pkg = candidate / "package.json"
    pkg.parent.mkdir(parents=True)
    pkg.write_text(
        json.dumps({"scripts": {"prepare": "echo fork-owned"}}), encoding="utf-8"
    )
    assert _reconcile_vercel_prepare(str(candidate)) is False
    assert json.loads(pkg.read_text(encoding="utf-8"))["scripts"]["prepare"] == "echo fork-owned"


def test_reconcile_vercel_prepare_exits_zero_without_lefthook(tmp_path):
    """Behaviour: with .git but no lefthook on PATH, prepare must exit 0."""
    node = shutil.which("node")
    if node is None:
        pytest.skip("node is not available")

    candidate = tmp_path / "candidate"
    pkg = candidate / "package.json"
    pkg.parent.mkdir(parents=True)
    pkg.write_text(_upstream_prepare_package_json(), encoding="utf-8")
    assert _reconcile_vercel_prepare(str(candidate)) is True

    (candidate / ".git").mkdir()
    prepare = json.loads(pkg.read_text(encoding="utf-8"))["scripts"]["prepare"]
    inner = prepare[len('node -e "') : -1]
    result = subprocess.run(
        [node, "-e", inner],
        cwd=candidate,
        env={**os.environ, "PATH": str(candidate)},
        capture_output=True,
        text=True,
    )
    assert result.returncode == 0, result.stderr


def test_reconcile_portable_shebang_rewrites_embedded_bash_payload(tmp_path):
    """An embedded ``#!/bin/bash`` in a TS payload is a Windows footgun.

    lint.yml's "Require portable Bash shebangs" step fails it; the corrective
    rewrite is ``#!/usr/bin/env bash`` and must be idempotent.
    """
    candidate = tmp_path / "candidate"
    script = candidate / "scripts" / "gen.ts"
    script.parent.mkdir(parents=True)
    script.write_bytes(b'return `#!/bin/bash\nset -u\n')
    stray = candidate / "src" / "ok.py"
    stray.parent.mkdir(parents=True)
    stray.write_bytes(b'#!/usr/bin/env bash\n#!/bin/sh\n')

    assert _reconcile_portable_shebang(str(candidate)) == ["scripts/gen.ts"]
    assert b"#!/usr/bin/env bash" in script.read_bytes()
    assert stray.read_bytes() == b'#!/usr/bin/env bash\n#!/bin/sh\n'
    assert _reconcile_portable_shebang(str(candidate)) == []


def test_update_gate_allows_engine_registry_retirement(tmp_path):
    """The owned-assets registry can shrink engine-side without hand-editing
    the fork: old fork registry sources the authoritative registry no longer
    owns are sanctioned retirements (reviewable via the engine manifest
    diff), so the fork-consistency gate passes instead of failing local_only.
    Mirrors PR #101's owned-registry prune."""
    hermes = _hermes_repo(tmp_path)
    src = tmp_path / "hermes-agent"
    (src / "static" / "img").mkdir(parents=True, exist_ok=True)
    (src / "static" / "img" / "banner.png").write_bytes(b"HERMES-BANNER-BYTES")
    subprocess.run(["git", "-C", str(src), "add", "-A"], check=True)
    subprocess.run(["git", "-C", str(src), "commit", "-q", "-m", "add banner"], check=True)
    baseline = subprocess.check_output(
        ["git", "-C", str(src), "rev-parse", "HEAD"], text=True
    ).strip()

    # The fork was previously branded with the OLD 2-asset registry.
    fork = tmp_path / "nastech-agent"
    fork.mkdir()
    (fork / "manifest.json").write_text(json.dumps({"upstream_sha": baseline}))
    (fork / "config" / "owned-assets").mkdir(parents=True)
    (fork / "config" / "owned-assets" / "manifest.json").write_text(json.dumps({
        "static/img/banner.png": "banner.png",
        "static/img/old-banner.png": "old-banner.png",
    }))
    (fork / "config" / "owned-assets" / "banner.png").write_bytes(b"FORK-BANNER")
    (fork / "config" / "owned-assets" / "old-banner.png").write_bytes(b"FORK-OLD-BANNER")
    (fork / "static" / "img").mkdir(parents=True)
    (fork / "static" / "img" / "banner.png").write_bytes(b"FORK-BANNER")
    (fork / "static" / "img" / "old-banner.png").write_bytes(b"FORK-OLD-BANNER")

    # The NEW engine registry pruned old-banner.png (#101-style shrink).
    registry = tmp_path / "config" / "owned-assets"
    registry.mkdir(parents=True)
    (registry / "banner.png").write_bytes(b"ENGINE-BANNER")
    (registry / "manifest.json").write_text(json.dumps({
        "static/img/banner.png": "banner.png",
    }))
    owned = OwnedAssets(root=str(registry))

    result = UpdateManager(
        str(tmp_path / "Updates-Commits"),
        hermes_url=hermes, owned=owned, fork_root=str(fork),
    ).run()
    assert result.gate, result.fork.summary()
    statuses = result.fork.statuses
    assert statuses.get("registry_retired") == 1, statuses
    assert not statuses.get("missing") and not statuses.get("local_only"), statuses
    # pruned registry source is gone from the candidate; the retained one stays
    snap_owned = os.path.join(result.dir, "config", "owned-assets")
    assert os.path.exists(os.path.join(snap_owned, "banner.png"))
    assert not os.path.exists(os.path.join(snap_owned, "old-banner.png"))


def test_reconcile_managed_gateway_wire_headers_restores_product_token(tmp_path):
    """Branding collapses the two-token ``x-<org>-<product>-`` prefix.

    Upstream names correlation headers ``x-nous-hermes-<field>``; the fork's
    token rules map both ``nous`` and ``hermes`` to ``nastech``, collapsing the
    compound to ``x-nastech-nastech-``.  The wire-identity test guards the
    *product* prefix, so branded it matches its own headers.  Give the product
    token its own name again.
    """
    root = tmp_path / "branded"
    (root / "tools").mkdir(parents=True)
    (root / "tests" / "tools").mkdir(parents=True)
    source = root / "tools" / "managed_gateway_identity.py"
    source.write_text(
        'SESSION_HEADER = "x-nastech-nastech-session"\n'
        'TURN_HEADER = "x-nastech-nastech-turn"\n',
        encoding="utf-8",
    )
    test = root / "tests" / "tools" / "test_connector_wire_identity.py"
    test.write_text(
        '    headers = {k for k in first if k.startswith("x-nastech-nastech-")}\n'
        '    assert not any(k.startswith("x-nastech-") for k in first)\n',
        encoding="utf-8",
    )

    changed = _reconcile_managed_gateway_wire_headers(str(root))
    assert changed == [
        "tools/managed_gateway_identity.py",
        "tests/tools/test_connector_wire_identity.py",
    ]
    source_text = source.read_text(encoding="utf-8")
    assert "x-nastech-nastech-" not in source_text
    assert '"x-nastech-agent-session"' in source_text
    test_text = test.read_text(encoding="utf-8")
    assert 'startswith("x-nastech-agent-")' in test_text
    assert 'startswith("x-agent-")' in test_text
    assert "x-nastech-nastech-" not in test_text

    # Idempotent: the compound token is gone, so nothing matches again.
    assert _reconcile_managed_gateway_wire_headers(str(root)) == []


def test_reconcile_managed_gateway_wire_headers_noop_without_compound_token(tmp_path):
    """An unskewed (upstream) file has no ``x-nastech-nastech-`` to fix."""
    root = tmp_path / "branded"
    (root / "tools").mkdir(parents=True)
    source = root / "tools" / "managed_gateway_identity.py"
    source.write_text('SESSION_HEADER = "x-nous-hermes-session"\n', encoding="utf-8")
    (root / "tests" / "tools").mkdir(parents=True)
    test = root / "tests" / "tools" / "test_connector_wire_identity.py"
    test.write_text(
        'assert not any(k.startswith("x-hermes-") for k in first)\n',
        encoding="utf-8",
    )

    assert _reconcile_managed_gateway_wire_headers(str(root)) == []
    assert source.read_text(encoding="utf-8") == 'SESSION_HEADER = "x-nous-hermes-session"\n'
    assert 'x-hermes-' in test.read_text(encoding="utf-8")


def test_reconcile_connector_test_guest_offline_pins_both_fixtures(tmp_path):
    """The fork runs no portal, so ``ensure_guest_identity`` 503s.

    Both connector RPC modules must pin the identity helper (via both of its
    import paths) so the tests exercise reissue/alias logic, not the network.
    """
    root = tmp_path / "branded"
    tg = root / "tests" / "tui_gateway"
    tg.mkdir(parents=True)
    accounts = tg / "test_connector_accounts_rpc.py"
    accounts.write_text(
        "@pytest.fixture(autouse=True)\n"
        "def _gate(monkeypatch):\n"
        "    live.reset_for_tests()\n"
        '    monkeypatch.setattr("tools.connectors.connectors_available", lambda: True)\n'
        "    yield\n",
        encoding="utf-8",
    )
    operation = tg / "test_connector_operation_rpc.py"
    operation.write_text(
        "@pytest.fixture\n"
        "def owned(monkeypatch):\n"
        "    live.reset_for_tests()\n"
        "    with ExitStack() as stack:\n"
        "        yield\n",
        encoding="utf-8",
    )

    changed = _reconcile_connector_test_guest_offline(str(root))
    assert changed == [
        "tests/tui_gateway/test_connector_accounts_rpc.py",
        "tests/tui_gateway/test_connector_operation_rpc.py",
    ]
    for path in (accounts, operation):
        text = path.read_text(encoding="utf-8")
        assert (
            '    monkeypatch.setattr("tools.connectors.ensure_guest_identity", lambda: None)\n'
            in text
        )
        assert (
            '    monkeypatch.setattr("tools.connectors.managed.ensure_guest_identity", '
            "lambda: None)\n" in text
        )

    # Idempotent: the patch block is present, so the guard skips both.
    assert _reconcile_connector_test_guest_offline(str(root)) == []


def test_reconcile_connector_test_guest_offline_skips_unrelated_tree(tmp_path):
    """A tree without the fixture needles is left byte-identical."""
    root = tmp_path / "branded"
    tg = root / "tests" / "tui_gateway"
    tg.mkdir(parents=True)
    path = tg / "test_connector_accounts_rpc.py"
    original = "def test_plain():\n    assert True\n"
    path.write_text(original, encoding="utf-8")
    assert _reconcile_connector_test_guest_offline(str(root)) == []
    assert path.read_text(encoding="utf-8") == original


# The verbatim upstream step the admission rule anchors on: hermes-agent
# 86fa9e6ca1 ``.github/workflows/plugin-catalog-ci.yml`` lines 62-118, before
# branding (branding only renames the word ``hermes`` in one comment line the
# rewrite never touches).
_UPSTREAM_CHANGED_ENTRIES_STEP = (
    "      - name: Find changed catalog entries\n"
    "        id: changed\n"
    "        run: |\n"
    "          set -euo pipefail\n"
    "          # HEAD is the PR merge commit: diffing it against its first parent is\n"
    "          # exactly what the PR would land. Refuse anything else rather than\n"
    "          # silently diffing a single commit.\n"
    "          if ! git rev-parse -q --verify 'HEAD^2' >/dev/null; then\n"
    '            echo "::error::expected the pull_request merge commit as HEAD"\n'
    "            exit 1\n"
    "          fi\n"
    "          CHANGED=$(git diff --name-only --diff-filter=AMRT 'HEAD^1' HEAD \\\n"
    "            -- 'plugin-catalog/*.yaml' 'plugin-catalog/*.yml')\n"
    "          CHANGED=$(printf '%s' \"$CHANGED\" | grep -v '/removed\\.yaml$' || true)\n"
    '          if [ -n "$CHANGED" ]; then\n'
    "            ALL=$(git diff --name-only 'HEAD^1' HEAD)\n"
    "            OUTSIDE=$(printf '%s' \"$ALL\" | "
    "grep -vE '^(plugin-catalog|contributors/emails)/' || true)\n"
    '            if [ -n "$OUTSIDE" ]; then\n'
    '              echo "::error::catalog entry PRs may only touch '
    'plugin-catalog/** and contributors/emails/**, found:"\n'
    "              printf '%s' \"$OUTSIDE\" | tr '\\0\\n' ' '\n"
    "              echo\n"
    "              exit 1\n"
    "            fi\n"
    "          fi\n"
    '          echo "Changed catalog entries:"\n'
    '          echo "${CHANGED:-<none>}"\n'
    "          {\n"
    "            echo 'files<<__EOF__'\n"
    '            echo "$CHANGED"\n'
    "            echo '__EOF__'\n"
    '          } >> "$GITHUB_OUTPUT"\n'
)

_UPSTREAM_PLUGIN_CATALOG_CI = (
    "name: Plugin Catalog CI\n"
    "on:\n"
    "  pull_request:\n"
    "    paths:\n"
    '      - "plugin-catalog/**"\n'
    "jobs:\n"
    "  pinned-source-validate:\n"
    "    steps:\n"
    + _UPSTREAM_CHANGED_ENTRIES_STEP
    + "      - name: Clone each entry at its pinned sha and validate\n"
    "        run: echo validated\n"
)


def _write_plugin_catalog_ci(tmp_path, text):
    root = tmp_path / "branded"
    wf = root / ".github" / "workflows"
    wf.mkdir(parents=True)
    target = wf / "plugin-catalog-ci.yml"
    target.write_text(text, encoding="utf-8")
    return root, target


def _changed_entries_step_body(text):
    """Extract the reconciled ``Find changed catalog entries`` block scalar."""
    start = text.index("        run: |\n") + len("        run: |\n")
    end = text.index("\n      - name: Clone each entry", start)
    return text[start:end]


def _catalog_merge_repo(tmp_path, changed_paths, slug):
    """A repo whose HEAD is a pull_request-shaped merge commit (HEAD^2 exists).

    ``changed_paths`` arrive on the second parent, exactly like a PR branch:
    ``HEAD^1..HEAD`` diffs to those files and nothing else.
    """
    repo = tmp_path / f"repo-{slug}"
    repo.mkdir()

    def _git(*args):
        subprocess.run(
            ["git", "-c", "user.email=t@t", "-c", "user.name=t", "-C", str(repo), *args],
            check=True,
            capture_output=True,
        )

    _git("init", "-q", "-b", "main")
    (repo / "README.md").write_text("base\n", encoding="utf-8")
    _git("add", "README.md")
    _git("commit", "-q", "-m", "base")
    _git("checkout", "-q", "-b", "pr")
    for rel in changed_paths:
        path = repo / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("entry: 1\n", encoding="utf-8")
    _git("add", "-A")
    _git("commit", "-q", "-m", "pr change")
    _git("checkout", "-q", "main")
    _git("merge", "-q", "--no-ff", "-m", "merge", "pr")
    return repo


def _changed_entries_script(text):
    """De-block the reconciled step body into a runnable bash script."""
    body = _changed_entries_step_body(text)
    return "\n".join(line[10:] if line.startswith(" " * 10) else line for line in body.splitlines())


def _run_changed_entries_step(tmp_path, script, *, head_ref, head_repo, changed_paths):
    slug = f"{head_ref}-{head_repo}".replace("/", "-")
    repo = _catalog_merge_repo(tmp_path, changed_paths, slug)
    out_file = tmp_path / f"output-{slug}"
    script = script.replace("${{ github.event.pull_request.head.repo.full_name }}", head_repo)
    env = {
        "PATH": os.environ.get("PATH", ""),
        "HOME": os.environ.get("HOME", "/tmp"),
        "GITHUB_HEAD_REF": head_ref,
        "GITHUB_OUTPUT": str(out_file),
    }
    proc = subprocess.run(
        ["bash"],
        input=script,
        capture_output=True,
        text=True,
        cwd=repo,
        env=env,
    )
    output = out_file.read_text(encoding="utf-8") if out_file.exists() else ""
    return proc, output


def test_reconcile_plugin_catalog_admission_exempts_sync_head(tmp_path):
    """The guard block is inserted in front of the untouched data-only body."""
    root, target = _write_plugin_catalog_ci(tmp_path, _UPSTREAM_PLUGIN_CATALOG_CI)

    assert _reconcile_plugin_catalog_admission(str(root)) is True
    text = target.read_text(encoding="utf-8")
    # The exemption keys on BOTH clauses: reserved branch AND same-repo head.
    assert 'if [ "${GITHUB_HEAD_REF:-}" = "100WAYS" ] \\' in text
    assert (
        '&& [ "${{ github.event.pull_request.head.repo.full_name }}" = '
        '"nastechresearch/nastech-agent" ]; then' in text
    )
    # Everything the step does for a real admission PR is preserved verbatim.
    for line in _UPSTREAM_CHANGED_ENTRIES_STEP.splitlines()[3:]:
        assert line in text
    # Only the step header was rewritten: the tail after the anchor is intact.
    anchor = "# HEAD is the PR merge commit:"
    assert text.count(anchor) == 1
    assert _UPSTREAM_CHANGED_ENTRIES_STEP.split(anchor)[1] in text


def test_reconcile_plugin_catalog_admission_is_a_fixed_point(tmp_path):
    root, target = _write_plugin_catalog_ci(tmp_path, _UPSTREAM_PLUGIN_CATALOG_CI)
    assert _reconcile_plugin_catalog_admission(str(root)) is True
    once = target.read_bytes()
    assert _reconcile_plugin_catalog_admission(str(root)) is False
    assert target.read_bytes() == once


def test_reconcile_plugin_catalog_admission_guard_behaviour(tmp_path):
    """The reconciled step EXEMPTS only same-repo 100WAYS heads and still
    enforces data-only admission for everyone else -- executed, not asserted
    about the text: the script body is extracted from the reconciled file and
    run with bash against a real merge-commit repo."""
    root, target = _write_plugin_catalog_ci(tmp_path, _UPSTREAM_PLUGIN_CATALOG_CI)
    assert _reconcile_plugin_catalog_admission(str(root)) is True
    script = _changed_entries_script(target.read_text(encoding="utf-8"))

    def run(head_ref, head_repo, changed_paths):
        return _run_changed_entries_step(
            tmp_path,
            script,
            head_ref=head_ref,
            head_repo=head_repo,
            changed_paths=changed_paths,
        )

    # A: the engine's own sync PR -- same repo, reserved branch, PR touches
    # thousands of non-catalog files. Exempt, with an EMPTY file list so the
    # downstream per-entry validation steps are skipped by their own gate.
    proc, output = run(
        "100WAYS",
        "nastechresearch/nastech-agent",
        ["plugin-catalog/timestamp-ref.yaml", "agent/foo.py", "tests/x.py"],
    )
    assert proc.returncode == 0, proc.stderr
    assert "catalog admission gate does not apply" in proc.stdout
    assert output == "files<<__EOF__\n__EOF__\n"

    # B: a cross-repo PR even with a branch NAMED 100WAYS -- the same-repo
    # clause blocks the exemption and the data-only rule fires.
    proc, _ = run(
        "100WAYS",
        "evil-totals/nastech-agent",
        ["plugin-catalog/timestamp-ref.yaml", "agent/foo.py"],
    )
    assert proc.returncode == 1
    assert "may only touch plugin-catalog/**" in proc.stdout

    # C: a same-repo PR from a non-reserved branch (a human shipping an entry
    # plus tooling) -- the branch clause blocks the exemption and it fires too.
    proc, _ = run(
        "add-my-plugin",
        "nastechresearch/nastech-agent",
        ["plugin-catalog/timestamp-ref.yaml", "agent/foo.py"],
    )
    assert proc.returncode == 1
    assert "may only touch plugin-catalog/**" in proc.stdout

    # D: a genuine data-only admission PR from outside still runs the FULL
    # gate: not exempt, entry listed for the pinned-sha validation steps.
    proc, output = run("add-my-plugin", "somebody/else", ["plugin-catalog/new.yaml"])
    assert proc.returncode == 0, proc.stderr
    assert "plugin-catalog/new.yaml" in output


def test_reconcile_plugin_catalog_admission_moved_anchor_raises(tmp_path):
    """A reworded upstream anchor stops the sync instead of silently dropping
    the exemption -- that silent drop is how the 2026-10-13 red was born."""
    moved = _UPSTREAM_PLUGIN_CATALOG_CI.replace(
        "# HEAD is the PR merge commit:", "# HEAD names the PR merge commit:"
    )
    root, target = _write_plugin_catalog_ci(tmp_path, moved)
    with pytest.raises(PluginCatalogAdmissionError, match="plugin-catalog-ci.yml"):
        _reconcile_plugin_catalog_admission(str(root))
    # Still untouched: raising must not half-write the file.
    assert "Fork 100WAYS sync PR" not in target.read_text(encoding="utf-8")
    assert issubclass(PluginCatalogAdmissionError, ValueError)


def test_reconcile_plugin_catalog_admission_skips_missing_workflow(tmp_path):
    """Absent file (an engine-local tree without the upstream workflow) is a
    no-op -- the fail-loud contract covers only trees that carry the file."""
    assert _reconcile_plugin_catalog_admission(str(tmp_path)) is False


def test_reconcile_plugin_catalog_admission_registered_in_reconcile_tree(tmp_path):
    """reconcile_tree must dispatch it, or every sync re-publishes the red."""
    root, target = _write_plugin_catalog_ci(tmp_path, _UPSTREAM_PLUGIN_CATALOG_CI)
    result = reconcile_tree(str(root))
    assert ".github/workflows/plugin-catalog-ci.yml" in result.fixed
    assert "Fork 100WAYS sync PR" in target.read_text(encoding="utf-8")


def _write_plugin_catalog_entry(tmp_path, name, description):
    root = tmp_path / "tree"
    cat = root / "plugin-catalog"
    cat.mkdir(parents=True, exist_ok=True)
    target = cat / name
    target.write_text(
        f'name: {name.removesuffix(".yaml")}\n'
        'version: "0.1.23"\n'
        f'description: "{description}"\n'
        'maintainer: somebody\n',
        encoding="utf-8",
    )
    return root, target


def test_reconcile_plugin_catalog_no_tmp_marks_disclosure(tmp_path):
    """The marker lands on the line above the field; the quoted text is untouched."""
    desc = "writes such as locks under /tmp are disclosed here"
    root, target = _write_plugin_catalog_entry(tmp_path, "memtomem.yaml", desc)
    assert _reconcile_plugin_catalog_no_tmp(str(root)) == ["plugin-catalog/memtomem.yaml"]
    lines = target.read_text(encoding="utf-8").splitlines()
    field = f'description: "{desc}"'
    assert field in lines
    assert lines[lines.index(field) - 1].startswith("# no-tmp: ok")
    assert "upstream OS scratch path" in lines[lines.index(field) - 1]


def test_reconcile_plugin_catalog_no_tmp_is_a_fixed_point(tmp_path):
    """Re-running reconciliation never stacks a second marker."""
    root, target = _write_plugin_catalog_entry(
        tmp_path, "memtomem.yaml", "locks under /tmp"
    )
    assert _reconcile_plugin_catalog_no_tmp(str(root)) == ["plugin-catalog/memtomem.yaml"]
    once = target.read_bytes()
    assert _reconcile_plugin_catalog_no_tmp(str(root)) == []
    assert target.read_bytes() == once
    assert target.read_text(encoding="utf-8").count("no-tmp: ok") == 1


def test_reconcile_plugin_catalog_no_tmp_respects_an_existing_marker(tmp_path):
    """A marker already on the field line is the checker's other opt-out."""
    desc = "locks under /tmp  # no-tmp: ok — already marked"
    root, target = _write_plugin_catalog_entry(tmp_path, "memtomem.yaml", desc)
    before = target.read_bytes()
    assert _reconcile_plugin_catalog_no_tmp(str(root)) == []
    assert target.read_bytes() == before


def test_reconcile_plugin_catalog_no_tmp_ignores_portable_idioms(tmp_path):
    """The fork checker's own exempt spellings never draw a marker."""
    for desc in (
        "use ${TMPDIR:-/tmp} for scratch",
        "stored under /var/tmp or ~/tmp",
        "tmpfs and tmp_path are not a path",
    ):
        root, target = _write_plugin_catalog_entry(tmp_path, "entry.yaml", desc)
        before = target.read_bytes()
        assert _reconcile_plugin_catalog_no_tmp(str(root)) == [], desc
        assert target.read_bytes() == before


def test_reconcile_plugin_catalog_no_tmp_fails_closed_off_a_field(tmp_path):
    """A /tmp token inside a folded value raises instead of corrupting YAML."""
    root = tmp_path / "tree"
    cat = root / "plugin-catalog"
    cat.mkdir(parents=True)
    (cat / "entry.yaml").write_text(
        'description: >\n  a path such as /tmp appears in the continuation\n',
        encoding="utf-8",
    )
    with pytest.raises(PluginCatalogNoTmpError, match="entry.yaml"):
        _reconcile_plugin_catalog_no_tmp(str(root))


def test_reconcile_plugin_catalog_no_tmp_registered_in_reconcile_tree(tmp_path):
    """reconcile_tree must dispatch it or every sync re-publishes the red."""
    root, target = _write_plugin_catalog_entry(
        tmp_path, "memtomem.yaml", "locks under /tmp"
    )
    result = reconcile_tree(str(root))
    assert "plugin-catalog/memtomem.yaml" in result.fixed
    assert "# no-tmp: ok" in target.read_text(encoding="utf-8")


def test_reconcile_pinned_source_clones_names_every_external_ref(tmp_path):
    """The engine workflows that clone Hermes must name the ref they consume.

    A bare ``git clone <url>`` follows whatever NousResearch/hermes-agent's
    default branch is at run time, so an upstream default-branch flip changes
    the revision CI consumes with no diff landing in this repository.
    """
    root = tmp_path / "branded"
    wf = root / ".github" / "workflows"
    wf.mkdir(parents=True)
    stream = wf / "stage-commit-stream.yml"
    stream.write_text(
        "      - name: Fetch\n"
        "        run: |\n"
        "          git clone https://github.com/NousResearch/hermes-agent.git upstream-agent\n",
        encoding="utf-8",
    )
    pages = wf / "pages.yml"
    pages.write_text(
        "          git clone https://github.com/NousResearch/hermes-agent.git upstream-agent\n",
        encoding="utf-8",
    )
    pipeline = wf / "stage-pipeline.yml"
    pipeline.write_text(
        "          if git -c http.version=HTTP/1.1 clone "
        '"$HUNDREDWAYS_HERMES_URL" upstream-agent; then\n',
        encoding="utf-8",
    )

    changed = _reconcile_pinned_source_clones(str(root))

    # Reported in the table's order, so a missing pin is traceable to a row.
    assert changed == [
        ".github/workflows/stage-commit-stream.yml",
        ".github/workflows/pages.yml",
        ".github/workflows/stage-pipeline.yml",
    ]
    assert (
        "git clone --branch main https://github.com/NousResearch/hermes-agent.git "
        "upstream-agent" in stream.read_text(encoding="utf-8")
    )
    assert "--branch main" in pages.read_text(encoding="utf-8")
    assert 'clone --branch main "$HUNDREDWAYS_HERMES_URL"' in pipeline.read_text(
        encoding="utf-8"
    )

    # Idempotent: the pinned needle is now present, so the bare needle is gone.
    assert _reconcile_pinned_source_clones(str(root)) == []


def test_reconcile_pinned_source_clones_registered_in_reconcile_tree(tmp_path):
    """reconcile_tree must carry the pin (a fork-local edit is not durable)."""
    root = tmp_path / "branded"
    wf = root / ".github" / "workflows"
    wf.mkdir(parents=True)
    (wf / "pages.yml").write_text(
        "          git clone https://github.com/NousResearch/hermes-agent.git upstream-agent\n",
        encoding="utf-8",
    )

    result = reconcile_tree(str(root))

    assert ".github/workflows/pages.yml" in result.fixed
    assert "--branch main" in (wf / "pages.yml").read_text(encoding="utf-8")


def test_reconcile_pinned_source_clones_skips_absent_and_raises_on_unknown(tmp_path):
    """Absent = no-op; present in neither shape = fail closed as ValueError."""
    root = tmp_path / "branded"
    wf = root / ".github" / "workflows"
    wf.mkdir(parents=True)
    assert _reconcile_pinned_source_clones(str(root)) == []

    # Already pinned: idempotent no-op, byte-identical output.
    pinned = wf / "pages.yml"
    pinned.write_text(
        "          git clone --branch main "
        "https://github.com/NousResearch/hermes-agent.git upstream-agent\n",
        encoding="utf-8",
    )
    before = pinned.read_bytes()
    assert _reconcile_pinned_source_clones(str(root)) == []
    assert pinned.read_bytes() == before

    # Neither form: the reconciliation cannot reason about the file.
    pinned.write_text("jobs:\n  monitor:\n    steps: []\n", encoding="utf-8")
    with pytest.raises(ValueError) as excinfo:
        _reconcile_pinned_source_clones(str(root))
    assert "pages.yml" in str(excinfo.value)


def test_prompt_surface_snapshot_is_computed_after_domain_migration(tmp_path):
    """The manifest counts characters of the final rendered prompt.

    ``_reconcile_domains`` rewrites hosts inside the prompt ``.txt``; the
    prompt-surface snapshot must run *after* it or ``surfaces.json`` describes
    the pre-migration text (the fork's stale-prompt-surface failure).  Driving
    the real ``reconcile_tree`` proves the dispatch order, not just the math.
    """
    root = tmp_path / "branded"
    snap = root / "tests" / "fixtures" / "prompt_surface"
    prompts = snap / "prompts"
    prompts.mkdir(parents=True)
    (snap / "tools").mkdir(parents=True)
    (prompts / "cli.claude.txt").write_text(
        "===== stable =====\n"
        "Docs live at https://nastechresearch.com/guide today.\n"
        "\n===== context =====\n"
        "Context body.\n"
        "\n===== volatile =====\n"
        "Volatile body.\n",
        encoding="utf-8",
    )
    (snap / "surfaces.json").write_text(
        json.dumps(
            {
                "cli.claude": {
                    # Stale all-zero counts, as an upstream snapshot would be.
                    "prompt_tokens": {"context": 0, "stable": 0, "volatile": 0},
                    "tool_tokens": 0,
                    "tools": [],
                }
            },
            indent=2,
            sort_keys=True,
        )
        + "\n",
        encoding="utf-8",
    )

    result = reconcile_tree(str(root))

    migrated = (prompts / "cli.claude.txt").read_text(encoding="utf-8")
    assert "nastechresearch.com" not in migrated
    assert "nastechresearch.github.io" in migrated
    tiers = _split_prompt_surface_tiers(migrated)
    manifest = json.loads((snap / "surfaces.json").read_text(encoding="utf-8"))
    assert manifest["cli.claude"]["prompt_tokens"] == {
        tier: len(body) // _PROMPT_SURFACE_CHARS_PER_TOKEN
        for tier, body in tiers.items()
    }
    assert "tests/fixtures/prompt_surface/surfaces.json" in result.fixed


def _channel_reader_source() -> str:
    """A minimal branded ``release_channels.py`` carrying the no-UA needle."""
    return (
        "from urllib.request import Request\n"
        "\n"
        "\n"
        "class ChannelReader:\n"
        "    def read_bytes(self):\n"
        "        def read():\n"
        '            with self.opener(Request(url, headers={"Cache-Control": "no-cache"}),'
        " timeout=30) as response:\n"
        "                return response.read()\n"
        "\n"
        "        return read()\n"
    )


def test_reconcile_channel_reader_user_agent(tmp_path):
    """The reader must send a real UA or the workers.dev host 403s (1010)."""
    root = tmp_path / "branded"
    pkg = root / "nastech_cli"
    pkg.mkdir(parents=True)
    target = pkg / "release_channels.py"
    target.write_text(_channel_reader_source(), encoding="utf-8")

    assert _reconcile_channel_reader_user_agent(str(root)) is True
    text = target.read_text(encoding="utf-8")
    assert '"User-Agent": "nastech-update"' in text
    assert '"Cache-Control": "no-cache"' in text
    # The rewrite stays valid Python with the read body intact.
    compile(text, str(target), "exec")

    # Idempotent: the single-line needle is gone, so a second pass is a no-op.
    assert _reconcile_channel_reader_user_agent(str(root)) is False


def test_reconcile_channel_reader_user_agent_skips_missing_file(tmp_path):
    assert _reconcile_channel_reader_user_agent(str(tmp_path)) is False


def test_reconcile_tree_registers_channel_reader_user_agent(tmp_path):
    """The new reconcile must actually run inside ``reconcile_tree``."""
    root = tmp_path / "branded"
    pkg = root / "nastech_cli"
    pkg.mkdir(parents=True)
    target = pkg / "release_channels.py"
    target.write_text(_channel_reader_source(), encoding="utf-8")

    result = reconcile_tree(str(root))
    assert "nastech_cli/release_channels.py" in result.fixed
    text = target.read_text(encoding="utf-8")
    assert '"User-Agent": "nastech-update"' in text
    compile(text, str(target), "exec")


def test_reconcile_channel_reader_user_agent_flags_a_reformatted_reader(tmp_path):
    """A moved reader must fail loudly, not drop the UA and wait for a red canary.

    Upstream reformatting the ``self.opener(Request(...))`` line used to take the
    silent ``False`` path — the same return as "already patched" — so the header
    vanished and only surfaced when the workers.dev edge started answering 403
    (error code: 1010). ``reconcile_tree`` must now propagate
    ``ChannelReaderUserAgentError`` so the ``reconcile`` stage fails the update
    gate at sync time.
    """
    root = tmp_path / "branded"
    pkg = root / "nastech_cli"
    pkg.mkdir(parents=True)
    target = pkg / "release_channels.py"
    target.write_text(
        "from urllib.request import Request\n"
        "\n"
        "\n"
        "class ChannelReader:\n"
        "    def read_bytes(self):\n"
        "        def read():\n"
        "            request = Request(url, headers=self.headers, timeout=30)\n"
        "            with self.opener(request) as response:\n"
        "                return response.read()\n"
        "\n"
        "        return read()\n",
        encoding="utf-8",
    )

    with pytest.raises(ChannelReaderUserAgentError):
        _reconcile_channel_reader_user_agent(str(root))
    with pytest.raises(ChannelReaderUserAgentError):
        reconcile_tree(str(root))


# ---------------------------------------------------------------------------
# Shared-gateway approval-gate ports (upstream eea7c437eb)
# ---------------------------------------------------------------------------
# Upstream eea7c437eb ("fix(security): honour allowlist removals and the plugin
# gate on the shared gateway") closes two gates that stopped holding once one
# long-lived gateway daemon owned every local session.  ``brand_tree`` rewrites
# every upstream-owned file on each sync, so both fixes live in the engine as
# ``_reconcile_*`` ports (see ``hundredways/updates.py``).  The fixtures below
# are the pre-fix and post-fix UPSTREAM text (unbranded); each test brands them
# with the engine's own rules, exactly as ``brand_tree`` would, so the ports are
# proved end to end and the behavioural tests can execute the emitted code.

_APPROVAL_PORT_PREFIX = '''def _permanent_set() -> set:
    """The permanent allowlist that governs the ACTIVE profile. Unscoped (single-profile process,
    or the multiplexer's own launch profile) → the module-level set tests and the CLI seed. A routed
    profile (HERMES_HOME override) → its own set, lazily loaded from ITS ``command_allowlist``: the
    launch profile's "always" approvals must not pre-approve commands for a secondary, nor may a
    secondary's "always" choice be written back into the launch profile's config. Callers hold ``_lock``.
    """
    from hermes_constants import get_hermes_home_override, hermes_home_key
    if get_hermes_home_override() is None:
        return _permanent_approved
    home_key = hermes_home_key()
    approved = _permanent_approved_by_home.get(home_key)
    if approved is None:
        try:
            approved = _read_permanent_allowlist()
        except Exception as e:
            logger.warning("Failed to load permanent allowlist: %s", e)
            approved = set()
        _permanent_approved_by_home[home_key] = approved
    return approved


def is_approved(session_key: str, pattern_key: str) -> bool:
    """Session-scoped or permanent approval. Accepts the canonical key and the legacy
    regex-derived key so existing command_allowlist entries survive key migrations."""
    aliases = _approval_key_aliases(pattern_key)
    with _lock:
        approved = _permanent_set() | _session_approved.get(session_key, set())
    return any(alias in approved for alias in aliases)


def save_permanent_allowlist(patterns: set):
    """Save permanently allowed command patterns to config, reconciling with the file.

    ``command_allowlist`` is a file an operator edits by hand; removing an entry
    there is the documented way to withdraw a standing approval. This process read
    it once at import and ``load_permanent`` only ever unions, so writing the
    in-memory set straight back deleted entries added on disk since import and
    resurrected the ones removed. The result written is ``what is on disk now``
    plus ``what this process approved since its own baseline``; revoked entries are
    also dropped from the governing permanent set so ``is_approved()`` stops
    honouring them. Nothing re-reads the file on the approval hot path.

    ``patterns`` may only ADD: an entry left out of it is not removed, because the
    on-disk list wins for anything this process did not approve itself. Remove
    entries by editing ``command_allowlist`` in config.yaml.
    """
    pass
'''

_APPROVAL_PORT_POSTFIX = '''def _permanent_set() -> set:
    """The permanent allowlist that governs the ACTIVE profile. Unscoped (single-profile process,
    or the multiplexer's own launch profile) → the module-level set tests and the CLI seed. A routed
    profile (HERMES_HOME override) → its own set, lazily loaded from ITS ``command_allowlist``: the
    launch profile's "always" approvals must not pre-approve commands for a secondary, nor may a
    secondary's "always" choice be written back into the launch profile's config. Callers hold ``_lock``.
    """
    from hermes_constants import get_hermes_home_override, hermes_home_key
    if get_hermes_home_override() is None:
        approved, key = _permanent_approved, ""
    else:
        key = hermes_home_key()
        approved = _permanent_approved_by_home.setdefault(key, set())
    _sync_permanent_from_disk(approved, key)
    return approved


def _sync_permanent_from_disk(approved: set, key: str) -> None:
    """Apply hand edits to ``command_allowlist`` made since the last sync. The gateway daemon
    outlives any one session, so an entry the operator removed must stop being honoured now, not
    at restart. Only the on-disk delta is applied: approvals this process made but could not save
    survive. The config read is cached on the file signature. Callers hold ``_lock``."""
    try:
        on_disk = _read_permanent_allowlist()
    except Exception as e:
        logger.warning("Failed to load permanent allowlist: %s", e, exc_info=True)
        return
    baseline = _permanent_baseline_by_home.get(key, set())
    if on_disk == baseline:
        return
    approved.difference_update(baseline - on_disk)
    approved.update(on_disk - baseline)
    _permanent_baseline_by_home[key] = on_disk


def is_approved(session_key: str, pattern_key: str) -> bool:
    """Session-scoped or permanent approval. Accepts the canonical key and the legacy
    regex-derived key so existing command_allowlist entries survive key migrations."""
    aliases = _approval_key_aliases(pattern_key)
    with _lock:
        approved = _permanent_set() | _session_approved.get(session_key, set())
    return any(alias in approved for alias in aliases)


def save_permanent_allowlist(patterns: set):
    """Save permanently allowed command patterns to config, reconciling with the file.

    ``command_allowlist`` is a file an operator edits by hand; removing an entry
    there is the documented way to withdraw a standing approval. This process read
    it once at import and ``load_permanent`` only ever unions, so writing the
    in-memory set straight back deleted entries added on disk since import and
    resurrected the ones removed. The result written is ``what is on disk now``
    plus ``what this process approved since its own baseline``; revoked entries are
    also dropped from the governing permanent set so ``is_approved()`` stops
    honouring them (``_sync_permanent_from_disk`` does the same on every check).

    ``patterns`` may only ADD: an entry left out of it is not removed, because the
    on-disk list wins for anything this process did not approve itself. Remove
    entries by editing ``command_allowlist`` in config.yaml.
    """
    pass
'''

_GATE_PORT_PREFIX = '''async def _plugin_api_runtime_gate(request: Request, call_next):
    """Block requests to disabled plugin API routes at request time.

    :func:`_mount_plugin_api_routes` gates at import time; a plugin disabled
    while running keeps its router mounted until restart, so enforce on every
    ``/api/plugins/{name}/...`` request. Registered BEFORE the auth middlewares
    (runs AFTER them): an unauthenticated caller must get auth's 401, never this
    404, or the status code becomes a plugin-name oracle.
    """
    path = request.url.path
    # parts: ['', 'api', 'plugins', '<name>', ...]
    parts = path.split("/")
    plugin_name = parts[3] if path.startswith("/api/plugins/") and len(parts) >= 4 else ""
    # Only gate authenticated requests. Unauthenticated ones fall through so
    # auth_middleware / the OAuth gate return 401 first and this route can't
    # be used as a plugin-name oracle.
    if plugin_name and (
        getattr(request.state, "token_authenticated", False)
        or getattr(request.app.state, "auth_required", False)
        or _has_valid_session_token(request)
        or _has_valid_query_token(request, path)
    ):
        try:
            from hermes_cli.plugins_cmd import _get_enabled_set, _get_disabled_set
            enabled_set = _get_enabled_set()
            disabled_set = _get_disabled_set()
        except Exception:
            enabled_set = set()
            disabled_set = set()
        plugin = next((p for p in _get_dashboard_plugins() if p.get("name") == plugin_name), None)
        source = plugin.get("source") if plugin else "user"
        blocked = plugin_name in disabled_set or (source == "user" and plugin_name not in enabled_set)
        if blocked and source in ("user", "bundled"):
            return JSONResponse(status_code=404, content={"detail": "Plugin not found"})
    return await call_next(request)
'''

_GATE_PORT_POSTFIX = '''async def _plugin_api_runtime_gate(request: Request, call_next):
    """Block requests to disabled plugin API routes at request time.

    :func:`_mount_plugin_api_routes` gates at import time; a plugin disabled
    while running keeps its router mounted until restart, so enforce on every
    ``/api/plugins/{name}/...`` request. Registered BEFORE the auth middlewares
    (runs AFTER them): an unauthenticated caller must get auth's 401, never this
    404, or the status code becomes a plugin-name oracle.
    """
    path = request.url.path
    # parts: ['', 'api', 'plugins', '<name>', ...]
    parts = path.split("/")
    plugin_name = parts[3] if path.startswith("/api/plugins/") and len(parts) >= 4 else ""
    # Only gate authenticated requests. Unauthenticated ones fall through so
    # auth_middleware / the OAuth gate return 401 first and this route can't
    # be used as a plugin-name oracle. Desktop authenticates with a native ticket.
    if plugin_name and (
        getattr(request.state, "token_authenticated", False)
        or getattr(request.state, "native_http_principal", None)
        or getattr(request.app.state, "auth_required", False)
        or _has_valid_session_token(request)
        or _has_valid_query_token(request, path)
    ):
        try:
            from hermes_cli.plugins_cmd import _get_enabled_set, _get_disabled_set
            enabled_set = _get_enabled_set()
            disabled_set = _get_disabled_set()
        except Exception:
            enabled_set = set()
            disabled_set = set()
        plugin = next((p for p in _get_dashboard_plugins() if p.get("name") == plugin_name), None)
        source = plugin.get("source") if plugin else "user"
        blocked = plugin_name in disabled_set or (source == "user" and plugin_name not in enabled_set)
        if blocked and source in ("user", "bundled"):
            return JSONResponse(status_code=404, content={"detail": "Plugin not found"})
    return await call_next(request)
'''


def _port_branded(text: str) -> str:
    """Brand a fixture the way ``brand_tree`` brands an upstream file."""
    return BrandingRules().transform_text(text)


def _port_normalise_tokens(text: str) -> str:
    """Collapse every brand spelling to ``X`` so a branded fork file and its
    upstream source can be compared for semantic (not spelling) equality."""
    return re.sub(r"(?i)(hermes|nous|nastech)", "X", text)


def _port_write(tmp_path, rel: str, text: str):
    root = tmp_path / "branded"
    target = root / rel
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")
    return root, target


def test_reconcile_gateway_allowlist_live_reload_emits_upstream_post_fix(tmp_path):
    """The port must reproduce upstream's own post-fix text (brand-normalised)."""
    root, target = _port_write(
        tmp_path, "tools/approval.py", _port_branded(_APPROVAL_PORT_PREFIX)
    )

    assert _reconcile_gateway_allowlist_live_reload(str(root)) is True
    emitted = target.read_text(encoding="utf-8")
    expected = _port_branded(_APPROVAL_PORT_POSTFIX)
    assert emitted == expected
    assert _port_normalise_tokens(emitted) == _port_normalise_tokens(expected)
    compile(emitted, str(target), "exec")

    # Idempotent: the helper is the fixed point, so a second pass is a no-op.
    assert _reconcile_gateway_allowlist_live_reload(str(root)) is False


def test_reconcile_gateway_plugin_gate_emits_upstream_post_fix(tmp_path):
    """The native-ticket condition must land exactly as upstream wrote it."""
    root, target = _port_write(
        tmp_path, "nastech_cli/web_server.py", _port_branded(_GATE_PORT_PREFIX)
    )

    assert _reconcile_gateway_plugin_gate_native_ticket(str(root)) is True
    emitted = target.read_text(encoding="utf-8")
    expected = _port_branded(_GATE_PORT_POSTFIX)
    assert emitted == expected
    assert _port_normalise_tokens(emitted) == _port_normalise_tokens(expected)
    compile(emitted, str(target), "exec")

    assert _reconcile_gateway_plugin_gate_native_ticket(str(root)) is False


def test_gateway_security_ports_skip_absent_files(tmp_path):
    """Files upstream may move away: nothing to patch, no error."""
    assert _reconcile_gateway_allowlist_live_reload(str(tmp_path)) is False
    assert _reconcile_gateway_plugin_gate_native_ticket(str(tmp_path)) is False


def test_reconcile_gateway_allowlist_live_reload_flags_a_reshaped_file(tmp_path):
    """A moved ``_permanent_set`` must fail the sync, not silently drop the port."""
    root, _ = _port_write(
        tmp_path,
        "tools/approval.py",
        "def _permanent_set() -> set:\n    return _permanent_approved\n",
    )

    with pytest.raises(GatewayAllowlistReloadError):
        _reconcile_gateway_allowlist_live_reload(str(root))
    with pytest.raises(GatewayAllowlistReloadError):
        reconcile_tree(str(root))


def test_reconcile_gateway_allowlist_live_reload_flags_a_missing_call_site(tmp_path):
    """A present helper with no call site is still the unpatched defect."""
    root, _ = _port_write(
        tmp_path,
        "tools/approval.py",
        "def _sync_permanent_from_disk(approved: set, key: str) -> None:\n"
        "    return None\n",
    )

    with pytest.raises(GatewayAllowlistReloadError):
        _reconcile_gateway_allowlist_live_reload(str(root))


_APPROVAL_SHIM = (
    'try:  # Generated by scripts/move/generate_shims.py; do not edit.\n'
    '    """``tools.approval`` moved to ``approval.gate``."""\n'
    "    pass\n"
    "finally:\n"
    "    pass\n"
)

_APPROVAL_GATE_FIXED = (
    "def _permanent_set() -> set:\n"
    "    approved, key = _permanent_approved, \"\"\n"
    "    _sync_permanent_from_disk(approved, key)\n"
    "    return approved\n"
    "\n"
    "def _sync_permanent_from_disk(approved: set, key: str) -> None:\n"
    "    baseline = _permanent_baseline_by_home.get(key, set())\n"
    "    approved.difference_update(baseline - on_disk)\n"
    "    approved.update(on_disk - baseline)\n"
    "    _permanent_baseline_by_home[key] = on_disk\n"
)

# Upstream's approval/gate.py after the package split grew an optional ``on_disk``
# argument on the helper (managed-worker live config read); the withdrawn-allowlist
# protection is still the same call site + baseline diff.
_APPROVAL_GATE_EXTENDED_FIXED = (
    "def _permanent_set() -> set:\n"
    "    approved, key = _governing_set()\n"
    "    _sync_permanent_from_disk(approved, key)\n"
    "    return approved\n"
    "\n"
    "def _sync_permanent_from_disk("
    "approved: set, key: str, on_disk: Optional[set] = None) -> None:\n"
    "    if on_disk is None:\n"
    "        on_disk = _read_permanent_allowlist_logged(key)\n"
    "    if on_disk is None:\n"
    "        return\n"
    "    baseline = _permanent_baseline_by_home.get(key, set())\n"
    "    if on_disk == baseline:\n"
    "        return\n"
    "    approved.difference_update(baseline - on_disk)\n"
    "    approved.update(on_disk - baseline)\n"
    "    _permanent_baseline_by_home[key] = on_disk\n"
)

_APPROVAL_GATE_UNFIXED = (
    "def _permanent_set() -> set:\n"
    "    return _permanent_approved\n"
)


def test_reconcile_gateway_allowlist_live_reload_accepts_upstream_package_move(tmp_path):
    """Upstream moved the gate to ``approval/gate.py``; the fix there is the fixed point."""
    root, shim = _port_write(tmp_path, "tools/approval.py", _APPROVAL_SHIM)
    gate = root / "approval/gate.py"
    gate.parent.mkdir(parents=True, exist_ok=True)
    gate.write_text(_APPROVAL_GATE_FIXED, encoding="utf-8")

    assert _reconcile_gateway_allowlist_live_reload(str(root)) is False
    # The shim is not rewritten: upstream owns it, and rewriting it would drop
    # the forwarding code that keeps ``tools.approval`` importable.
    assert shim.read_text(encoding="utf-8") == _APPROVAL_SHIM
    assert gate.read_text(encoding="utf-8") == _APPROVAL_GATE_FIXED

    # Idempotent on a second pass.
    assert _reconcile_gateway_allowlist_live_reload(str(root)) is False


def test_reconcile_gateway_allowlist_live_reload_accepts_upstream_extended_helper(tmp_path):
    """Upstream extended ``_sync_permanent_from_disk`` with an ``on_disk`` arg.

    The helper name, call site and revocation diff are still the upstream fix;
    pinning the exact signature would fail the sync on upstream's own post-fix
    text and ship the unported fork behind it.
    """
    root, shim = _port_write(tmp_path, "tools/approval.py", _APPROVAL_SHIM)
    gate = root / "approval/gate.py"
    gate.parent.mkdir(parents=True, exist_ok=True)
    gate.write_text(_APPROVAL_GATE_EXTENDED_FIXED, encoding="utf-8")

    assert _reconcile_gateway_allowlist_live_reload(str(root)) is False
    assert shim.read_text(encoding="utf-8") == _APPROVAL_SHIM
    assert gate.read_text(encoding="utf-8") == _APPROVAL_GATE_EXTENDED_FIXED


def test_reconcile_gateway_allowlist_live_reload_flags_extended_helper_without_revocation(
    tmp_path,
):
    """A helper that exists and is called but never removes revoked entries is still the hole."""
    root, _ = _port_write(tmp_path, "tools/approval.py", _APPROVAL_SHIM)
    gate = root / "approval/gate.py"
    gate.parent.mkdir(parents=True, exist_ok=True)
    gate.write_text(
        "def _permanent_set() -> set:\n"
        "    approved, key = _governing_set()\n"
        "    _sync_permanent_from_disk(approved, key)\n"
        "    return approved\n"
        "\n"
        "def _sync_permanent_from_disk("
        "approved: set, key: str, on_disk: Optional[set] = None) -> None:\n"
        "    return None\n",
        encoding="utf-8",
    )

    with pytest.raises(GatewayAllowlistReloadError):
        _reconcile_gateway_allowlist_live_reload(str(root))


def test_reconcile_gateway_allowlist_live_reload_flags_unfixed_package_move(tmp_path):
    """A shim whose package module lacks the fix must fail, not ship the hole."""
    root, _ = _port_write(tmp_path, "tools/approval.py", _APPROVAL_SHIM)
    gate = root / "approval/gate.py"
    gate.parent.mkdir(parents=True, exist_ok=True)
    gate.write_text(_APPROVAL_GATE_UNFIXED, encoding="utf-8")

    with pytest.raises(GatewayAllowlistReloadError):
        _reconcile_gateway_allowlist_live_reload(str(root))


def test_reconcile_gateway_allowlist_live_reload_flags_package_move_without_gate(tmp_path):
    """A shim that points at a module absent from the tree is a broken move."""
    root, _ = _port_write(tmp_path, "tools/approval.py", _APPROVAL_SHIM)

    with pytest.raises(GatewayAllowlistReloadError):
        _reconcile_gateway_allowlist_live_reload(str(root))


def test_reconcile_gateway_plugin_gate_flags_a_reshaped_file(tmp_path):
    root, _ = _port_write(
        tmp_path, "nastech_cli/web_server.py", "async def _plugin_api_runtime_gate():\n    pass\n"
    )

    with pytest.raises(GatewayPluginGateError):
        _reconcile_gateway_plugin_gate_native_ticket(str(root))
    with pytest.raises(GatewayPluginGateError):
        reconcile_tree(str(root))


def test_reconcile_tree_registers_the_gateway_security_ports(tmp_path):
    root = tmp_path / "branded"
    (root / "tools").mkdir(parents=True)
    (root / "nastech_cli").mkdir(parents=True)
    (root / "tools" / "approval.py").write_text(
        _port_branded(_APPROVAL_PORT_PREFIX), encoding="utf-8"
    )
    (root / "nastech_cli" / "web_server.py").write_text(
        _port_branded(_GATE_PORT_PREFIX), encoding="utf-8"
    )

    result = reconcile_tree(str(root))

    assert "tools/approval.py" in result.fixed
    assert "nastech_cli/web_server.py" in result.fixed


def _port_function_source(source: str, name: str) -> str | None:
    """Source of module-level ``name`` in ``source``, decorators stripped so the
    function can be compiled without the FastAPI app that upstream decorates it with."""
    for node in ast.parse(source).body:
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name == name:
            node.decorator_list = []
            return ast.unparse(node)
    return None


def _install_nastech_constants_stub(monkeypatch):
    """Stand in for the branded ``nastech_constants`` the approval fixture imports."""
    stub = types.ModuleType("nastech_constants")
    stub.get_nastech_home_override = lambda: None  # unscoped, single-profile process
    stub.nastech_home_key = lambda: ""
    monkeypatch.setitem(sys.modules, "nastech_constants", stub)


def _approval_namespace(source: str, disk: set) -> dict:
    """Exec the fixture's approval-check functions over module state, exactly as the
    running gateway holds it: one long-lived process, ``disk`` = config.yaml."""
    namespace = {
        "logger": logging.getLogger("gateway-allowlist-port-test"),
        "_permanent_approved": set(disk),
        "_permanent_approved_by_home": {},
        "_permanent_baseline_by_home": {"": set(disk)},
        "_read_permanent_allowlist": lambda: set(disk),
        "_lock": threading.Lock(),
        "_session_approved": {},
        "_approval_key_aliases": lambda key: {key},
    }
    for name in ("_permanent_set", "_sync_permanent_from_disk", "is_approved"):
        found = _port_function_source(source, name)
        if found is not None:
            exec(found, namespace)
    assert "_permanent_set" in namespace and "is_approved" in namespace
    return namespace


def _assert_allowlist_removal_takes_effect(monkeypatch, source: str) -> None:
    """A hand removal must reach the very next approval check of a live process."""
    _install_nastech_constants_stub(monkeypatch)
    disk = {"rm -rf build", "ls *"}
    namespace = _approval_namespace(source, disk)

    assert namespace["is_approved"]("s1", "rm -rf build") is True  # standing approval

    disk.discard("rm -rf build")  # the operator edits command_allowlist in config.yaml

    # No re-import and no restart: the next check must see the withdrawal.
    assert namespace["is_approved"]("s1", "rm -rf build") is False, (
        "the removal must reach a live process without a restart"
    )
    assert namespace["is_approved"]("s1", "ls *") is True


def test_allowlist_removal_needs_a_restart_on_the_pre_fix_text(monkeypatch):
    """Documents the defect the port closes: a removed ``rm -rf`` stays auto-approved."""
    with pytest.raises(AssertionError, match="without a restart"):
        _assert_allowlist_removal_takes_effect(
            monkeypatch, _port_branded(_APPROVAL_PORT_PREFIX)
        )


def test_allowlist_removal_takes_effect_without_restart_once_reconciled(monkeypatch, tmp_path):
    root, target = _port_write(
        tmp_path, "tools/approval.py", _port_branded(_APPROVAL_PORT_PREFIX)
    )
    assert _reconcile_gateway_allowlist_live_reload(str(root)) is True

    _assert_allowlist_removal_takes_effect(monkeypatch, target.read_text(encoding="utf-8"))


class _FakeJSONResponse:
    """Starlette's ``JSONResponse`` reduced to what the gate returns."""

    def __init__(self, status_code: int = 200, content=None):
        self.status_code = status_code
        self.content = content


def _install_plugins_cmd_stub(monkeypatch, enabled: set, disabled: set):
    """Stand in for the branded ``nastech_cli.plugins_cmd`` the gate imports lazily."""
    plugins_cmd = types.ModuleType("nastech_cli.plugins_cmd")
    plugins_cmd._get_enabled_set = lambda: set(enabled)
    plugins_cmd._get_disabled_set = lambda: set(disabled)
    package = types.ModuleType("nastech_cli")
    package.plugins_cmd = plugins_cmd
    monkeypatch.setitem(sys.modules, "nastech_cli", package)
    monkeypatch.setitem(sys.modules, "nastech_cli.plugins_cmd", plugins_cmd)


def _plugin_gate_response(source: str):
    """Run the fixture's gate for a Desktop native-ticket request to a disabled plugin."""
    found = _port_function_source(source, "_plugin_api_runtime_gate")
    assert found is not None, "fixture lost _plugin_api_runtime_gate"
    namespace = {
        "Request": object,  # only the parameter annotation; never used at runtime
        "JSONResponse": _FakeJSONResponse,
        "_has_valid_session_token": lambda request: False,
        "_has_valid_query_token": lambda request, path: False,
        "_get_dashboard_plugins": lambda: [{"name": "hot", "source": "user"}],
    }
    exec(found, namespace)
    request = types.SimpleNamespace(
        url=types.SimpleNamespace(path="/api/plugins/hot/probe"),
        # Desktop's native ticket, and neither a session token nor the OAuth gate.
        state=types.SimpleNamespace(
            native_http_principal={"profile_id": "default", "purpose": "native-http"}
        ),
        app=types.SimpleNamespace(state=types.SimpleNamespace(auth_required=False)),
    )

    async def call_next(next_request):
        return _FakeJSONResponse(status_code=200)

    return asyncio.run(namespace["_plugin_api_runtime_gate"](request, call_next))


def _assert_plugin_gate_blocks_native_ticket(source: str) -> None:
    response = _plugin_gate_response(source)
    assert response.status_code == 404, "a disabled plugin answered a native-ticket request"
    assert response.content == {"detail": "Plugin not found"}


def test_plugin_gate_ignores_a_native_ticket_on_the_pre_fix_text(monkeypatch):
    """Documents the defect the port closes: Desktop reaches a disabled plugin."""
    _install_plugins_cmd_stub(monkeypatch, enabled={"hot"}, disabled={"hot"})

    with pytest.raises(AssertionError, match="answered a native-ticket request"):
        _assert_plugin_gate_blocks_native_ticket(_port_branded(_GATE_PORT_PREFIX))


def test_plugin_gate_blocks_a_native_ticket_once_reconciled(monkeypatch, tmp_path):
    _install_plugins_cmd_stub(monkeypatch, enabled={"hot"}, disabled={"hot"})
    root, target = _port_write(
        tmp_path, "nastech_cli/web_server.py", _port_branded(_GATE_PORT_PREFIX)
    )
    assert _reconcile_gateway_plugin_gate_native_ticket(str(root)) is True

    _assert_plugin_gate_blocks_native_ticket(target.read_text(encoding="utf-8"))


_TERMUX_DOC_REL = "website/docs/getting-started/termux.md"
_TERMUX_I18N_REL = (
    "website/i18n/zh-Hans/docusaurus-plugin-content-docs/current/"
    "getting-started/termux.md"
)
_TERMUX_DOC_UPSTREAM = (
    "# Nastech on Android with Termux\n"
    "\n"
    "3. Verify its primary fingerprint:\n"
    "\n"
    "   ```bash\n"
    "   gpg --show-keys --with-fingerprint \"$PREFIX/etc/apt/keyrings/nastech-agent.asc\"\n"
    "   ```\n"
    "\n"
    "   The repository key fingerprint is:\n"
    "\n"
    "   ```text\n"
    "   C572 B5FD D1A2 9CCF A9A9 12B6 840B 0848 E139 156D\n"
    "   ```\n"
    "\n"
    "   If the fingerprint differs, stop. Do not disable signature verification.\n"
)


def _write_termux_docs(root):
    """Write the English page and its zh-Hans translation, as upstream ships them."""
    primary = root / _TERMUX_DOC_REL
    i18n = root / _TERMUX_I18N_REL
    for path in (primary, i18n):
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(_TERMUX_DOC_UPSTREAM, encoding="utf-8")
    return primary, i18n


def test_reconcile_termux_apt_signing_key_rewrites_upstreams_fingerprint(tmp_path):
    """The docs must name the fork's key, not the one upstream publishes.

    Upstream hardcodes its own repository fingerprint; branding renames the host
    in the surrounding curl/sources lines but not the fingerprint, and the fork
    cannot sign with a key it does not hold.  Left alone, the page tells every
    user to stop, because the ``key.asc`` the fork publishes is signed by a
    different primary key.
    """
    root = tmp_path / "branded"
    primary, i18n = _write_termux_docs(root)

    assert _reconcile_termux_apt_signing_key(str(root)) == [
        _TERMUX_DOC_REL,
        _TERMUX_I18N_REL,
    ]
    for path in (primary, i18n):
        text = path.read_text(encoding="utf-8")
        assert "7F58 93A2 C517 FF53 185B 7C66 BE65 AFD0 8530 2A09" in text
        assert "C572 B5FD" not in text
        # The rest of the block, including the stop instruction, survives.
        assert "If the fingerprint differs, stop." in text


def test_reconcile_termux_apt_signing_key_is_a_fixed_point(tmp_path):
    """A second pass changes nothing, and reconcile_tree reports it exactly once."""
    root = tmp_path / "branded"
    _write_termux_docs(root)

    result = reconcile_tree(str(root))
    assert _TERMUX_DOC_REL in result.fixed
    assert result.fixed.count(_TERMUX_DOC_REL) == 1

    # The fork fingerprint is the fixed point.
    assert _reconcile_termux_apt_signing_key(str(root)) == []


def test_reconcile_termux_apt_signing_key_flags_a_moved_block(tmp_path):
    """A page that lost its fingerprint must fail the sync, not ship anchorless.

    The fingerprint is the only trust anchor the install instructions give; a
    silent no-op would publish a ``key.asc`` the page never names.
    """
    root = tmp_path / "branded"
    primary = root / _TERMUX_DOC_REL
    primary.parent.mkdir(parents=True, exist_ok=True)
    primary.write_text("# Termux\n\nInstall steps moved elsewhere.\n", encoding="utf-8")

    with pytest.raises(TermuxAptKeyDocError):
        _reconcile_termux_apt_signing_key(str(root))
    with pytest.raises(TermuxAptKeyDocError):
        reconcile_tree(str(root))


def _assets_worker_dir(root):
    path = root / "scripts" / "cloudflare" / "assets-worker"
    path.mkdir(parents=True, exist_ok=True)
    return path


_STALE_WRANGLER = (
    'name = "nastech-agent"\n'
    'main = "src/index.js"\n'
    'compatibility_date = "2026-10-05"\n'
    "workers_dev = true\n"
    "\n"
    "[[kv_namespaces]]\n"
    'binding = "NASTECH_ASSETS"\n'
    'id = "ff12d5a5324d44b599d8319edabc4adb"\n'
)

# The fork's Worker entry point before the Termux fix: a verbatim-key, KV-only
# lookup.  It carries the shapes the reconcile pins on -- the ``[previews]``
# sibling ``const LANDING = `<!doctype html>`` anchor and the pre-fix releases
# block -- so a stale snapshot of this file must be upgraded, not shipped.
_STALE_WORKER_INDEX = (
    "const LANDING = `<!doctype html>\n"
    "<html></html>`;\n"
    "\n"
    "function json(body, status = 200) {\n"
    "  return new Response(JSON.stringify(body), {\n"
    "    status,\n"
    '    headers: { "content-type": "application/json; charset=utf-8" },\n'
    "  });\n"
    "}\n"
    "\n"
    "export default {\n"
    "  async fetch(request, env) {\n"
    "    const path = new URL(request.url).pathname;\n"
    "    // Everything under /releases/ is served from the KV store (publication\n"
    "    // target). Unknown objects answer a protocol-correct 404, never a redirect.\n"
    '    if (path.startsWith("/releases/")) {\n'
    '      const key = path.replace(/^\\/+/, "");\n'
    '      const value = await env.NASTECH_ASSETS.get(key, "text");\n'
    '      return new Response(value ?? "", { status: value === null ? 404 : 200 });\n'
    "    }\n"
    '    return new Response("", { status: 404 });\n'
    "  },\n"
    "};\n"
)


def test_reconcile_assets_worker_config_pins_name_entry_and_previews(tmp_path):
    """The preserved Worker config must match the deployed host the CLI reads."""
    root = tmp_path / "branded"
    worker = _assets_worker_dir(root)
    target = worker / "wrangler.toml"
    target.write_text(_STALE_WRANGLER, encoding="utf-8")
    rel = "scripts/cloudflare/assets-worker/wrangler.toml"

    changed = _reconcile_assets_worker_config(str(root), [rel])

    assert changed == [rel]
    text = target.read_text(encoding="utf-8")
    assert 'name = "nastech-assets"' in text
    assert 'main = "index.js"' in text
    assert "[previews]" in text
    assert "src/index.js" not in text
    # Every other fork-authored byte is untouched.
    assert 'compatibility_date = "2026-10-05"' in text
    assert 'binding = "NASTECH_ASSETS"' in text


def test_reconcile_assets_worker_config_is_idempotent(tmp_path):
    root = tmp_path / "branded"
    worker = _assets_worker_dir(root)
    target = worker / "wrangler.toml"
    target.write_text(_STALE_WRANGLER, encoding="utf-8")
    rel = "scripts/cloudflare/assets-worker/wrangler.toml"

    assert _reconcile_assets_worker_config(str(root), [rel]) == [rel]
    fixed = target.read_text(encoding="utf-8")
    # A second pass has nothing left to pin.
    assert _reconcile_assets_worker_config(str(root), [rel]) == []
    assert target.read_text(encoding="utf-8") == fixed


def test_reconcile_assets_worker_config_only_touches_preserved_paths(tmp_path):
    root = tmp_path / "branded"
    worker = _assets_worker_dir(root)
    target = worker / "wrangler.toml"
    target.write_text(_STALE_WRANGLER, encoding="utf-8")

    # A file the preserve stage did not carry over is left alone.
    assert _reconcile_assets_worker_config(str(root), ["other/file.toml"]) == []
    assert target.read_text(encoding="utf-8") == _STALE_WRANGLER


def test_reconcile_assets_worker_config_skips_missing_file(tmp_path):
    rel = "scripts/cloudflare/assets-worker/wrangler.toml"
    assert _reconcile_assets_worker_config(str(tmp_path), [rel]) == []


def test_pipeline_pins_preserved_assets_worker_config(tmp_path):
    """End to end: preserve carries the fork-only Worker in, the post-preserve
    reconcile pins the config AND upgrades the handler, and the gate stays green.

    ``scripts/cloudflare/assets-worker`` has no upstream source, so a stale
    snapshot restored by an update would otherwise replay
    ``main = "src/index.js"`` (breaking the Cloudflare Workers Builds deploy)
    and the verbatim-key, KV-only handler that 404s every Termux artifact.
    """
    hermes = _hermes_repo(tmp_path)
    baseline = subprocess.check_output(
        ["git", "-C", hermes, "rev-parse", "HEAD"], text=True
    ).strip()
    fork = tmp_path / "nastech-agent"
    worker = _assets_worker_dir(fork)
    (fork / "manifest.json").write_text(json.dumps({"upstream_sha": baseline}))
    (worker / "index.js").write_text(_STALE_WORKER_INDEX, encoding="utf-8")
    (worker / "wrangler.toml").write_text(_STALE_WRANGLER, encoding="utf-8")

    res = UpdateManager(
        str(tmp_path / "Updates-Commits"),
        hermes_url=hermes,
        fork_root=str(fork),
    ).run()

    assert res.gate
    candidate = os.path.join(res.dir, "scripts", "cloudflare", "assets-worker", "wrangler.toml")
    pinned = open(candidate, encoding="utf-8").read()
    assert 'name = "nastech-assets"' in pinned
    assert 'main = "index.js"' in pinned
    assert "[previews]" in pinned
    assert "src/index.js" not in pinned
    # The R2 binding the live Worker needs must survive the replay.
    assert "[[r2_buckets]]" in pinned
    assert 'bucket_name = "nastech-assets"' in pinned
    # And the handler must come out decoding the key and reading R2.
    index = os.path.join(res.dir, "scripts", "cloudflare", "assets-worker", "index.js")
    handler = open(index, encoding="utf-8").read()
    assert "function decodeChannelKey(" in handler
    assert "const object = await env.R2.get(key);" in handler
    assert 'const key = path.replace(/^\\/+/, "");' not in handler


# ---------------------------------------------------------------------------
# Dead configuration produced by the .com -> github.io substitution
# ---------------------------------------------------------------------------

_DEAD_AUTH_CONSTANTS = (
    "AUTH_STORE_VERSION = 1\n"
    "\n"
    "# Nastech Portal defaults\n"
    'DEFAULT_NASTECH_PORTAL_URL = "https://portal.nastechresearch.github.io"\n'
    'DEFAULT_NASTECH_INFERENCE_URL = "https://inference-api.nastechresearch.github.io/v1"\n'
    'DEFAULT_NASTECH_WELCOME_URL = "https://welcome-api.nastechresearch.github.io/v1"\n'
    'DEFAULT_NASTECH_CLIENT_ID = "nastech-cli"\n'
)


def _exec_module(text):
    """Compile+exec a reconciled module body; return its namespace."""
    namespace = {}
    exec(compile(text, "<reconciled>", "exec"), namespace)  # noqa: S102 - test fixture
    return namespace


def test_reconcile_dead_api_defaults_fails_closed(tmp_path):
    """portal/inference/welcome defaults must not silently point at a dead host.

    Verified live: https://portal.nastechresearch.github.io and
    https://inference-api.nastechresearch.github.io/v1 both fail TLS with
    "no alternative certificate subject name matches" (GitHub's certificate
    carries only `*.github.io`, one label).  So the reconciled constant must
    never hand back the dead URL, yet stay safe to stringify and strip: real
    consumers build their authorize/token/JWKS URLs from it while they
    register (nastech-agent#157), so the marker is an RFC 2606 `.invalid`
    origin that names the environment variable to set.  A request then fails
    at DNS -- nothing is ever sent to a host that cannot answer.
    """
    cli = tmp_path / "nastech_cli"
    cli.mkdir()
    (cli / "auth_constants.py").write_text(_DEAD_AUTH_CONSTANTS)

    fixed = _reconcile_dead_api_defaults(str(tmp_path))
    assert fixed == ["nastech_cli/auth_constants.py"]

    text = (cli / "auth_constants.py").read_text()
    # The dead URL survives only as the recorded provenance of the default
    # (the dead_default= argument); it is never the assigned value any more.
    assert '= "https://portal.nastechresearch.github.io"' not in text
    assert '= "https://inference-api.nastechresearch.github.io/v1"' not in text
    assert '= "https://welcome-api.nastechresearch.github.io/v1"' not in text
    assert "DEFAULT_NASTECH_PORTAL_URL = _nastech_endpoint_default(" in text
    assert "_NastechUnconfiguredEndpoint" in text

    namespace = _exec_module(text)
    for name, env in (
        ("DEFAULT_NASTECH_PORTAL_URL", "NASTECH_PORTAL_URL"),
        ("DEFAULT_NASTECH_INFERENCE_URL", "NASTECH_INFERENCE_URL"),
        ("DEFAULT_NASTECH_WELCOME_URL", "NASTECH_WELCOME_URL"),
    ):
        value = namespace[name]
        assert not value, f"{name} must read as unconfigured"
        # Stringifying must NOT raise: consumers -- the dashboard-auth
        # provider among them -- build their authorize/token/JWKS URLs from
        # this constant while they register.  A default whose str() raised
        # took the whole provider down: no auth provider, a fail-closed
        # non-loopback bind that therefore never happened, and
        # ConnectionRefused for every request (nastech-agent#157).  The marker
        # is an RFC 2606 `.invalid` origin instead: no resolver can answer it,
        # so the branded dead origin is still never used and no credential is
        # ever sent to a real host.
        marker = str(value)
        assert "nastechresearch.github.io" not in marker
        assert marker.startswith("https://")
        assert ".invalid" in marker
        assert env.lower().replace("_", "-") in marker
        # The shapes the auth code uses while registering must work.
        assert value.rstrip("/") == marker
        assert f"{value}/models" == f"{marker}/models"
    # an unrelated constant is untouched
    assert namespace["AUTH_STORE_VERSION"] == 1
    assert namespace["DEFAULT_NASTECH_CLIENT_ID"] == "nastech-cli"

    # idempotent: the dead literal is gone, so a second pass changes nothing
    assert _reconcile_dead_api_defaults(str(tmp_path)) == []


def test_reconcile_dead_api_defaults_survives_construction_time_use(tmp_path):
    """A consumer may build URLs from the default while it registers.

    ``plugins/dashboard_auth/nastech`` does ``portal_url.rstrip("/")`` and then
    ``f"{url}/oauth/authorize"`` inside ``NastechDashboardAuthProvider.__init__``.
    While the default raised there, registration died, the dashboard failed
    closed on a non-loopback bind, and every request was refused for the whole
    probe (nastech-agent#157, docker run 39022093014).  The unconfigured default
    must therefore behave like an ordinary string -- and still be unusable.
    """
    cli = tmp_path / "nastech_cli"
    cli.mkdir()
    (cli / "auth_constants.py").write_text(_DEAD_AUTH_CONSTANTS)

    assert _reconcile_dead_api_defaults(str(tmp_path)) == ["nastech_cli/auth_constants.py"]
    namespace = _exec_module((cli / "auth_constants.py").read_text())

    portal = namespace["DEFAULT_NASTECH_PORTAL_URL"]
    base = portal.rstrip("/")  # the provider's first use of the default
    assert base == str(portal)
    assert base.endswith(".invalid")
    assert "nastechresearch.github.io" not in base
    for derived in (f"{base}/oauth/authorize", f"{base}/.well-known/jwks.json"):
        assert derived.startswith("https://")
        assert ".invalid/" in derived

    # the /v1 suffix shape is preserved, so request URLs look the same
    inference = namespace["DEFAULT_NASTECH_INFERENCE_URL"]
    assert str(inference).endswith("/v1")
    assert f"{inference}/models".endswith("/v1/models")


def test_reconcile_dead_api_defaults_honours_configured_env(tmp_path, monkeypatch):
    """An operator-supplied endpoint is used verbatim (rstripped)."""
    cli = tmp_path / "nastech_cli"
    cli.mkdir()
    (cli / "auth_constants.py").write_text(_DEAD_AUTH_CONSTANTS)
    _reconcile_dead_api_defaults(str(tmp_path))
    monkeypatch.setenv("NASTECH_PORTAL_URL", "https://portal.test.invalid/")
    namespace = _exec_module((cli / "auth_constants.py").read_text())
    assert namespace["DEFAULT_NASTECH_PORTAL_URL"] == "https://portal.test.invalid"
    # only the configured variable is replaced; the others stay fail-closed
    assert not namespace["DEFAULT_NASTECH_INFERENCE_URL"]


def test_reconcile_dead_api_defaults_leaves_live_and_apex_hosts(tmp_path):
    """Only dead subdomains are touched; the real worker host and the apex stay."""
    cli = tmp_path / "nastech_cli"
    cli.mkdir()
    (cli / "source_releases.py").write_text(
        '_PUBLIC_BASE = "https://nastech-assets.nastechresearch.workers.dev"\n'
    )
    (cli / "auth_constants.py").write_text(
        'DEFAULT_NASTECH_DOCS_URL = "https://nastechresearch.github.io/nastech-agent/docs"\n'
    )
    assert _reconcile_dead_api_defaults(str(tmp_path)) == []
    assert "_NastechUnconfiguredEndpoint" not in (
        (cli / "auth_constants.py").read_text())


# --- the suite's half of the fail-closed defaults -------------------------

_ENDPOINT_SOURCE = '''
DEFAULT_NASTECH_PORTAL_URL = _nastech_endpoint_default(
    env="NASTECH_PORTAL_URL",
    constant="DEFAULT_NASTECH_PORTAL_URL",
    dead_default="https://portal.nastechresearch.github.io",
)
TELEGRAM_ONBOARDING_DEFAULT_URL = _nastech_endpoint_default(
    env="TELEGRAM_ONBOARDING_DEFAULT_URL",
    constant="TELEGRAM_ONBOARDING_DEFAULT_URL",
    dead_default="https://setup.nastechresearch.github.io/nastech-agent",
)
'''

_CONFTEST_HEAD = (
    "import os\n"
    "\n"
    '_PRE_SANDBOX_NASTECH_HOME = os.environ.get("NASTECH_HOME", "")\n'
    "\n"
    "import json\n"
)


def _suite_tree(tmp_path, source=_ENDPOINT_SOURCE, conftest=_CONFTEST_HEAD):
    """A branded candidate: fail-closed call sites plus the conftest that must read them."""
    root = tmp_path / "candidate"
    (root / "nastech_cli").mkdir(parents=True)
    (root / "nastech_cli" / "auth_constants.py").write_text(source, encoding="utf-8")
    (root / "tests").mkdir()
    (root / "tests" / "conftest.py").write_text(conftest, encoding="utf-8")
    return root


def _pins_of(path):
    """The ``_NASTECH_TEST_ENDPOINTS`` literal, read back out of a written conftest."""
    tree = ast.parse(path.read_text(encoding="utf-8"))
    for node in tree.body:
        if (isinstance(node, ast.Assign)
                and [t.id for t in node.targets] == ["_NASTECH_TEST_ENDPOINTS"]):
            return ast.literal_eval(node.value)
    raise AssertionError("no _NASTECH_TEST_ENDPOINTS assignment")


def test_endpoint_pins_are_derived_from_the_generated_call_sites(tmp_path):
    """The suite asserts the branded origin each default names as its dead_default.

    ``_reconcile_dead_api_defaults`` makes an unconfigured constant read as a
    ``.invalid`` origin, which is the correct answer for a user and the wrong one
    for 99 endpoint-asserting test files (nastech-agent#157 / 100Ways#118).  The
    pins therefore have to be *read out of* the generated call sites: a list typed
    in beside this file drifts the moment upstream adds, renames or drops an
    endpoint, and the failure it produces is a wall of red across the suite.
    """
    root = _suite_tree(tmp_path)

    assert _reconcile_test_endpoint_defaults(str(root)) is True
    path = root / _CONFTEST
    text = path.read_text(encoding="utf-8")
    assert _pins_of(path) == {
        "NASTECH_PORTAL_URL": "https://portal.nastechresearch.github.io",
        "TELEGRAM_ONBOARDING_DEFAULT_URL": (
            "https://setup.nastechresearch.github.io/nastech-agent"),
    }
    # setdefault, so an operator's own configuration still wins.
    assert "os.environ.setdefault(_env_key, _env_value)" in text
    # ahead of every later import: a module-level constant captures the
    # environment at import time, which is the only moment that matters.
    assert text.index("_NASTECH_TEST_ENDPOINTS") < text.index("import json")
    # idempotent, and a second sync re-derives the block from the new call sites
    assert _reconcile_test_endpoint_defaults(str(root)) is False
    assert root.joinpath("tests", "conftest.py").read_text(encoding="utf-8") == text


def test_endpoint_pins_follow_the_constant_that_names_them(tmp_path):
    """Renaming an endpoint upstream needs no edit here -- that is the whole point."""
    root = _suite_tree(
        tmp_path, source=_ENDPOINT_SOURCE.replace("NASTECH_PORTAL_URL", "NAS_PORTAL_URL"))

    assert _reconcile_test_endpoint_defaults(str(root)) is True
    assert set(_pins_of(root / _CONFTEST)) == {
        "NAS_PORTAL_URL", "TELEGRAM_ONBOARDING_DEFAULT_URL"}


def test_endpoint_pins_need_no_block_without_a_fail_closed_default(tmp_path):
    """A tree with no reconciled default gets no block, so the mark stays meaningful."""
    root = _suite_tree(tmp_path, source='PORTAL = "https://portal.example.test"\n')

    assert _reconcile_test_endpoint_defaults(str(root)) is False
    assert _ENDPOINT_PIN_MARK not in (root / _CONFTEST).read_text(encoding="utf-8")


def test_endpoint_pins_fail_loudly_when_conftest_moved_the_anchor(tmp_path):
    """Upstream relocating its environment capture must fail the sync, not the suite."""
    root = _suite_tree(
        tmp_path,
        conftest='import os\n\n_PRE_SANDBOX_NASTECH_HOME = os.environ["NASTECH_HOME"]\n')

    with pytest.raises(NastechSuitePinError) as excinfo:
        _reconcile_test_endpoint_defaults(str(root))
    message = str(excinfo.value)
    assert _CONFTEST in message
    assert "_reconcile_test_endpoint_defaults" in message
    # nothing half-written
    assert _ENDPOINT_PIN_MARK not in (root / _CONFTEST).read_text(encoding="utf-8")


_HOME_PRE = '''

def _processes_with_nastech_home_under(roots) -> list[int]:
    found = []
    for pid in os.listdir("/proc"):
        try:
            environ = Path("/proc", pid, "environ").read_bytes().split(b"\\0")
        except OSError:
            continue
        home = next((item[12:] for item in environ if item.startswith(b"NASTECH_HOME=")), None)
        if home:
            found.append(int(pid))
    return found
'''


def test_nastech_home_env_prefix_binds_the_slice_to_its_literal(tmp_path):
    """Branding lengthened ``HERMES_HOME`` to ``NASTECH_HOME`` and left ``[12:]``.

    The guard that keeps pytest off a real ``NASTECH_HOME`` sliced a leading ``=``
    and matched no path, so it protected nothing and failed by finding nothing --
    invisible from the suite, which is why it needs a rule rather than a fix once.
    """
    root = _suite_tree(tmp_path)
    path = root / _CONFTEST
    path.write_text("import os\nfrom pathlib import Path\n" + _HOME_PRE, encoding="utf-8")

    assert _reconcile_nastech_home_env_prefix(str(root)) is True
    text = path.read_text(encoding="utf-8")
    assert "item[12:]" not in text
    assert 'item.startswith(b"NASTECH_HOME=")' not in text
    assert "item[len(_NASTECH_HOME_PREFIX):]" in text
    ast.parse(text)
    assert _reconcile_nastech_home_env_prefix(str(root)) is False
    assert path.read_text(encoding="utf-8") == text


def test_nastech_home_env_prefix_fails_loudly_when_the_slice_moved(tmp_path):
    root = _suite_tree(tmp_path)
    (root / _CONFTEST).write_text(
        "import os\nfrom pathlib import Path\n"
        + _HOME_PRE.replace('item[12:]', 'item[13:]'),
        encoding="utf-8",
    )

    with pytest.raises(NastechSuitePinError) as excinfo:
        _reconcile_nastech_home_env_prefix(str(root))
    assert "rewrite #" in str(excinfo.value)
    assert "_reconcile_nastech_home_env_prefix" in str(excinfo.value)


def test_nastech_home_env_prefix_steps_aside_when_the_slice_is_gone(tmp_path):
    """Upstream moved the scan to psutil, so there is no offset left to bind.

    ``proc.environ()`` answers a named variable instead of slicing a NUL-split
    buffer, so branding can no longer misplace an offset here. The rule has to
    recognise that and do nothing: a sync that stops to protect a deleted defect
    blocks every landing for a hazard that cannot occur.
    """
    root = _suite_tree(tmp_path)
    path = root / _CONFTEST
    path.write_text(
        "import os\nimport sys\nfrom pathlib import Path\n"
        + '''
def _processes_with_nastech_home_under(roots) -> list[int]:
    import psutil

    found = []
    for proc in psutil.process_iter():
        try:
            home = proc.environ().get("NASTECH_HOME")
        except (psutil.Error, OSError):
            continue
        if home:
            found.append(proc.pid)
    return found
''',
        encoding="utf-8",
    )

    assert _reconcile_nastech_home_env_prefix(str(root)) is False
    assert path.read_text(encoding="utf-8").count("_NASTECH_HOME_PREFIX") == 0


_GUEST_PRE = '''

def _server(tmp_path, monkeypatch):
    launch = tmp_path / "launch"
    launch.mkdir()
    monkeypatch.setattr(server, '_nastech_home', launch)
    return server, launch, bee
'''


def test_guest_identity_stub_matches_the_sibling_connector_tests(tmp_path):
    """The connector RPC path mints a hosted guest before answering ``connectors.list``.

    This fork runs no portal, so the mint always fails and the one connector test
    without the stub that three of its siblings already carries reaches a
    ``{'charge'}`` answer where ``{'charge', 'list'}`` is expected.
    """
    root = tmp_path / "candidate"
    path = root / _GUEST_IDENTITY_TESTS
    path.parent.mkdir(parents=True)
    path.write_text(_GUEST_PRE, encoding="utf-8")

    assert _reconcile_guest_identity_stub(str(root)) is True
    text = path.read_text(encoding="utf-8")
    assert "monkeypatch.setattr('tools.connectors.ensure_guest_identity', lambda: None)" in text
    assert (
        "monkeypatch.setattr('tools.connectors.managed.ensure_guest_identity', lambda: None)"
        in text)
    ast.parse(text)
    assert _reconcile_guest_identity_stub(str(root)) is False
    assert path.read_text(encoding="utf-8") == text


def test_suite_pin_reconciles_are_registered_in_reconcile_tree(tmp_path):
    """``reconcile_tree`` must dispatch the suite rules, or the fork never receives them."""
    root = _suite_tree(tmp_path)
    conftest = root / _CONFTEST
    conftest.write_text(
        "import os\nfrom pathlib import Path\n" + _CONFTEST_HEAD + _HOME_PRE, encoding="utf-8"
    )
    guest = root / _GUEST_IDENTITY_TESTS
    guest.parent.mkdir(parents=True)
    guest.write_text(_GUEST_PRE, encoding="utf-8")

    result = reconcile_tree(str(root))
    assert _CONFTEST in result.fixed
    assert _GUEST_IDENTITY_TESTS in result.fixed
    text = conftest.read_text(encoding="utf-8")
    assert _pins_of(conftest)
    assert "item[len(_NASTECH_HOME_PREFIX):]" in text
    assert "ensure_guest_identity" in guest.read_text(encoding="utf-8")


# --- fork-lane release surface --------------------------------------------

_FORK_LANE_EDITS = (
    (_TAG_ADMISSION_TESTS, _TAG_ADMISSION_TESTS_EDITS),
    (_RELEASE_ENTRYPOINT, _RELEASE_ENTRYPOINT_EDITS),
    (_RELEASE_LANES_TESTS, _RELEASE_LANES_TESTS_EDITS),
    (_RELEASE_CHANNELS_TESTS, _RELEASE_CHANNELS_TESTS_EDITS),
    (_STABLE_RELEASE_TESTS, _STABLE_RELEASE_TESTS_EDITS),
    (_RELEASE_ENTRYPOINT_TESTS, _RELEASE_ENTRYPOINT_TESTS_EDITS),
    (_STABLE_RELEASE_GRAPH_TESTS, _STABLE_RELEASE_GRAPH_TESTS_EDITS),
    (_APPROVALS_SUGGEST_TESTS, _APPROVALS_SUGGEST_TESTS_EDITS),
    (_DOWNLOAD_SURFACE_TESTS, _DOWNLOAD_SURFACE_TESTS_EDITS),
    (_AUTOUPDATE_PROMOTION_TESTS, _AUTOUPDATE_PROMOTION_TESTS_EDITS),
    (_AUTOUPDATE_INSPECTION_TESTS, _AUTOUPDATE_INSPECTION_TESTS_EDITS),
    (_RELEASE_R2_TESTS, _RELEASE_R2_TESTS_EDITS),
    (_RELEASE_ARTIFACTS_TESTS, _RELEASE_ARTIFACTS_TESTS_EDITS),
    (_CANARY_RELEASE_PIPELINE_TESTS, _CANARY_RELEASE_PIPELINE_TESTS_EDITS),
    (_RELEASE_CHANNELS_NATIVE_TESTS, _RELEASE_CHANNELS_NATIVE_TESTS_EDITS),
    (_HTTPS_ORIGIN_HEAD_TESTS, _HTTPS_ORIGIN_HEAD_TESTS_EDITS),
    (_MUSL_BOOTSTRAP_TESTS, _MUSL_BOOTSTRAP_TESTS_EDITS),
    (_CANARY_APT_RETENTION_TESTS, _CANARY_APT_RETENTION_TESTS_EDITS),
    (_DESKTOP_BUILD_CACHE_TESTS, _DESKTOP_BUILD_CACHE_TESTS_EDITS),
    (_BUNDLE_NATIVE_TESTS, _BUNDLE_NATIVE_TESTS_EDITS),
    (_CODE_HEALTH_TESTS, _CODE_HEALTH_TESTS_EDITS),
)


def test_the_edits_under_test_are_the_ones_the_rule_runs():
    """This mirror may not drift from the table the production rule walks.

    The pairs are restated here so each file gets its own parametrised case, which
    is only honest while the two lists name the same files: #156 added a rewrite
    to the rule and left this mirror behind, so a whole release-surface file shipped
    un-patched while the suite stayed green.
    """
    assert [(rel, edits) for rel, _, edits in updates._FORK_LANE_RELEASE] == list(_FORK_LANE_EDITS)


def _anchor(before):
    return before[0] if isinstance(before, (tuple, list)) else before


def _lane_release_tree(tmp_path, rel, edits):
    """A candidate holding one release file at the exact pre-image of its rewrites."""
    root = tmp_path / "candidate"
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(_anchor(before) for before, _ in edits), encoding="utf-8")
    return root, path


def _fork_lane_edits_by_rel():
    """Every fork-lane entry grouped by file, in table order.

    A file may carry two entries under different markers (the lanes rewrite
    and a later surface rewrite), so the fixed-point case runs once per file
    over the concatenation of its entries' pairs.
    """
    grouped: dict[str, list] = {}
    for rel, edits in _FORK_LANE_EDITS:
        grouped.setdefault(rel, []).extend(edits)
    return [(rel, tuple(edits)) for rel, edits in grouped.items()]


@pytest.mark.parametrize("rel, edits", _fork_lane_edits_by_rel(),
                         ids=[rel for rel, _ in _fork_lane_edits_by_rel()])
def test_fork_lane_release_pairs_apply_once_and_reach_a_fixed_point(tmp_path, rel, edits):
    """Every pair matches upstream exactly once, in order, and the result stops there.

    These five files read ``lane_set.DEFAULT``, so on a fork that signs no desktop
    package each of them asserts upstream's full-lane behaviour and fails: the
    lane table disagrees with its own test, ``require_smokes_match_claim`` refuses a
    default that cannot produce desktop smoke results, and the release note calls a
    Termux-only build a partial desktop release.
    """
    root, path = _lane_release_tree(tmp_path, rel, edits)

    entries = [1 for entry_rel, _ in _FORK_LANE_EDITS if entry_rel == rel]
    assert _reconcile_fork_lane_release_surface(str(root)) == [rel] * len(entries)
    text = path.read_text(encoding="utf-8")
    assert text == "".join(after for _, after in edits)
    assert _reconcile_fork_lane_release_surface(str(root)) == []
    assert path.read_text(encoding="utf-8") == text


def test_fork_lane_release_rewrites_current_upstream_tag_admission_test(tmp_path):
    """Rewrite #1 must match upstream's current tag-admission test verbatim.

    Pipeline run 51220573720 failed closed: upstream replaced
    ``test_retired_direct_tag_publishing_jobs_are_removed`` with a shallow
    claim-tag checkout assertion that depends on upstream's explicit
    "Fetch admitted release tag ref" step.  This fork keeps its own checkout
    layout and still renders its builds page from builds-table, so the fork
    test must replace the upstream assertion without weakening either check.
    """
    rel = _TAG_ADMISSION_TESTS
    path = tmp_path / rel
    path.parent.mkdir(parents=True)
    path.write_text(
        "def test_shallow_release_build_checkouts_explicitly_fetch_admitted_claim_tag(tmp_path):\n"
        "    \"\"\"Depth-1 SHA checkouts must explicitly shallow-fetch refs/tags/<claim> without moving\n"
        "    HEAD so stable preparation finds the exact claim tag object and tagger metadata.\"\"\"\n"
        "    jobs = _workflow()[\"jobs\"]\n"
        "    stable_inputs = {\n"
        "        **DOWNLOADABLE_DISPATCHES[\"candidate\"],\n"
        "        \"claim-tag\": \"rc.1-v0.1.2\",\n"
        "        \"claim-object\": \"d\" * 40,\n"
        "    }\n"
        "    canary_inputs = {\n"
        "        **DOWNLOADABLE_DISPATCHES[\"candidate\"],\n"
        "        \"tag\": \"canary.20261210T022429Z-v0.1.2\",\n"
        "        \"claim-tag\": \"\",\n"
        "        \"claim-object\": \"\",\n"
        "    }\n"
        "    dry_inputs = {**DRY_DISPATCH, \"claim-tag\": \"\", \"claim-object\": \"\"}\n"
        "    commit_inputs = {**DOWNLOADABLE_DISPATCHES[\"commit\"], \"claim-tag\": \"\", \"claim-object\": \"\"}\n"
        "    channel_inputs = {**DOWNLOADABLE_DISPATCHES[\"channel\"], \"claim-tag\": \"\", \"claim-object\": \"\"}\n"
        "    step_bodies: set[str] = set()\n"
        "    for job_name in native_builds(jobs).values():\n"
        "        job = jobs[job_name]\n"
        "        steps = job[\"steps\"]\n"
        "        checkout = next(\n"
        "            step for step in steps\n"
        "            if \"checkout\" in step.get(\"uses\", \"\") and \"path\" not in (step.get(\"with\") or {})\n"
        "        )\n"
        "        assert checkout[\"with\"].get(\"fetch-depth\") == 1, job_name\n"
        "        assert checkout[\"with\"].get(\"fetch-tags\") is False, job_name\n"
        "        fetch_step = next(\n"
        "            (step for step in steps if step.get(\"name\") == \"Fetch admitted release tag ref\"),\n"
        "            None,\n"
        "        )\n"
        "        assert fetch_step is not None, f\"{job_name} missing explicit claim tag fetch step\"\n"
        "        step_bodies.add(fetch_step[\"run\"])\n"
        "        needs = admitted(needs_of(job))\n"
        "        assert gate(fetch_step[\"if\"], stable_inputs, needs, job_if=False), job_name\n"
        "        assert gate(fetch_step[\"if\"], dry_inputs, needs, job_if=False), job_name\n"
        "        assert not gate(fetch_step[\"if\"], canary_inputs, needs, job_if=False), job_name\n"
        "        assert not gate(fetch_step[\"if\"], commit_inputs, needs, job_if=False), job_name\n"
        "        assert not gate(fetch_step[\"if\"], channel_inputs,\n"
        "                        admitted(needs_of(job), channel=True), job_if=False), job_name\n"
        "\n"
        "    # Real git behavior: execute the workflow's actual fetch step body against a depth-1\n"
        "    # SHA-only checkout, verifying it restores rc.1-v0.1.2 for the admitted object without\n"
        "    # moving HEAD and fails when the claim object mismatches.\n"
        "    origin, work = _seed_repo(tmp_path)\n"
        "    _git(\"config\", \"uploadpack.allowFilter\", \"true\", cwd=origin)\n"
        "    admitted_sha = _git(\"rev-parse\", \"HEAD\", cwd=work)\n"
        "    _git(\"tag\", \"-a\", \"rc.1-v0.1.2\", \"-m\", \"stable claim\", cwd=work)\n"
        "    claim_obj = _git(\"rev-parse\", \"refs/tags/rc.1-v0.1.2\", cwd=work)\n"
        "    _git(\"push\", \"origin\", \"refs/tags/rc.1-v0.1.2\", cwd=work)\n"
        "\n"
        "    for index, script in enumerate(sorted(step_bodies)):\n"
        "        shallow = tmp_path / f\"shallow-{index}\"\n"
        "        shallow.mkdir()\n"
        "        _git(\"init\", cwd=shallow)\n"
        "        _git(\"remote\", \"add\", \"origin\", str(origin), cwd=shallow)\n"
        "        _git(\"fetch\", \"--no-tags\", \"--depth=1\", \"--filter=blob:none\", \"origin\", admitted_sha, cwd=shallow)\n"
        "        _git(\"checkout\", \"--detach\", \"FETCH_HEAD\", cwd=shallow)\n"
        "        before = subprocess.run(\n"
        "            [_GIT, \"rev-parse\", \"refs/tags/rc.1-v0.1.2\"],\n"
        "            cwd=shallow, capture_output=True, text=True, check=False, env=_child_env(),\n"
        "        )\n"
        "        assert before.returncode != 0\n"
        "\n"
        "        base_env = _child_env(\n"
        "            RELEASE_CLAIM_TAG=\"rc.1-v0.1.2\",\n"
        "            RELEASE_CLAIM_OBJECT=claim_obj,\n"
        "            RELEASE_TAG=\"v0.1.2\",\n"
        "            RELEASE_PHASE=\"candidate\",\n"
        "            ADMITTED_SHA=admitted_sha,\n"
        "            GITHUB_SERVER_URL=\"https://github.com\",\n"
        "            GH_TOKEN=\"test-token\",\n"
        "        )\n"
        "        ok = subprocess.run(\n"
        "            [_BASH, \"-euo\", \"pipefail\", \"-c\", script],\n"
        "            cwd=shallow, capture_output=True, text=True, check=False, env=base_env,\n"
        "        )\n"
        "        assert ok.returncode == 0, ok.stderr\n"
        "        assert _git(\"rev-parse\", \"refs/tags/rc.1-v0.1.2\", cwd=shallow) == claim_obj\n"
        "        assert _git(\"rev-parse\", \"HEAD\", cwd=shallow) == admitted_sha\n"
        "        assert \"tagger \" in _git(\"cat-file\", \"-p\", claim_obj, cwd=shallow)\n"
        "\n"
        "        bad = subprocess.run(\n"
        "            [_BASH, \"-euo\", \"pipefail\", \"-c\", script],\n"
        "            cwd=shallow, capture_output=True, text=True, check=False,\n"
        "            env={**base_env, \"RELEASE_CLAIM_OBJECT\": \"f\" * 40},\n"
        "        )\n"
        "        assert bad.returncode != 0\n"
        , encoding="utf-8",
    )
    assert _reconcile_fork_lane_release_surface(str(tmp_path)) == [rel]
    text = path.read_text(encoding="utf-8")
    assert "def test_retired_direct_tag_publishing_jobs_are_removed():" in text
    assert '"builds-pending"):' in text
    assert "test_shallow_release_build_checkouts_explicitly_fetch_admitted_claim_tag" not in text
    assert _reconcile_fork_lane_release_surface(str(tmp_path)) == []


def test_fork_lane_release_rewrites_current_upstream_lanes_test(tmp_path):
    """Rewrite #1 must match upstream's current default-lanes test verbatim.

    Upstream removed ``test_the_default_builds_everything_but_termux_and_diagnostic_linux``
    and kept only ``test_diagnostic_linux_is_neither_a_bundle_nor_a_candidate``; the
    fork's DEFAULT and canary contract now replace that reduced header.
    """
    rel = "tests/scripts/test_release_lanes.py"
    path = tmp_path / rel
    path.parent.mkdir(parents=True)
    path.write_text(
        "\"\"\"The stable release lanes: what a lane set builds, tests, and records in its claim.\"\"\"\n"
        "import pytest\n"
        "\n"
        "from scripts.releases import lanes as lane_set\n"
        "\n"
        "\n"
        "def test_diagnostic_linux_is_neither_a_bundle_nor_a_candidate():\n"
        "    assert not lane_set.has_bundles([\"linux\"])\n"
        "    assert lane_set.DIAGNOSTIC_CALLS.isdisjoint(lane_set.CANDIDATE_CALLS)\n"
        "\n"
        "\n"
        "@pytest.mark.parametrize(\"kwargs,expected\", [\n"
        "    # The request that motivated lanes: only the Windows bundles and the image, no tests.\n"
        "    ({\"only\": [\"windows\", \"docker\"]}, {\"windows\", \"docker\"}),\n"
        "    ({\"with_\": [\"termux\", \"linux\"]}, set(lane_set.NAMES)),\n"
        "    ({\"without\": [\"macos-arm64\", \"upgrade\"]}, set(lane_set.DEFAULT) - {\"macos-arm64\", \"upgrade\"}),\n"
        "    ({\"only\": [\"windows\"], \"with_\": [\"smoke\"], \"without\": [\"windows\"]}, {\"smoke\"}),\n"
        "    ({\"only\": []}, set()),\n"
        "])\n"
        "def test_select_edits_the_default_or_replaces_it(kwargs, expected):\n"
        "    assert lane_set.select(**kwargs) == expected\n"
        "\n"
        "\n"
        "def test_select_refuses_unknown_and_contradictory_lanes():\n"
        "    with pytest.raises(ValueError, match=\"unknown lane intel\"):\n"
        "        lane_set.select(with_=[\"intel\"])\n"
        "    # macOS Intel is not built, so it is not a lane a release can opt into.\n"
        "    with pytest.raises(ValueError, match=\"unknown lane macos-intel\"):\n"
        "        lane_set.select(with_=[\"macos-intel\"])\n"
        "    with pytest.raises(ValueError, match=\"both name ci\"):\n"
        "        lane_set.select(with_=[\"ci\"], without=[\"ci\"])\n"
        "\n"
        "\n"
        "def test_options_flatten_repeats_and_commas():\n"
        "    assert lane_set.parse_list([\"windows, docker\", \"ci\"]) == [\"windows\", \"docker\", \"ci\"]\n"
        "    assert lane_set.parse_list(None) is None\n"
        "\n"
        "\n"
        "def test_every_desktop_target_has_a_build_lane():\n"
        "    from scripts.releases.desktop_targets import MANIFEST_TARGETS\n"
        "    desktop = {target for target in lane_set.TARGET_LANE if not target.startswith(\"termux/\")}\n"
        "    assert desktop == {f\"{platform}/{arch}\" for platform, arch in MANIFEST_TARGETS}\n"
        "\n"
        "\n"
        "def test_every_job_names_real_lanes():\n"
        "    for job, needs in lane_set.JOB_LANES.items():\n"
        "        assert needs <= {*lane_set.NAMES, *lane_set.DERIVED}, job\n"
        "    for target, lane in lane_set.TARGET_LANE.items():\n"
        "        assert lane in lane_set.NAMES, target\n"
        "    for handoff, lane in lane_set.HANDOFF_LANE.items():\n"
        "        assert lane in {*lane_set.NAMES, *lane_set.DERIVED}, handoff\n"
        "\n"
        "\n"
        "def test_a_job_runs_only_when_every_lane_it_needs_is_on():\n"
        "    windows_only = lane_set.jobs_to_run([\"windows\", \"docker\"])\n"
        "    assert {job for job, runs in windows_only.items() if runs} == {\n"
        "        \"archive-inputs\", \"docker\", \"publish-docker\", \"candidates-win32-arm64\", \"candidates-win32-x64\",\n"
        "        \"candidates-win32-bundle\", \"candidate-manifest\", \"publish-bundles\", \"publishable\"}\n"
        "    # A test lane for something that is not built is inert.\n"
        "    assert not lane_set.jobs_to_run([\"upgrade\", \"windows\"])[\"transitions-darwin-arm64\"]\n"
        "    assert lane_set.jobs_to_run([\"upgrade\", \"macos-arm64\"])[\"transitions-darwin-arm64\"]\n"
        "    # termux-checks needs both the check and the package.\n"
        "    assert not lane_set.jobs_to_run([\"termux-checks\"])[\"termux-checks\"]\n"
        "    assert lane_set.jobs_to_run([\"termux-checks\", \"termux\"])[\"termux-checks\"]\n"
        "    assert not any(lane_set.jobs_to_run([]).values())\n"
        "\n"
        "\n"
        "def test_each_windows_lane_alone_builds_its_own_package_with_the_shared_jobs():\n"
        "    shared = {\"archive-inputs\", \"candidates-win32-arm64\", \"candidates-win32-x64\", \"candidates-win32-bundle\",\n"
        "              \"candidate-manifest\", \"publish-bundles\", \"publishable\"}\n"
        "    for lanes in ([\"windows\"], [\"windows-store\"]):\n"
        "        assert {job for job, runs in lane_set.jobs_to_run(lanes).items() if runs} == shared\n"
        "    # The signed pipeline's test arms need the signed lane, never the Store one.\n"
        "    store_only = lane_set.jobs_to_run([\"windows-store\", \"smoke\", \"upgrade\"])\n"
        "    assert not store_only[\"transitions-win32\"] and not store_only[\"windows-packaged\"]\n"
        "    assert lane_set.jobs_to_run([\"windows\", \"upgrade\"])[\"transitions-win32\"]\n"
        "    # A Store-only release has a manifest and smokes nothing: its bundle is not an install target.\n"
        "    assert lane_set.has_bundles([\"windows-store\"])\n"
        "    assert lane_set.targets([\"windows-store\"]) == frozenset()\n"
        "    assert not lane_set.runs_smokes([\"windows-store\", \"smoke\"])\n"
        "    assert not lane_set.advances_desktop([\"windows-store\", \"macos-arm64\"])\n"
        "    assert lane_set.handoffs([\"windows-store\"], (\"win32-x64\", \"windows-universal\", \"termux\")) == \\\n"
        "        (\"win32-x64\", \"windows-universal\")\n"
        "\n"
        "\n"
        "def test_flags_round_trip_and_refuse_anything_loose():\n"
        "    flags = lane_set.flags([\"windows\", \"docker\"])\n"
        "    assert flags[\"bundles\"] is True and flags[\"macos-arm64\"] is False\n"
        "    assert flags[\"desktop-channel\"] is False\n"
        "    assert lane_set.flags(lane_set.DEFAULT)[\"desktop-channel\"] is True\n"
        "    assert lane_set.from_flags(flags) == {\"windows\", \"docker\"}\n"
        "    assert lane_set.flags([\"docker\"])[\"bundles\"] is False\n"
        "    for bad in (None, {}, {**flags, \"extra\": True}, {**flags, \"ci\": \"true\"},\n"
        "                {name: flags[name] for name in flags if name != \"ci\"}):\n"
        "        with pytest.raises(ValueError, match=\"boolean for every lane\"):\n"
        "            lane_set.from_flags(bad)\n"
        "\n"
        "\n"
        "def test_a_claim_without_a_lanes_revision_keeps_the_store_bundle_it_was_cut_with():\n"
        "    \"\"\"rc.2-v0.22.1 recorded [\"docker\",\"windows\"] when `windows` also built and submitted the Store bundle.\"\"\"\n"
        "    legacy = {\"lanes\": [\"docker\", \"windows\"]}\n"
        "    assert lane_set.claim_lanes(legacy) == {\"docker\", \"windows\", \"windows-store\"}\n"
        "    current = {**legacy, \"lanesRevision\": lane_set.LANES_REVISION}\n"
        "    assert lane_set.claim_lanes(current) == {\"docker\", \"windows\"}\n"
        "    assert lane_set.claim_lanes({\"lanes\": [\"docker\"]}) == {\"docker\"}\n"
        "    with pytest.raises(ValueError, match=\"invalid\"):\n"
        "        lane_set.claim_lanes({**legacy, \"lanesRevision\": 3})\n"
        "\n"
        "\n"
        "def test_a_pre_lanes_claim_reads_only_while_it_left_macos_intel_out():\n"
        "    \"\"\"Published pre-lanes claims carry includeMacosIntel:false; no build can honour true any more.\"\"\"\n"
        "    legacy = {\"skipBundles\": False, \"skipTests\": False}\n"
        "    assert lane_set.claim_lanes({**legacy, \"includeMacosIntel\": False}) == lane_set.DEFAULT\n"
        "    with pytest.raises(ValueError, match=\"invalid: it opts into macOS Intel.*no longer built\"):\n"
        "        lane_set.claim_lanes({**legacy, \"includeMacosIntel\": True})\n"
        "\n"
        "\n"
        "def test_targets_and_handoffs_follow_the_build_lanes():\n"
        "    assert lane_set.targets([\"windows\", \"termux\"]) == {\"windows/x64\", \"windows/arm64\", \"termux/aarch64\"}\n"
        "    assert lane_set.handoffs([\"windows\"], (\"win32-x64\", \"darwin-arm64\", \"windows-universal\", \"termux\")) == \\\n"
        "        (\"win32-x64\", \"windows-universal\")\n"
        "\n"
        "\n"
        "def test_smokes_run_only_for_a_built_desktop_package():\n"
        "    assert lane_set.runs_smokes(lane_set.DEFAULT)\n"
        "    assert not lane_set.runs_smokes([\"smoke\", \"docker\", \"termux\"])\n"
        "    assert not lane_set.runs_smokes([\"windows\"])\n"
        "\n"
        "\n"
        "def test_the_desktop_channel_moves_only_for_the_full_desktop_set():\n"
        "    assert lane_set.advances_desktop(lane_set.DEFAULT)\n"
        "    assert not lane_set.advances_desktop([\"windows\", \"docker\"])\n"
        "    assert not lane_set.advances_desktop([\"macos-arm64\"])\n"
        "    # A release that moves no channel is finished once public.\n"
        "    assert lane_set.moves_channels([\"docker\"]) and lane_set.moves_channels([\"windows\", \"macos-arm64\"])\n"
        "    assert not lane_set.moves_channels([\"windows\"]) and not lane_set.moves_channels([])\n"
        , encoding="utf-8",
    )
    assert _reconcile_fork_lane_release_surface(str(tmp_path)) == [rel]
    text = path.read_text(encoding="utf-8")
    assert "OUT_OF_DEFAULT = {" in text
    assert "def test_the_default_ships_every_lane_this_fork_publishes():" in text
    assert "def test_canary_never_submits_to_the_store_unless_asked():" in text
    assert _reconcile_fork_lane_release_surface(str(tmp_path)) == []


def test_fork_lane_release_rewrites_current_upstream_bundle_native_test(tmp_path):
    """The bundle-native chromium pair must match upstream's split tests.

    Upstream split the macOS-only chromium test into macOS/Linux (defer) and
    Windows (ship for the signing pass) tests. The fork ships unsigned, so
    its pair collapses both back into one all-targets deferral test
    (pipeline run 48569084491 reached the graph rewrite first; this pair was
    drifted behind it).
    """
    rel = "tests/scripts/test_bundle_native.py"
    path = tmp_path / rel
    path.parent.mkdir(parents=True)
    path.write_text(
        '@pytest.mark.parametrize("target", ["darwin-arm64", "darwin-x64", "linux-x64", "linux-arm64"])\n'
        "def test_macos_and_linux_bundles_leave_chromium_to_the_first_use_install(target):\n"
        '    """macOS and Linux bundles leave Chromium to browser.launcher\'s first-use install into the writable store."""\n'
        "    bundled = native._bundle_package_names(target)\n"
        '    assert "chromium" not in bundled\n'
        '    assert {"python", "uv"} <= set(bundled)\n'
        "\n"
        "\n"
        '@pytest.mark.parametrize("target", ["win32-x64", "win32-arm64"])\n'
        "def test_windows_bundles_ship_chromium_for_the_signing_pass(target):\n"
        '    """Smart App Control blocks PM\'s unsigned Chrome for Testing download, so Windows bundles carry Chromium\n'
        '    in the payload store, where the bundle\'s signing pass signs every .exe and .dll."""\n'
        "    bundled = native._bundle_package_names(target)\n"
        '    assert "chromium" in bundled\n'
        '    assert {"python", "uv"} <= set(bundled)\n',
        encoding="utf-8",
    )
    assert _reconcile_fork_lane_release_surface(str(tmp_path)) == [rel]
    text = path.read_text(encoding="utf-8")
    assert "def test_desktop_bundles_leave_chromium_to_the_first_use_install(target):" in text
    assert "test_windows_bundles_ship_chromium_for_the_signing_pass" not in text
    assert _reconcile_fork_lane_release_surface(str(tmp_path)) == []


def test_stable_release_graph_rewrite2_matches_current_upstream(tmp_path):
    """Rewrite #2 must match upstream's current canary-diff block verbatim.

    Upstream added a ``publishable`` job to the canary not-running set
    (100Ways main CI run 49085050028 failed closed on rewrite #2).  The fork
    pair must carry the same set: on the fork the canary also does not run
    publishable, publish-bundles or publish-commit beyond the upgrade jobs.
    """
    from hundredways.updates import _STABLE_RELEASE_GRAPH_TESTS_EDITS

    rel = "tests/ci/test_stable_release_graph.py"
    path = tmp_path / rel
    path.parent.mkdir(parents=True)
    current_old2 = (
        '    termux_jobs = {"candidates-termux", "termux-checks"}\n'
        '    stable_all = lane_set.jobs_to_run(lane_set.NAMES, "stable")\n'
        '    policy_diff = {job for job, policies in lane_set.POLICY_JOBS.items()\n'
        '                   if ("canary" in policies) != ("stable" in policies)}\n'
        '    assert {job for job in canary if canary[job] != stable_all[job]} == policy_diff | upgrade | termux_jobs\n'
        '    # Diagnostic Linux runs on canaries even though a default stable claim leaves it out, while\n'
        '    # Termux remains opt-in via --with termux.\n'
        '    assert {job for job, runs in canary.items() if not runs} == (\n'
        '        {"publish-bundles", "publishable", "publish-commit"} | upgrade | termux_jobs\n'
        '    )\n'
        '    for linux_job in ("candidates-linux-x64", "candidates-linux-arm64"):\n'
        '        assert canary[linux_job] and not lane_set.jobs_to_run(lane_set.DEFAULT)[linux_job], linux_job\n'
        '    canary_with_termux = lane_set.jobs_to_run(lane_set.select(policy="canary", with_=["termux"]), "canary")\n'
        '    for termux_job in termux_jobs:\n'
        '        assert not canary[termux_job] and not lane_set.jobs_to_run(lane_set.DEFAULT)[termux_job], termux_job\n'
        '        assert canary_with_termux[termux_job], termux_job\n'
    )
    old1 = _STABLE_RELEASE_GRAPH_TESTS_EDITS[0][0]
    old3 = _STABLE_RELEASE_GRAPH_TESTS_EDITS[2][0]
    path.write_text(old1 + current_old2 + old3, encoding="utf-8")

    assert _reconcile_fork_lane_release_surface(str(tmp_path)) == [rel]
    text = path.read_text(encoding="utf-8")
    assert '"publishable"' in text
    assert _reconcile_fork_lane_release_surface(str(tmp_path)) == []


def test_fork_lane_release_noops_on_a_tree_without_the_release_files(tmp_path):
    """A pre-lane tree has nothing to align: absence is a no-op, not an error."""
    assert _reconcile_fork_lane_release_surface(str(tmp_path / "empty")) == []


_UNSIGNED_LEG_LOOP = (
    r'for name in \(([^)]*)\):\n'
    r'        assert jobs\[name\]\["with"\]\["skip-signed"\] == "true", name'
)


def test_the_release_graph_contract_names_every_unsigned_desktop_leg(tmp_path):
    """The graph test reads the workflow the caller-leg rewrite patches.

    ``tests/ci/test_stable_release_graph.py`` checks that each candidate leg's inputs
    reach the reusable builder, and it hard-codes upstream's inverted Windows
    expression.  Once every desktop leg declares ``skip-signed: true`` that line is
    the red the fork ships with, and it is a *contract* red: it only goes green again
    if the legs go back to signing conditionally -- the opposite of this fork's policy.
    """
    root, path = _lane_release_tree(
        tmp_path, _STABLE_RELEASE_GRAPH_TESTS, _STABLE_RELEASE_GRAPH_TESTS_EDITS
    )

    assert _reconcile_fork_lane_release_surface(str(root)) == [_STABLE_RELEASE_GRAPH_TESTS]

    text = path.read_text(encoding="utf-8")
    assert _quoted_in(_UNSIGNED_LEG_LOOP, text) == {
        "candidates-darwin-arm64",
        "candidates-win32-arm64",
        "candidates-win32-x64",
        "candidates-win32-bundle",
    }
    assert '["with"]["skip-signed"] == "${{ !fromJSON' not in text
    # The Store lane stays lane-gated: this fork still submits nothing to Partner Center.
    assert 'jobs[name]["with"]["skip-store"] == store_off, name' in text
    # The marker is what makes the rewrite idempotent, so it must be in the file it guards.
    assert _STABLE_RELEASE_GRAPH_TESTS_MARK in text
    assert _reconcile_fork_lane_release_surface(str(root)) == []


def _quoted_in(pattern: str, text: str, flags: int = 0) -> set:
    """The lane names inside ``pattern``'s capture group; a lost match fails the pairing."""
    found = re.search(pattern, text, flags)
    assert found, f"{pattern!r} no longer matches, so the lane pairing cannot be read"
    return set(re.findall(r'"([a-z0-9-]+)"', found.group(1)))


_UPSTREAM_LANES_SEED = Path(__file__).parent / "fixtures" / "upstream_lanes" / "lanes.txt"


def _opt_in_lane_rows(text: str) -> set:
    """The lane names a lane-table module declares as opt-in (``default=False``)."""
    return set(re.findall(r'Lane\("([a-z0-9-]+)", False,', text))


def _opt_in_lanes_added_by_the_fork(root: Path) -> set:
    """Opt-in lane rows the sync puts into upstream's lane table that it did not ship.

    The whole ``reconcile_tree`` chain runs over upstream's module at the seed -- not
    one rule -- so whichever rule authored a row, the row appears here; subtracting
    what the seed itself opts out of leaves only what the fork added.  It reads the
    module the sync emits, never the engine's source text: a rule that re-inserted a
    lane upstream retired would return its name, and the name would then have to be
    justified in the pairing below rather than in a comment.
    """
    seed = _UPSTREAM_LANES_SEED.read_text(encoding="utf-8")
    released = root / "scripts" / "releases"
    released.mkdir(parents=True)
    (released / "lanes.py").write_text(seed, encoding="utf-8")
    # The lane table owns this tree's signing gate only when the release script
    # imports it, which is the shape the seed ships.
    (released / "stable.py").write_text(
        "from scripts.releases import lanes as lane_set\n", encoding="utf-8")

    updates.reconcile_tree(str(root))

    produced = (released / "lanes.py").read_text(encoding="utf-8")
    return _opt_in_lane_rows(produced) - _opt_in_lane_rows(seed)


def test_fork_lane_release_default_set_and_its_test_agree(tmp_path):
    """The lane test may not name a lane set the lane table does not exclude.

    ``_reconcile_signing_gated_defaults`` writes the fork's ``DEFAULT`` and this
    rule writes the test that asserts it; the lists are hand-typed in separate
    constants, and what the test names is the lane table's own exclusions **plus**
    whatever upstream already leaves opt-in and this fork does not add back.  At
    this revision that second set is empty -- Termux is upstream's only opt-out and
    the fork ships it, and upstream dropped the macOS Intel lane entirely, so the
    fork adds no opt-in row of its own.  A lane added to one and not the other goes
    red in the fork's release suite with nothing pointing at the pairing.
    """
    root, path = _lane_release_tree(tmp_path, _RELEASE_LANES_TESTS, _RELEASE_LANES_TESTS_EDITS)
    assert _reconcile_fork_lane_release_surface(str(root)) == [_RELEASE_LANES_TESTS]

    test_names = _quoted_in(r"OUT_OF_DEFAULT = \{([^}]*)\}", path.read_text(encoding="utf-8"))
    parts = _LANES_DEFAULT_FORK.split("if lane.default\n")[1]
    source_names = _quoted_in(r"^    and lane\.name not in \{([^}]*)\}", parts, re.M)
    added = _quoted_in(r"^\) \| \{([^}]*)\}", parts, re.M)
    # Upstream's own opt-outs, read off the upstream lane-table fixture rather
    # than the retired default assertion the current upstream test no longer has.
    upstream_opt_in = _opt_in_lane_rows(_UPSTREAM_LANES_SEED.read_text(encoding="utf-8"))
    # Lanes this fork puts into the lane table as opt-in rows of its own, read off
    # the module the sync produces: run the reconcile chain over upstream's table at
    # the seed and subtract the rows the seed already declared opt-in.  What remains
    # is only what the fork added -- nothing, because the macOS Intel lane is
    # upstream's to retire and the sync carries that deletion instead of re-growing
    # the row.
    fork_opt_in = _opt_in_lanes_added_by_the_fork(tmp_path / "lane-seed")
    produced = (tmp_path / "lane-seed" / "scripts" / "releases" / "lanes.py").read_text(encoding="utf-8")
    fork_names = set(re.findall(r'Lane\("([a-z0-9-]+)"', produced))
    # Only upstream opt-ins that exist in the fork's lane table belong in OUT_OF_DEFAULT;
    # a lane upstream added but the fork has not adopted yet is not in NAMES.
    upstream_opt_in = upstream_opt_in & fork_names
    assert test_names == source_names | (upstream_opt_in - added) | fork_opt_in
    # Termux is the one lane both sides put back in: it needs no signing.
    assert added == {"termux"}
    assert "termux" not in test_names
    assert fork_opt_in == set()


def test_signing_gated_defaults_keep_termux_on_the_canary_set(tmp_path):
    """Upstream leaves Termux opt-in on canaries; this fork ships it by default."""
    lanes = tmp_path / "scripts" / "releases" / "lanes.py"
    lanes.parent.mkdir(parents=True)
    lanes.write_text(
        _LANES_DEFAULT
        + 'CANARY = frozenset(NAMES) - {"upgrade", "termux"}\n',
        encoding="utf-8",
    )
    assert _reconcile_signing_gated_defaults(str(tmp_path)) is True
    text = lanes.read_text(encoding="utf-8")
    # Fork contract (PR #289): Termux stays on the canary set, while upgrade and
    # windows-store stay out -- canaries never submit to Partner Center.
    assert 'CANARY = frozenset(NAMES) - {"upgrade", "windows-store"}\n' in text
    assert _reconcile_signing_gated_defaults(str(tmp_path)) is False


def test_unsigned_desktop_callers_tolerate_reworded_legs(tmp_path):
    """A reworded caller leg (extra lines around skip-signed) still gets declared unsigned.

    Pipeline run 48552485688 failed closed because the exact block anchor for
    the win32-arm64 leg no longer matched upstream's current workflow shape.
    """
    from hundredways.updates import _reconcile_unsigned_desktop_callers

    workflow = tmp_path / ".github" / "workflows" / "stable-release.yml"
    workflow.parent.mkdir(parents=True)
    workflow.write_text(
        "jobs:\n"
        "  candidates:\n"
        "    uses: ./.github/workflows/desktop-bundled-release.yml\n"
        "    with:\n"
        "      jobs: darwin-arm64\n"
        "      release-phase: candidate\n"
        "  candidates-win:\n"
        "    uses: ./.github/workflows/desktop-bundled-release.yml\n"
        "    with:\n"
        "      jobs: win32-arm64\n"
        "      skip-store: ${{ !fromJSON(needs.admit.outputs.lanes)['windows-store'] }}\n"
        "      skip-signed: ${{ !fromJSON(needs.admit.outputs.lanes).windows }}\n"
        "  candidates-linux:\n"
        "    uses: ./.github/workflows/desktop-bundled-release.yml\n"
        "    with:\n"
        "      jobs: linux-x64\n",
        encoding="utf-8",
    )
    assert _reconcile_unsigned_desktop_callers(str(tmp_path)) is True
    text = workflow.read_text(encoding="utf-8")
    assert "      jobs: darwin-arm64\n      skip-signed: true\n" in text
    assert ("      skip-store: ${{ !fromJSON(needs.admit.outputs.lanes)['windows-store'] }}\n"
            "      skip-signed: true\n") in text
    assert _reconcile_unsigned_desktop_callers(str(tmp_path)) is False


def test_unsigned_desktop_callers_declare_modular_win32_bundle_unsigned(tmp_path):
    """Upstream split win32-bundle into its own workflow; its caller leg declares unsigned there."""
    from hundredways.updates import _reconcile_unsigned_desktop_callers

    workflow = tmp_path / ".github" / "workflows" / "stable-release.yml"
    workflow.parent.mkdir(parents=True)
    workflow.write_text(
        "jobs:\n"
        "  candidates:\n"
        "    uses: ./.github/workflows/desktop-bundled-release.yml\n"
        "    with:\n"
        "      jobs: darwin-arm64\n"
        "  candidates-win32-bundle:\n"
        "    uses: ./.github/workflows/desktop-release-win32-bundle.yml\n"
        "    secrets: inherit\n"
        "    with:\n"
        "      release-phase: candidate\n"
        "      skip-signed: ${{ !fromJSON(needs.admit.outputs.lanes).windows }}\n"
        "  candidates-linux:\n"
        "    uses: ./.github/workflows/desktop-bundled-release.yml\n"
        "    with:\n"
        "      jobs: linux-x64\n",
        encoding="utf-8",
    )
    assert _reconcile_unsigned_desktop_callers(str(tmp_path)) is True
    text = workflow.read_text(encoding="utf-8")
    assert "      jobs: darwin-arm64\n      skip-signed: true\n" in text
    assert "      release-phase: candidate\n      skip-signed: true\n" in text
    # The declaration belongs inside with:, never stray between uses: and secrets:
    # (the real leg shape; a scan that stops at the indent-4 secrets: line
    # inserts after uses:, producing invalid YAML — PR #280 / main CI drift).
    assert "uses: ./.github/workflows/desktop-release-win32-bundle.yml\n      skip-signed: true\n" not in text
    assert _reconcile_unsigned_desktop_callers(str(tmp_path)) is False


def test_signing_gated_defaults_tolerate_reformatted_canary_anchor(tmp_path):
    """Upstream reformatting the CANARY line must not fail the sync closed.

    Run 48471547829 failed closed when neither the exact upstream line nor the
    fork line was present (reformatted anchor). The fork intent is unchanged:
    Termux stays on the canary set.
    """
    lanes = tmp_path / "scripts" / "releases" / "lanes.py"
    lanes.parent.mkdir(parents=True)
    lanes.write_text(
        _LANES_DEFAULT
        + "CANARY = frozenset(NAMES) - {'upgrade', 'termux'}\n",
        encoding="utf-8",
    )
    assert _reconcile_signing_gated_defaults(str(tmp_path)) is True
    text = lanes.read_text(encoding="utf-8")
    # Same fork canary contract as the un-reformatted anchor: Termux on,
    # upgrade and windows-store out.
    assert 'CANARY = frozenset(NAMES) - {"upgrade", "windows-store"}\n' in text
    assert _reconcile_signing_gated_defaults(str(tmp_path)) is False


def test_fork_lane_release_accepts_light_lane_upstream_anchor(tmp_path):
    """Upstream gained a light lane (-{"light"}); reconcile must accept either anchor."""
    rel = _RELEASE_LANES_TESTS
    edits = list(_RELEASE_LANES_TESTS_EDITS)
    # Replace rewrite #2's before with the current upstream form.
    edits[1] = (
        """    ({"with_": ["termux", "linux"]}, set(lane_set.NAMES) - {"light"}),

""",
        edits[1][1],
    )
    root, path = _lane_release_tree(tmp_path, rel, edits)

    assert _reconcile_fork_lane_release_surface(str(root)) == [rel]
    text = path.read_text(encoding="utf-8")
    assert '({"with_": ["windows-store", "termux"]}, set(lane_set.DEFAULT) | {"windows-store"})' in text
    assert _reconcile_fork_lane_release_surface(str(root)) == []


def test_fork_stable_release_accepts_light_lane_upstream_anchor(tmp_path):
    """Upstream's stable default-claim test gained the light lane; keep rewrite #4 matching."""
    rel = _STABLE_RELEASE_TESTS
    edits = list(_STABLE_RELEASE_TESTS_EDITS)
    # Upstream now skips candidates-light for stable claims, even asking for every lane.
    edits[3] = (
        """def test_a_default_claim_builds_no_termux_and_lanes_restore_it(
        tmp_path, r2_server, https_origin, monkeypatch):
    from scripts.releases import stable

    # A stable release never runs the canary or commit publication jobs.
    # Light has only canary feeds, so a stable claim never builds it, even asked for every lane.
    never = {"publish-canary", "publish-commit", "candidates-light"}
    off = {"candidates-termux", "termux-checks", "candidates-linux-x64", "candidates-linux-arm64", *never}
    required = ["admit", *lane_set.JOB_LANES]
    default = stable.gate_expectations(required, lane_set.DEFAULT)
    assert {name for name, result in default.items() if result == "skipped"} == off
    everything = stable.gate_expectations(required, lane_set.NAMES)
    assert {name for name, result in everything.items() if result == "skipped"} == never
    # A lane that is off removes its jobs even when its test lane is on.
    assert stable.gate_expectations(["candidates-termux", "termux-checks"],
                                    lane_set.select(without=["termux"])) == \\
        {"candidates-termux": "skipped", "termux-checks": "skipped"}

    # Only the default groups stage handoffs; the manifest is complete without
    # the Termux row.
""",
        edits[3][1],
    )
    # This file carries two entries under different markers; hold the pre-image of both.
    other_edits = next(
        entry[2] for entry in updates._FORK_LANE_RELEASE
        if entry[0] == rel and entry[2] is not _STABLE_RELEASE_TESTS_EDITS
    )
    root = tmp_path / "candidate"
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        "".join(_anchor(before) for before, _ in edits)
        + "".join(_anchor(before) for before, _ in other_edits),
        encoding="utf-8",
    )

    assert rel in _reconcile_fork_lane_release_surface(str(root))
    text = path.read_text(encoding="utf-8")
    assert "def test_a_default_claim_ships_unsigned_desktops_and_lanes_restore_them(" in text
    assert _reconcile_fork_lane_release_surface(str(root)) == []


@pytest.mark.parametrize("branded", [False, True], ids=["raw", "branded"])
def test_fork_stable_release_graph_accepts_light_lane_upstream_anchor(tmp_path, branded):
    """Upstream gained the light lane in the canary-diff test; reconcile rewrite #2 must accept it.

    ``brand_tree`` rewrites the ``Hermes Light`` comment before reconcile runs, so
    the candidate anchors must cover both the raw upstream and branded forms.
    """
    rel = _STABLE_RELEASE_GRAPH_TESTS
    edits = list(_STABLE_RELEASE_GRAPH_TESTS_EDITS)
    current = r'''    termux_jobs = {"candidates-termux", "termux-checks"}
    stable_all = lane_set.jobs_to_run(lane_set.NAMES, "stable")
    policy_diff = {job for job, policies in lane_set.POLICY_JOBS.items()
                   if ("canary" in policies) != ("stable" in policies)}
    # Hermes Light has only canary feeds, so stable refuses its lane.
    assert {job for job in canary if canary[job] != stable_all[job]} == (
        policy_diff | upgrade | termux_jobs | {"candidates-light"})
    assert canary["candidates-light"]
    # Diagnostic Linux runs on canaries even though a default stable claim leaves it out, while
    # Termux remains opt-in via --with termux.
    assert {job for job, runs in canary.items() if not runs} == (
        {"publish-bundles", "publishable", "publish-commit"} | upgrade | termux_jobs
    )
    for linux_job in ("candidates-linux-x64", "candidates-linux-arm64"):
        assert canary[linux_job] and not lane_set.jobs_to_run(lane_set.DEFAULT)[linux_job], linux_job
    canary_with_termux = lane_set.jobs_to_run(lane_set.select(policy="canary", with_=["termux"]), "canary")
    for termux_job in termux_jobs:
        assert not canary[termux_job] and not lane_set.jobs_to_run(lane_set.DEFAULT)[termux_job], termux_job
        assert canary_with_termux[termux_job], termux_job
'''
    if branded:
        current = current.replace("# Hermes Light has only canary feeds", "# Nastech Light has only canary feeds")
    edits[1] = (current, edits[1][1])
    root, path = _lane_release_tree(tmp_path, rel, edits)

    assert _reconcile_fork_lane_release_surface(str(root)) == [rel]
    text = path.read_text(encoding="utf-8")
    assert "assert {job for job in canary if canary[job] != stable_all[job]} == policy_diff | upgrade\n" in text
    assert "candidates-light" not in text
    assert _reconcile_fork_lane_release_surface(str(root)) == []


def test_bundle_native_accepts_signed_download_upstream_anchor(tmp_path):
    """Upstream replaced the Windows signing-pass bundle test; keep rewrite #1 matching either form."""
    rel = _BUNDLE_NATIVE_TESTS
    edits = list(_BUNDLE_NATIVE_TESTS_EDITS)
    edits[0] = (
        r'''@pytest.mark.parametrize("target", ["darwin-arm64", "darwin-x64", "linux-x64", "linux-arm64"])
def test_macos_and_linux_bundles_leave_chromium_to_the_first_use_install(target):
    """macOS and Linux bundles leave Chromium to browser.launcher's first-use install into the writable store."""
    bundled = native._bundle_package_names(target)
    assert "chromium" not in bundled
    assert {"python", "uv"} <= set(bundled)


@pytest.mark.parametrize("target", ["win32-x64", "win32-arm64"])
def test_windows_bundles_leave_chromium_out_only_when_its_signed_download_exists(target, tmp_path, monkeypatch):
    """Smart App Control blocks PM's unsigned Chrome for Testing download, so a Windows bundle drops Chromium
    only while PM would fetch the signed copy; otherwise the bundle's signing pass signs a bundled one."""
    from pm import artifact_mirror
    from pm.lock import Lockfile
    from scripts.ci.sign_pm_inputs import signable_windows_pins

    root = Path(__file__).resolve().parents[2]
    [pin] = Lockfile(root / "pm/lock.json").artifacts("chromium", target)
    manifest = tmp_path / "signed-artifacts.json"
    monkeypatch.setattr(artifact_mirror, "SIGNED_ARTIFACTS_PATH", manifest)

    manifest.write_text(json.dumps({"schema": 1, "win32": {"a" * 64: "b" * 64}}), encoding="utf-8")
    bundled = native._bundle_package_names(target)
    assert "chromium" in bundled
    assert {"python", "uv"} <= set(bundled)

    manifest.write_text(json.dumps({"schema": 1, "win32": {pin["sha256"]: "b" * 64}}), encoding="utf-8")
    bundled = native._bundle_package_names(target)
    assert "chromium" not in bundled
    assert {"python", "uv"} <= set(bundled)
    assert pin["sha256"] in {signed.sha256 for signed in signable_windows_pins(root)}


''',
        edits[0][1],
    )
    root, path = _lane_release_tree(tmp_path, rel, edits)

    assert _reconcile_fork_lane_release_surface(str(root)) == [rel]
    text = path.read_text(encoding="utf-8")
    assert "def test_desktop_bundles_leave_chromium_to_the_first_use_install(target):" in text
    assert "test_windows_bundles_leave_chromium_out_only_when_its_signed_download_exists" not in text
    assert _reconcile_fork_lane_release_surface(str(root)) == []


@pytest.mark.parametrize("drop", [1, 4])
def test_fork_lane_release_fails_loudly_when_upstream_moved(tmp_path, drop):
    """A rewrite that stopped matching raises; it never no-ops into a silent red lane."""
    pairs = list(_RELEASE_LANES_TESTS_EDITS)
    pairs.pop(drop)
    root, _ = _lane_release_tree(tmp_path, _RELEASE_LANES_TESTS, pairs)

    with pytest.raises(ForkLaneReleaseEditError) as excinfo:
        _reconcile_fork_lane_release_surface(str(root))
    message = str(excinfo.value)
    assert f"rewrite #{drop + 1}" in message
    assert _RELEASE_LANES_TESTS in message
    assert "_reconcile_fork_lane_release_surface" in message


def test_fork_lane_release_runs_from_reconcile_tree(tmp_path):
    """``reconcile_tree`` must dispatch it, or the fork receives none of the five."""
    root = tmp_path / "candidate"
    for rel, edits in _fork_lane_edits_by_rel():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("".join(_anchor(before) for before, _ in edits), encoding="utf-8")

    result = reconcile_tree(str(root))
    for rel, edits in _fork_lane_edits_by_rel():
        assert rel in result.fixed
        assert (root / rel).read_text(encoding="utf-8") == "".join(
            after for _, after in edits)


def test_reconcile_security_contact_removes_undeliverable_mailbox(tmp_path):
    """github.io accepts no mail, so the security address must not survive.

    Verified: github.io has no MX record, so
    security@nastechresearch.github.io silently loses every report.  The
    live GitHub Security Advisory channel (302 to sign-in on the fork's
    advisory page) is kept.
    """
    (tmp_path / "SECURITY.md").write_text(
        "## 1. Reporting a Vulnerability\n"
        "\n"
        "Report privately via [GitHub Security Advisories](https://github.com/NastechResearch/nastech-agent/security/advisories/new)\n"
        "or **security@nastechresearch.github.io**. Do not open public issues for\n"
        "security vulnerabilities.\n"
        "\n"
        "## 5. Disclosure\n"
        "\n"
        "- **Channel:** the GHSA thread or email correspondence with\n"
        "  security@nastechresearch.github.io.\n"
    )
    fixed = _reconcile_security_contact(str(tmp_path))
    assert fixed == ["SECURITY.md"]

    text = (tmp_path / "SECURITY.md").read_text()
    assert "security@" not in text
    assert "github.io" in text  # the reason is stated, not the address
    assert "has no MX record" in text
    # the deliverable channel is still advertised, once and untouched
    assert text.count(
        "https://github.com/NastechResearch/nastech-agent/security/advisories/new"
    ) == 1
    # grammatical in both spots
    assert "only; this fork publishes no mailbox" in text
    assert "no MX record. Do not open public issues" in text
    assert "the GHSA thread (this fork publishes no mailbox" in text

    # idempotent
    assert _reconcile_security_contact(str(tmp_path)) == []
    assert (tmp_path / "SECURITY.md").read_text() == text


def test_reconcile_ui_scope_pins_rejects_range_and_unknown_version(tmp_path, monkeypatch):
    """A range silently installs a different package: fail closed instead.

    Verified against registry.npmjs.org: @nous-research/ui latest is 1.5.2,
    @nastech-research/ui latest is 0.18.4 -- so "^1.5.2" or "latest" cannot
    mean the same thing after branding.
    """
    registry = _table_answer(monkeypatch)
    app = tmp_path / "apps" / "desktop"
    app.mkdir(parents=True)
    manifest = app / "package.json"

    manifest.write_text(json.dumps(
        {"name": "desktop", "dependencies": {"@nastech-research/ui": "^1.5.2"}}))
    with pytest.raises(ValueError) as excinfo:
        _reconcile_ui_scope_pins(str(tmp_path))
    # conformance catches ValueError; keep that contract explicit
    assert issubclass(UiScopePinError, ValueError)
    assert isinstance(excinfo.value, UiScopePinError)
    assert "must be pinned to an exact version" in str(excinfo.value)
    assert "@nastech-research/ui" in str(excinfo.value)
    # a range never needs the registry: it is refused on shape alone
    assert registry.urls == []

    manifest.write_text(json.dumps(
        {"name": "desktop", "dependencies": {"@nastech-research/ui": "latest"}}))
    with pytest.raises(ValueError):
        _reconcile_ui_scope_pins(str(tmp_path))

    manifest.write_text(json.dumps(
        {"name": "desktop", "dependencies": {"@nastech-research/ui": "9.9.9"}}))
    with pytest.raises(ValueError) as excinfo:
        _reconcile_ui_scope_pins(str(tmp_path))
    assert "not a version the fork has published" in str(excinfo.value)
    assert "the registry lists" in str(excinfo.value)
    assert registry.urls == [updates._NASTECH_UI_REGISTRY_URL]

    # the upstream scope must never survive branding
    manifest.write_text(json.dumps(
        {"name": "desktop", "dependencies": {"@nous-research/ui": "0.18.2"}}))
    with pytest.raises(ValueError) as excinfo:
        _reconcile_ui_scope_pins(str(tmp_path))
    assert "survived branding" in str(excinfo.value)


def test_reconcile_ui_scope_pins_allows_the_upstream_pinned_version(tmp_path):
    """Upstream pins 0.18.2 (verified in its package.json/package-lock.json)."""
    app = tmp_path / "apps" / "desktop"
    app.mkdir(parents=True)
    version = sorted(_NASTECH_UI_INTEGRITY)[-1]
    (app / "package.json").write_text(json.dumps(
        {"name": "desktop", "dependencies": {"@nastech-research/ui": version}}))
    assert _reconcile_ui_scope_pins(str(tmp_path)) == []
    assert "0.18.2" in _NASTECH_UI_INTEGRITY


def test_lock_record_names_the_published_set_for_an_unpublished_ui_version(monkeypatch):
    """Say what the gate is waiting on, and do not imply the value can be typed in.

    Upstream moved ``@nous-research/ui`` to 0.19.1 and every sync since has stopped with
    ``no fork-published integrity for @nastech-research/ui@0.19.1; add it to
    _NASTECH_UI_INTEGRITY in updates.py``.  That reads like a row to fill in, while the
    actual prerequisite is a fork ``npm publish``: ``@nastech-research/ui`` stops at 0.18.4,
    so there is no ``dist.integrity`` to copy, and a hand-written sha512 would pass this
    gate and then fail ``npm ci`` for every user who installs the fork.
    """
    registry = _table_answer(monkeypatch)
    version = "9.9.9"
    assert version not in _NASTECH_UI_INTEGRITY
    rec = {
        "name": "@nous-research/ui",
        "version": version,
        "resolved": f"https://registry.npmjs.org/@nous-research/ui/-/ui-{version}.tgz",
        "integrity": "sha512-upstream-bytes-are-not-the-forks",
    }

    with pytest.raises(UiScopePinError) as excinfo:
        _reconcile_lock_record(rec)

    message = str(excinfo.value)
    assert f"@nastech-research/ui@{version}" in message
    assert "has not published" in message
    for published in sorted(_NASTECH_UI_INTEGRITY):
        assert published in message
    assert "dist.integrity" in message
    # The remedy is the publish, not an engine edit: once npm serves the version
    # the digest comes from there, so the sync needs nothing from 100Ways.
    assert "Publish that version" in message
    assert "no engine change is needed" in message
    assert registry.urls == [updates._NASTECH_UI_REGISTRY_URL]
    # Fail closed: nothing is rewritten, so no half-branded record can reach the tree.
    assert rec["integrity"] == "sha512-upstream-bytes-are-not-the-forks"
    assert "nous-research" in rec["resolved"]


def test_lock_record_still_rewrites_a_fork_published_ui_version():
    """The clearer failure must not cost the happy path its rewrite."""
    version = sorted(_NASTECH_UI_INTEGRITY)[0]
    rec = {
        "name": "@nous-research/ui",
        "version": version,
        "resolved": f"https://registry.npmjs.org/@nous-research/ui/-/ui-{version}.tgz",
        "integrity": "sha512-upstream",
    }

    assert _reconcile_lock_record(rec) is True
    assert rec["resolved"] == (
        f"https://registry.npmjs.org/@nastech-research/ui/-/ui-{version}.tgz"
    )
    assert rec["integrity"] == _NASTECH_UI_INTEGRITY[version]


# ---------------------------------------------------------------------------
# The registry fallback: a version the fork publishes after the table is cut
# ---------------------------------------------------------------------------


class _RegistryResponse:
    """The two methods ``urlopen``'s return value is used for here."""

    def __init__(self, body: bytes):
        self._body = body

    def read(self) -> bytes:
        return self._body

    def __enter__(self):
        return self

    def __exit__(self, *exc_info):
        return False


class _UiRegistry:
    """A canned npm answer for the fork's ``@nastech-research/ui`` scope.

    Every request is recorded, because the two properties that make the
    fallback safe are about requests: the reviewed table must answer without
    one, and only the fork's own package may ever be asked -- upstream holds
    different bytes under the same version numbers, so its digest in a lock is
    the exact failure this gate exists to prevent.
    """

    def __init__(self, document=None, *, raw: str | None = None, error: Exception | None = None):
        self.document = document
        self.raw = raw
        self.error = error
        self.urls: list[str] = []

    def install(self, monkeypatch) -> "_UiRegistry":
        monkeypatch.setattr(updates.urllib.request, "urlopen", self._urlopen)
        monkeypatch.setattr(updates, "_ui_registry_document", None)
        return self

    def _urlopen(self, request, timeout=None):
        self.urls.append(request.full_url)
        if self.error is not None:
            raise self.error
        body = self.raw if self.raw is not None else json.dumps(self.document)
        return _RegistryResponse(body.encode())


def _fork_published(integrity_by_version: dict) -> dict:
    """A package document shaped like npm's answer for ``@nastech-research/ui``.

    A ``None`` digest publishes the version with no ``dist.integrity`` at all,
    which is the registry's way of answering nothing useful.  The tarball host
    is a ``.invalid`` domain: nothing here can be fetched, only read.
    """
    return {
        "name": "@nastech-research/ui",
        "dist-tags": {"latest": sorted(integrity_by_version)[-1]},
        "versions": {
            version: {
                "name": "@nastech-research/ui",
                "version": version,
                "dist": {
                    "tarball": f"https://registry.nastech-research.invalid/ui-{version}.tgz",
                    **({"integrity": integrity} if integrity is not None else {}),
                },
            }
            for version, integrity in integrity_by_version.items()
        },
    }


# 0.19.1 is the version upstream moved to that no sync could brand: the fork
# has to publish it, and this is the digest npm would then serve for it.
_FORK_NEW_DIGEST = "sha512-FORKREPUBLISHED0191BYTES=="


def _table_answer(monkeypatch) -> _UiRegistry:
    """The registry says exactly what the reviewed table says: today's truth."""
    return _UiRegistry(_fork_published(dict(_NASTECH_UI_INTEGRITY))).install(monkeypatch)


def _registry_publishes_the_new_version(monkeypatch) -> _UiRegistry:
    """The table's versions plus a fork-published 0.19.1."""
    document = _fork_published({**_NASTECH_UI_INTEGRITY, "0.19.1": _FORK_NEW_DIGEST})
    return _UiRegistry(document).install(monkeypatch)


@pytest.fixture(autouse=True)
def _no_live_registry(monkeypatch):
    """No test in this module may reach npm: the transport blocks instead.

    The fallback is lazy and memoised, so a test that asks for an unreviewed
    ui version without stubbing the registry gets a loud error rather than a
    request whose answer depends on what the fork published this week.  The
    memo is reset for every test too, so one test's cached document cannot
    answer another's question.
    """

    def _blocked(request, timeout=None):
        raise AssertionError(f"test reached the npm registry for {request.full_url}")

    monkeypatch.setattr(updates.urllib.request, "urlopen", _blocked)
    monkeypatch.setattr(updates, "_ui_registry_document", None)


def _ui_lock_record(version: str) -> dict:
    """The upstream lock record branding copies in for a ``@nous-research/ui`` pin."""
    return {
        "name": "@nous-research/ui",
        "version": version,
        "resolved": f"https://registry.npmjs.org/@nous-research/ui/-/ui-{version}.tgz",
        "integrity": "sha512-UPSTREAM-TARBALL-BYTES",
    }


def test_lock_record_takes_the_digest_the_registry_publishes(monkeypatch):
    """A version published after the table was cut needs no engine edit.

    This is the whole point of the fallback: ``@nastech-research/ui@0.19.1``
    blocked every sync until someone publishes it AND ships a 100Ways PR with
    the new digest.  The publish is the fork's job; the digest is on npm the
    moment it happens, and reading it there is safer than typing it here --
    a hand-copied upstream digest would pass the gate and then fail ``npm ci``.
    """
    registry = _registry_publishes_the_new_version(monkeypatch)
    rec = _ui_lock_record("0.19.1")

    assert _reconcile_lock_record(rec) is True
    assert rec["integrity"] == _FORK_NEW_DIGEST
    assert rec["resolved"] == ("https://registry.npmjs.org/@nastech-research/ui/-/ui-0.19.1.tgz")
    assert "UPSTREAM" not in rec["integrity"]
    assert registry.urls == ["https://registry.npmjs.org/@nastech-research%2Fui"]


def test_table_versions_never_cost_a_request(monkeypatch):
    """The offline table stays the answer for what it reviews: no network, no flake."""
    registry = _table_answer(monkeypatch)
    for version in sorted(_NASTECH_UI_INTEGRITY):
        rec = _ui_lock_record(version)
        assert _reconcile_lock_record(rec) is True
        assert rec["integrity"] == _NASTECH_UI_INTEGRITY[version]
    assert registry.urls == []


def test_the_fork_is_the_only_package_ever_asked(monkeypatch):
    """Upstream's digest for the same version number must never be fetched."""
    registry = _table_answer(monkeypatch)
    with pytest.raises(UiScopePinError):
        _reconcile_lock_record(_ui_lock_record("9.9.9"))
    assert registry.urls == [updates._NASTECH_UI_REGISTRY_URL]
    for url in registry.urls:
        assert "nastech-research" in url
        assert "nous-research" not in url


def test_two_unknown_versions_cost_one_request(monkeypatch):
    """One document answers every question the run asks."""
    registry = _registry_publishes_the_new_version(monkeypatch)
    assert _reconcile_lock_record(_ui_lock_record("0.19.1")) is True
    with pytest.raises(UiScopePinError):
        _reconcile_lock_record(_ui_lock_record("9.9.9"))
    assert registry.urls == [updates._NASTECH_UI_REGISTRY_URL]


def test_transport_failure_stops_the_sync_without_writing_the_lock(monkeypatch):
    """An answer that could not be read is not a verdict that no release exists.

    The distinction is what keeps a network blip from becoming a wrong lock:
    an unverified ``dist.integrity`` installs fine until ``npm ci`` compares
    the tarball, which fails for every user of the fork at once.
    """
    registry = _UiRegistry(error=OSError("no route to registry.npmjs.org")).install(monkeypatch)
    rec = _ui_lock_record("0.19.1")

    with pytest.raises(UiRegistryLookupError) as excinfo:
        _reconcile_lock_record(rec)

    assert isinstance(excinfo.value, ValueError)  # conformance reports it as an issue
    assert not isinstance(excinfo.value, UiScopePinError)  # the fork has nothing to publish
    assert "Nothing was written to the lock" in str(excinfo.value)
    assert "_NASTECH_UI_INTEGRITY" in str(excinfo.value)  # the offline remedy
    assert registry.urls == [updates._NASTECH_UI_REGISTRY_URL]
    # fail closed: the record is byte-for-byte what upstream shipped
    assert rec["integrity"] == "sha512-UPSTREAM-TARBALL-BYTES"
    assert "nous-research" in rec["resolved"]


def test_http_error_is_not_read_as_an_unpublished_version(monkeypatch):
    """A 4xx/5xx answer does not establish that no such release exists."""
    error = updates.urllib.error.HTTPError(
        updates._NASTECH_UI_REGISTRY_URL, 500, "server error", None, None
    )
    _UiRegistry(error=error).install(monkeypatch)

    with pytest.raises(UiRegistryLookupError) as excinfo:
        _reconcile_lock_record(_ui_lock_record("0.19.1"))
    assert "HTTP 500" in str(excinfo.value)
    assert not isinstance(excinfo.value, UiScopePinError)


def test_a_body_that_is_not_json_is_not_an_answer(monkeypatch):
    """The npm error page is HTML; parsing it must not look like a verdict."""
    _UiRegistry(raw="<html><body>Bad Gateway</body></html>").install(monkeypatch)
    with pytest.raises(UiRegistryLookupError) as excinfo:
        _reconcile_lock_record(_ui_lock_record("0.19.1"))
    assert "registry lookup" in str(excinfo.value)


def test_a_document_without_a_versions_map_is_not_an_answer(monkeypatch):
    """A renamed or unpublished scope answers with a body that has no versions."""
    _UiRegistry(raw="{}").install(monkeypatch)
    with pytest.raises(UiRegistryLookupError) as excinfo:
        _reconcile_lock_record(_ui_lock_record("0.19.1"))
    assert "no versions map" in str(excinfo.value)


@pytest.mark.parametrize("integrity", [None, "sha1-not-a-npm-digest", 512])
def test_a_published_entry_with_an_unusable_digest_is_not_an_answer(monkeypatch, integrity):
    """npm ci verifies a sha512 or not at all, so anything else halts the stage."""
    # ``None`` is the digest-less case: _fork_published omits dist.integrity.
    doc = _fork_published({**_NASTECH_UI_INTEGRITY, "0.19.1": integrity})
    _UiRegistry(doc).install(monkeypatch)

    with pytest.raises(UiRegistryLookupError) as excinfo:
        _reconcile_lock_record(_ui_lock_record("0.19.1"))
    assert "ui@0.19.1" in str(excinfo.value)


def test_manifest_pin_the_registry_publishes_needs_no_engine_edit(tmp_path, monkeypatch):
    """The package.json gate reads the same answer as the lock gate."""
    _registry_publishes_the_new_version(monkeypatch)
    app = tmp_path / "apps" / "desktop"
    app.mkdir(parents=True)
    (app / "package.json").write_text(
        json.dumps({"name": "desktop", "dependencies": {"@nastech-research/ui": "0.19.1"}})
    )

    assert _reconcile_ui_scope_pins(str(tmp_path)) == []


def test_manifest_pin_the_registry_lacks_names_the_publish(tmp_path, monkeypatch):
    """The failure tells the fork what to publish, not what to type into the engine."""
    registry = _table_answer(monkeypatch)
    app = tmp_path / "apps" / "desktop"
    app.mkdir(parents=True)
    (app / "package.json").write_text(
        json.dumps({"name": "desktop", "dependencies": {"@nastech-research/ui": "9.9.9"}})
    )

    with pytest.raises(UiScopePinError) as excinfo:
        _reconcile_ui_scope_pins(str(tmp_path))
    assert "not a version the fork has published" in str(excinfo.value)
    assert "the registry lists" in str(excinfo.value)
    for version in sorted(_NASTECH_UI_INTEGRITY):
        assert version in str(excinfo.value)
    assert registry.urls == [updates._NASTECH_UI_REGISTRY_URL]


def test_live_cdn_reference_the_registry_publishes_is_left_alone(tmp_path, monkeypatch):
    """The registry answers "is this live?"; the reviewed evidence says what to change to.

    An esm.sh font URL at a version the fork publishes resolves to real bytes,
    so rewriting it would be a blind edit of a working reference.  Repinning
    still only ever lands on a version whose font bytes were hashed and
    compared (``_UI_SCOPE_ASSET_EVIDENCE``), never on the newest thing npm
    happens to serve.
    """
    registry = _registry_publishes_the_new_version(monkeypatch)
    tpl = tmp_path / "optional-skills" / "creative" / "pretext" / "templates"
    tpl.mkdir(parents=True)
    template = tpl / "donut-orbit.html"
    live = (
        '  src: url("https://esm.sh/@nastech-research/ui@0.19.1/dist/fonts/'
        'Mondwest-Regular.woff2") format("woff2");\n'
    )
    template.write_text(live)

    assert _reconcile_ui_scope_pins(str(tmp_path)) == []
    assert template.read_text() == live

    # and a dead version is repinned inside the reviewed set only, even though
    # the registry offers a newer one
    template.write_text(_REAL_DONUT_FONT_REFS)
    assert _reconcile_ui_scope_pins(str(tmp_path)) == [
        "optional-skills/creative/pretext/templates/donut-orbit.html"
    ]
    assert template.read_text().count("@nastech-research/ui@0.18.4") == 2
    assert "ui@0.19.1" not in template.read_text()
    assert registry.urls == [updates._NASTECH_UI_REGISTRY_URL]


def test_a_failed_lookup_is_not_cached(monkeypatch):
    """The next check asks again rather than trusting a stale failure."""
    _UiRegistry(error=OSError("no net")).install(monkeypatch)
    with pytest.raises(UiRegistryLookupError):
        _reconcile_lock_record(_ui_lock_record("0.19.1"))

    registry = _registry_publishes_the_new_version(monkeypatch)
    rec = _ui_lock_record("0.19.1")
    assert _reconcile_lock_record(rec) is True
    assert registry.urls == [updates._NASTECH_UI_REGISTRY_URL]


def test_a_404_on_the_package_is_not_read_as_an_unpublished_version(monkeypatch):
    """A scope that cannot be found is not evidence about a version of it."""
    error = updates.urllib.error.HTTPError(
        updates._NASTECH_UI_REGISTRY_URL, 404, "not found", None, None
    )
    _UiRegistry(error=error).install(monkeypatch)
    with pytest.raises(UiRegistryLookupError) as excinfo:
        _reconcile_lock_record(_ui_lock_record("0.19.1"))
    assert "HTTP 404" in str(excinfo.value)


def test_reconcile_domains_keeps_the_real_assets_worker_host(tmp_path):
    """Contrast case: the one real Nastech origin is never sent to github.io."""
    (tmp_path / "notes.md").write_text(
        "Assets: https://nastech-assets.nastechresearch.com/upstream/sha256/abc\n"
        "Legacy: https://nastech-assets.nastechresearch.github.io/releases/x\n"
        "Docs: https://nastechresearch.github.io/nastech-agent/docs\n"
    )
    assert _reconcile_domains(str(tmp_path)) == ["notes.md"]
    text = (tmp_path / "notes.md").read_text()
    assert "https://nastech-assets.nastechresearch.workers.dev/upstream/sha256/abc" in text
    assert "nastech-assets.nastechresearch.github.io" not in text
    assert "https://nastechresearch.github.io/nastech-agent/docs" in text


def test_reconcile_domains_sends_the_apex_to_the_site_not_the_404_root(tmp_path):
    """The Pages user root serves no site; only the repo path does.

    Probed 2026-10-27: ``https://nastechresearch.github.io`` answers 404 while
    ``https://nastechresearch.github.io/nastech-agent/`` answers 200.  A
    subdomain, a mailbox and a port-qualified host are different objects and
    keep their own rules.
    """
    (tmp_path / "notes.md").write_text(
        "Home: https://nastechresearch.com\n"
        "Bare: (https://nastechresearch.com)\n"
        "Portal: https://portal.nastechresearch.com/login\n"
        "Mail: security@nastechresearch.com\n"
        "Port: https://nastechresearch.com:8443/x\n"
    )

    assert _reconcile_domains(str(tmp_path)) == ["notes.md"]
    text = (tmp_path / "notes.md").read_text()
    assert "https://nastechresearch.github.io/nastech-agent\n" in text
    assert "(https://nastechresearch.github.io/nastech-agent)" in text
    assert "https://portal.nastechresearch.github.io/login" in text
    assert "security@nastechresearch.com" in text
    assert "/nastech-agent:8443" not in text


def test_pipeline_registers_the_dead_config_reconciles(tmp_path, monkeypatch):
    """reconcile_tree must actually run the three new stages on a real run."""
    _table_answer(monkeypatch)
    hermes = _hermes_repo(tmp_path)
    hermes_path = os.path.join(hermes, "hermes_cli")
    with open(os.path.join(hermes_path, "auth_constants.py"), "w", encoding="utf-8") as fh:
        fh.write(_DEAD_AUTH_CONSTANTS)
    with open(os.path.join(hermes, "SECURITY.md"), "w", encoding="utf-8") as fh:
        fh.write(
            "Report privately via [GitHub Security Advisories](https://github.com/NousResearch/hermes-agent/security/advisories/new)\n"
            "or **security@nousresearch.com**. Do not open public issues.\n"
        )
    # Upstream's own scope, at a version the fork never published: branding
    # renames the scope to one whose 0.4.0 does not exist, so the stage must
    # repin it (via verified byte-identity) instead of failing the sync.
    tpl_dir = os.path.join(
        hermes, "optional-skills", "creative", "pretext", "templates")
    os.makedirs(tpl_dir)
    with open(os.path.join(tpl_dir, "donut-orbit.html"), "w", encoding="utf-8") as fh:
        fh.write(_REAL_DONUT_FONT_REFS.replace("nastech-research", "nous-research"))
    subprocess.run(["git", "-C", hermes, "add", "-A"], check=True)
    subprocess.run(["git", "-C", hermes, "commit", "-q", "-m", "dead config"], check=True)

    res = UpdateManager(
        str(tmp_path / "Updates-Commits"), hermes_url=hermes).run()

    assert res.gate, f"gate FAILED: {[s for s in res.stages if s.status == 'fail']}"
    assert "nastech_cli/auth_constants.py" in res.reconcile.fixed
    assert "SECURITY.md" in res.reconcile.fixed

    candidate = open(
        os.path.join(res.dir, "nastech_cli", "auth_constants.py"), encoding="utf-8").read()
    assert '= "https://portal.nastechresearch.github.io"' not in candidate
    assert "DEFAULT_NASTECH_PORTAL_URL = _nastech_endpoint_default(" in candidate
    assert "_NastechUnconfiguredEndpoint" in candidate

    security = open(os.path.join(res.dir, "SECURITY.md"), encoding="utf-8").read()
    assert "security@" not in security
    assert "nousresearch" not in security

    # the dead scoped-font reference became a published, byte-identical pin,
    # and the sync still produced a candidate (the gate did not fail)
    tpl_rel = "optional-skills/creative/pretext/templates/donut-orbit.html"
    assert tpl_rel in res.reconcile.fixed
    template = open(os.path.join(res.dir, tpl_rel), encoding="utf-8").read()
    assert "ui@0.4.0" not in template
    assert template.count("@nastech-research/ui@0.18.4") == 2
    assert "nous-research" not in template


def test_reconcile_ui_scope_pins_rejects_unpublished_cdn_version(tmp_path, monkeypatch):
    """A scoped CDN reference must not point at a version nobody published.

    Verified live: upstream's @nous-research/ui@0.4.0 exists (npm 200) but the
    branded @nastech-research/ui@0.4.0 is 404 on npm AND on esm.sh, so the
    rebrand turns this template's font URL into a dead link that resolves to
    a package the fork never shipped.
    """
    _table_answer(monkeypatch)
    tpl = tmp_path / "optional-skills" / "creative" / "pretext" / "templates"
    tpl.mkdir(parents=True)
    (tpl / "donut-orbit.html").write_text(
        '    src: url("https://esm.sh/@nastech-research/ui@0.4.0/dist/fonts/x.woff2");\n'
    )
    with pytest.raises(ValueError) as excinfo:
        _reconcile_ui_scope_pins(str(tmp_path))
    assert "@nastech-research/ui@0.4.0 is not a version the fork has published" in (
        str(excinfo.value))
    assert "never" not in str(excinfo.value)  # the message names the remedies

    # a reference at a published version is fine
    (tpl / "donut-orbit.html").write_text(
        '    src: url("https://esm.sh/@nastech-research/ui@0.18.2/dist/fonts/x.woff2");\n'
    )
    assert _reconcile_ui_scope_pins(str(tmp_path)) == []

    # a leftover upstream reference is always an error
    (tpl / "donut-orbit.html").write_text(
        '    src: url("https://esm.sh/@nous-research/ui@0.4.0/dist/fonts/x.woff2");\n'
    )
    with pytest.raises(ValueError) as excinfo:
        _reconcile_ui_scope_pins(str(tmp_path))
    assert "survived branding" in str(excinfo.value)


# The real optional-skills/creative/pretext/templates/donut-orbit.html (fork
# commit 907460ad) uses the renamed scope for FONTS only, in exactly the two
# shapes below; pretext/gsap/lil-gui keep their own upstream packages.
_REAL_DONUT_FONT_REFS = (
    "<style>\n"
    "@font-face {\n"
    '  font-family: "Mondwest";\n'
    '  src: url("https://esm.sh/@nastech-research/ui@0.4.0/dist/fonts/'
    'Mondwest-Regular.woff2") format("woff2");\n'
    '  font-weight: 400; font-style: normal; font-display: block;\n'
    "}\n"
    "</style>\n"
    "<script type=\"module\">\n"
    'import { Pretext } from "https://esm.sh/pretext@1.4.1/dist/index.js";\n'
    'import gsap from "https://esm.sh/gsap@3.12.5/dist/gsap.min.js";\n'
    'const DS_CDN = "https://esm.sh/@nastech-research/ui@0.4.0/dist/fonts";\n'
    "const FACES = [new FontFace(\"Mondwest\", `url(${DS_CDN}/"
    'Mondwest-Regular.woff2) format("woff2")`, { weight: "400", display: "block" })];\n'
    "</script>\n"
)


def test_ui_scope_asset_evidence_records_verified_byte_identity():
    """The repin is authorised by recorded evidence, not by assumption.

    sha256sum of dist/fonts/*.woff2 in the three published tarballs
    (@nous-research/ui@0.4.0, @nastech-research/ui@0.18.2 and @0.18.4) yields
    the same digest for all 14 files; these values are the recorded proof.
    """
    assert _UI_SCOPE_ASSET_EVIDENCE["dist/fonts/Mondwest-Regular.woff2"] == (
        "9cf6e6e1cba70f7e991a92ce4225785725b6cc9a48cc77cbfaabeba26c18f072",
        ("0.4.0", "0.18.2", "0.18.4"),
    )
    assert _UI_SCOPE_ASSET_EVIDENCE["dist/fonts/Collapse-Regular.woff2"] == (
        "ce8c481f56da3a46074ab696c16481bea49ea83e75e7eb7cb42fd2114593f33a",
        ("0.4.0", "0.18.2", "0.18.4"),
    )
    assert len(_UI_SCOPE_ASSET_EVIDENCE) == 14
    for asset, (digest, versions) in _UI_SCOPE_ASSET_EVIDENCE.items():
        assert asset.startswith("dist/fonts/")
        assert len(digest) == 64 and set(digest) <= set("0123456789abcdef")
        # the unpublished source and at least one published target are covered
        assert "0.4.0" in versions
        assert set(versions) & set(_NASTECH_UI_INTEGRITY)


def test_reconcile_ui_scope_repins_verified_identical_font_version(tmp_path, monkeypatch):
    """A dead version with a proven-identical published twin is repinned.

    Reproduces the real template: the direct font URL and the DS_CDN base
    both point at the unpublished 0.4.0; every asset they name is proven
    byte-identical in the published 0.18.4, so both references are repinned
    (instead of the stage failing and stopping the sync).
    """
    _table_answer(monkeypatch)
    tpl = tmp_path / "optional-skills" / "creative" / "pretext" / "templates"
    tpl.mkdir(parents=True)
    template = tpl / "donut-orbit.html"
    template.write_text(_REAL_DONUT_FONT_REFS)

    assert _reconcile_ui_scope_pins(str(tmp_path)) == [
        "optional-skills/creative/pretext/templates/donut-orbit.html"]

    text = template.read_text()
    assert "ui@0.4.0" not in text
    assert text.count("@nastech-research/ui@0.18.4") == 2
    # the repin touches only the dead scope: other CDN packages are untouched
    assert "https://esm.sh/pretext@1.4.1/dist/index.js" in text
    assert "https://esm.sh/gsap@3.12.5/dist/gsap.min.js" in text

    # idempotent: the repinned version is published, so a second pass no-ops
    assert _reconcile_ui_scope_pins(str(tmp_path)) == []
    assert template.read_text() == text


def test_reconcile_ui_scope_pins_still_fails_closed_without_verified_target(tmp_path, monkeypatch):
    """No evidence for the asset means no repin: raise, do not guess.

    A version the fork never published whose asset has no recorded
    byte-identical twin cannot be repaired safely, so the reference must stay
    loud -- this is the guarantee that keeps the repin from being blind.
    """
    _table_answer(monkeypatch)
    tpl = tmp_path / "optional-skills" / "creative" / "pretext" / "templates"
    tpl.mkdir(parents=True)
    template = tpl / "donut-orbit.html"
    template.write_text(
        '    src: url("https://esm.sh/@nastech-research/ui@0.9.9/dist/fonts/'
        'Mondwest-Regular.woff2");\n'
    )
    with pytest.raises(UiScopePinError) as excinfo:
        _reconcile_ui_scope_pins(str(tmp_path))
    assert "no byte-identical copy in a published version" in str(excinfo.value)
    # unverified source version: even an evidenced asset must not be repinned
    assert template.read_text().count("ui@0.9.9") == 1

    # a directory base that resolves to an asset nothing verified is refused
    template.write_text(
        'const CDN = "https://esm.sh/@nastech-research/ui@0.4.0/dist/fonts";\n'
        'const F = [`url(${CDN}/Mystery-Regular.woff2)`];\n'
    )
    with pytest.raises(UiScopePinError):
        _reconcile_ui_scope_pins(str(tmp_path))

    # a bare directory base with no interpolation cannot be resolved: refuse
    template.write_text(
        'const CDN = "https://esm.sh/@nastech-research/ui@0.4.0/dist/fonts";\n'
    )
    with pytest.raises(UiScopePinError):
        _reconcile_ui_scope_pins(str(tmp_path))


def test_a_pnpm_peer_suffix_is_not_part_of_the_version_it_names(tmp_path, monkeypatch):
    """A lock key spells its peers beside its version; the version stops there.

    Upstream's tip key is ``'@nastech-research/ui@0.19.1(@observablehq/plot@0.6.17)
    (react@19.3.0)'``.  Reading the version past the first ``(`` asks npm for a
    version that cannot exist -- ``0.19.1(@observablehq`` -- and then reports a
    pin the fork does publish as unpublished, which is the answer that stopped
    the pipeline lane.
    """
    registry = _registry_publishes_the_new_version(monkeypatch)
    lock = tmp_path / "pnpm-lock.yaml"
    text = (
        "  '@nastech-research/ui@0.19.1(@observablehq/plot@0.6.17)(react@19.3.0)':\n"
        "    dependencies:\n"
        "      react: 19.3.0\n"
    )
    lock.write_text(text)

    assert _reconcile_ui_scope_pins(str(tmp_path)) == []
    assert lock.read_text() == text
    # the version asked of the registry is the one the key declares
    assert registry.urls == [updates._NASTECH_UI_REGISTRY_URL]



# ---------------------------------------------------------------------------
# The fork's release-plane edits replayed as a merge, not quoted as a span
# ---------------------------------------------------------------------------

_MERGE_UPSTREAM_BASE = '''"""Publish one release."""

FEED = "https://cdn.example.test/feed"


def publish(tag: str) -> str:
    url = f"{FEED}/{tag}/nastech-agent.deb"
    return url


def promote(channel: str) -> None:
    print("promoting", channel)
    _touch(channel)


def _touch(channel: str) -> None:
    return None
'''

# Upstream rewrites the tail of the file; the fork's fix is in its head.  Two
# regions, so the merge has an honest answer for both.
_MERGE_UPSTREAM_TIP = _MERGE_UPSTREAM_BASE.replace(
    'def promote(channel: str) -> None:\n    print("promoting", channel)\n    _touch(channel)\n',
    'def promote(channel: str, dry_run: bool = False) -> None:\n'
    '    if dry_run:\n        print("would promote", channel)\n        return\n'
    '    print("promoting", channel)\n    _touch(channel)\n',
)

# The fork moved the feed onto GitHub releases -- the fix PR #211 landed.
_MERGE_FORK = _MERGE_UPSTREAM_BASE.replace(
    'FEED = "https://cdn.example.test/feed"',
    '# The bucket is retired: every asset is read back from the release it was\n'
    '# staged on, so the origin is GitHub and the store the run pins decides.\n'
    'FEED = "https://github.com/nastechresearch/nastech-agent/releases/download"',
)


def _merge_tree(tmp_path, upstream_text, fork_text,
                rel="scripts/releases/stable.py", base_text=None):
    """The three trees the merge reads: upstream with history, the candidate, the fork."""
    base_text = _MERGE_UPSTREAM_BASE if base_text is None else base_text
    hermes = tmp_path / "hermes-agent"
    hermes.mkdir()
    subprocess.run(["git", "init", "-q", str(hermes)], check=True)
    subprocess.run(["git", "-C", str(hermes), "config", "user.email", "t@t"], check=True)
    subprocess.run(["git", "-C", str(hermes), "config", "user.name", "t"], check=True)
    hermes = str(hermes)
    baseline = commit(hermes, {rel: base_text},
                      "upstream writes the bucket feed")
    tip = commit(hermes, {rel: upstream_text},
                 "upstream adds a dry-run to promote()")
    assert tip != baseline

    parts = Path(rel).parts
    dst = tmp_path / "branded"
    (dst.joinpath(*parts[:-1])).mkdir(parents=True)
    (dst.joinpath(*parts)).write_text(upstream_text)

    fork = tmp_path / "nastech-agent"
    (fork.joinpath(*parts[:-1])).mkdir(parents=True)
    (fork.joinpath(*parts)).write_text(fork_text)
    (fork / "manifest.json").write_text(json.dumps({"upstream_sha": baseline}))
    return str(dst), str(fork), hermes


def test_the_forks_release_fix_survives_upstreams_rewrite_of_the_same_file(tmp_path):
    """A quoted span dies when upstream edits around it; a merge does not."""
    dst, fork, hermes = _merge_tree(tmp_path, _MERGE_UPSTREAM_TIP, _MERGE_FORK)

    fixed, unresolved = _reconcile_fork_release_divergence(
        dst, fork_root=fork, upstream_src=hermes)

    text = (Path(dst) / "scripts" / "releases" / "stable.py").read_text()
    assert fixed == ["scripts/releases/stable.py"]
    assert unresolved == []
    # the fork's fix ...
    assert "github.com/nastechresearch/nastech-agent/releases/download" in text
    # ... and everything upstream added since the sync the fork is on.
    assert "dry_run: bool = False" in text
    assert 'print("would promote", channel)' in text


def test_owned_release_plane_takes_upstream_when_the_fork_dropped_its_symbols(tmp_path):
    """The candidate may not keep a gated-jobs test whose symbols the fork removed."""
    rules = BrandingRules()
    upstream = (
        "JOB_GROUPS = {}\n"
        "GROUP_JOBS = {}\n"
        "DIAGNOSTIC_JOBS = ()\n\n"
        "def gating_jobs():\n    return ()\n\n"
        "def phase_jobs():\n    return ()\n"
    )
    fork = "JOB_GROUPS = {}\nGROUP_JOBS = {}\n"
    for text in (upstream, fork):
        assert rules.transform_text(text) == text

    assert _resolve_owned_plane_whole_file(
        upstream, fork, "scripts/releases/job_groups.py", str(tmp_path), rules
    ) == upstream


def test_owned_release_plane_takes_fork_when_upstream_still_ships_retired_symbols(tmp_path):
    """The fork's owned discovery helpers win over upstream's older AST copy.

    ``scripts/releases/sequencer.py`` used to exercise this guard; upstream
    adopted the fork's changes there, so the still-fork-owned discovery file
    carries the same contract without pinning a retired whole-file take.
    """
    rules = BrandingRules()
    rel = "scripts/check_tool_discovery.py"
    upstream = (
        "def main():\n    return None\n\n"
        "def module_registers_tools():\n    return None\n"
    )
    fork = (
        "def main():\n    return None\n\n"
        "def module_registers_tools():\n    return None\n\n"
        "def unreached_registrations():\n    return None\n"
    )
    for text in (upstream, fork):
        assert rules.transform_text(text) == text

    assert _resolve_owned_plane_whole_file(
        upstream, fork, rel, str(tmp_path), rules
    ) == fork


def test_owned_release_plane_stays_fail_closed_when_an_anchor_is_missing(tmp_path):
    """A moving upstream tip must not let a half-recognised file be claimed."""
    rules = BrandingRules()
    rel = "scripts/check_tool_discovery.py"
    upstream = "def main():\n    return None\n"
    fork = "def main():\n    return None\n\n" \
           "def unreached_registrations():\n    return None\n"

    assert _resolve_owned_plane_whole_file(
        upstream, fork, rel, str(tmp_path), rules
    ) is False


@pytest.mark.parametrize(
    "rel,base_text,upstream_text,fork_text,pins",
    [
        (
            "pnpm-workspace.yaml",
            "packages:\n  - apps/*\noverrides:\n  glob: 10.0.0\n  minimatch: 10.0.0\n",
            "packages:\n  - apps/*\n  - web\noverrides:\n  glob: 10.0.0\n  minimatch: 10.0.0\n",
            "packages:\n  - apps/*\noverrides:\n  glob: 14.0.3\n  minimatch: 11.0.4\n",
            ("14.0.3", "11.0.4", "  - web"),
        ),
        (
            "website/package.json",
            '{\n  "overrides": {\n    "minimatch": "10.0.0",\n    "react": "19.0.0",\n    "uuid": "14.0.1"\n  }\n}\n',
            '{\n  "overrides": {\n    "minimatch": "10.0.0",\n    "react": "19.0.0",\n    "uuid": "14.0.2"\n  }\n}\n',
            '{\n  "overrides": {\n    "minimatch": "11.0.4",\n    "react": "19.0.0",\n    "uuid": "14.0.1"\n  }\n}\n',
            ('"minimatch": "11.0.4"', '"uuid": "14.0.2"'),
        ),
    ],
)
def test_fork_owned_dependency_pins_survive_a_branded_rebuild(
    tmp_path, rel, base_text, upstream_text, fork_text, pins
):
    """Security pins land on fork main; a sync must replay them, not rebrand away.

    glob/minimatch (and their lockfiles / Nix hash) are bumped directly on fork
    main.  They exist upstream too, so fork preservation cannot carry them as
    fork-local -- without the fork-merge replay the branded tree ships
    upstream's vulnerable pins and the next update PR silently reverts the fix.
    The merge must keep BOTH the fork's pins and whatever upstream changed since
    the sync the fork is on.
    """
    dst, fork, hermes = _merge_tree(
        tmp_path, upstream_text, fork_text, rel=rel, base_text=base_text
    )

    fixed, unresolved = _reconcile_fork_release_divergence(
        dst, fork_root=fork, upstream_src=hermes
    )

    assert fixed == [rel]
    assert unresolved == []
    text = (Path(dst) / rel).read_text()
    for pin in pins:
        assert pin in text


def test_the_replay_reads_the_factory_baseline_when_the_fork_has_no_manifest(tmp_path, monkeypatch):
    """The product tree no longer carries manifest.json, and a CI fork checkout has
    none to read -- the replay must then take the factory's recorded baseline
    instead of silently skipping every shared release-plane file.

    Red on the 2026-11-14 canary: with the baseline lookup empty, the merge stage
    never ran, and ``channel_publish.py`` shipped as a fork/upstream hybrid whose
    ``NATIVE_LEGS`` still named a build group upstream had deleted.
    """
    dst, fork, hermes = _merge_tree(tmp_path, _MERGE_UPSTREAM_TIP, _MERGE_FORK)
    os.remove(Path(fork) / "manifest.json")
    # A real fork checkout (the shape CI clones) -- a .git dir, no manifest.
    (Path(fork) / ".git").mkdir()
    # The factory records the fork's last synced upstream SHA.
    engine_root = tmp_path / "engine"
    (engine_root / "state").mkdir(parents=True)
    baseline_sha = _upstream_sha_of(hermes, "scripts/releases/stable.py")
    (engine_root / "state" / "baseline.json").write_text(
        json.dumps({"upstream_sha": baseline_sha}))
    monkeypatch.setattr(updates, "engine_repo_root", lambda: str(engine_root))

    fixed, unresolved = _reconcile_fork_release_divergence(
        dst, fork_root=fork, upstream_src=hermes)

    text = (Path(dst) / "scripts" / "releases" / "stable.py").read_text()
    assert fixed == ["scripts/releases/stable.py"]
    assert unresolved == []
    assert "github.com/nastechresearch/nastech-agent/releases/download" in text
    assert "dry_run: bool = False" in text


def _upstream_sha_of(hermes: str, rel: str) -> str:
    """The commit in the fake upstream whose tree first wrote ``rel``."""
    proc = subprocess.run(["git", "-C", hermes, "log", "--format=%H", "--diff-filter=A",
                           "-1", "--", rel], capture_output=True, text=True, check=True)
    return proc.stdout.strip()


_MERGE_WORKFLOW_BASE = """name: Canary release

on:
  push:
    branches: [main]

jobs:
  mint:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v5
      - run: bash ci/mint-canary.sh
"""

# Upstream rewrites the job around the step; the fork's divergence is the
# checkout the release scripts' history reads need -- a different statement, so
# the union merge has an honest answer for both.
_MERGE_WORKFLOW_TIP = _MERGE_WORKFLOW_BASE.replace(
    "    runs-on: ubuntu-latest\n",
    "    runs-on: ubuntu-latest\n    permissions:\n      contents: write\n",
)

_MERGE_WORKFLOW_FORK = _MERGE_WORKFLOW_BASE.replace(
    "      - uses: actions/checkout@v5\n",
    "      # A blobless checkout strands the history reads.\n"
    "      - uses: actions/checkout@v5\n        with:\n          fetch-depth: 0\n",
)


def test_a_fork_workflow_edit_survives_upstreams_rewrite_of_the_same_job(tmp_path):
    """The CI plane is replayed like the release scripts it drives."""
    dst, fork, hermes = _merge_tree(
        tmp_path, _MERGE_WORKFLOW_TIP, _MERGE_WORKFLOW_FORK,
        rel=".github/workflows/canary-release.yml", base_text=_MERGE_WORKFLOW_BASE)

    fixed, unresolved = _reconcile_fork_release_divergence(
        dst, fork_root=fork, upstream_src=hermes)

    text = (Path(dst) / ".github/workflows/canary-release.yml").read_text()
    assert fixed == [".github/workflows/canary-release.yml"]
    assert unresolved == []
    assert "fetch-depth: 0" in text
    assert "permissions:" in text
    assert "contents: write" in text


# The install-e2e workflow upstream restructured into one leg_retry step while
# the fork kept three phases plus a bootstrap_skip guard on a distinct install
# step.  The guard's producer is absent from the branded candidate's
# ``tests/install/`` scripts, so the branded upstream leg is the whole-file
# answer -- but only while both shapes are intact.
_E2E_MACOS_BASE = """name: install-e2e macos

on:
  workflow_dispatch:

jobs:
  leg:
    runs-on: macos-latest
    steps:
      - name: Stage serve repo
        run: tests/install/macos-desktop-e2e.sh --phase stage
      - name: Install
        run: tests/install/macos-desktop-e2e.sh --phase install
      - name: Update
        id: update
        run: tests/install/macos-desktop-e2e.sh --phase update
"""

_E2E_MACOS_UPSTREAM = """name: install-e2e macos

on:
  workflow_dispatch:

jobs:
  leg:
    runs-on: macos-latest
    steps:
      - name: Install via Nastech-Setup.dmg, update
        id: update
        run: |
          work="$NASTECH_E2E_WORKROOT"
          python3 tests/install/e2e-assets/leg_retry.py \
            --phase stage --phase install --phase update -- \
            tests/install/macos-desktop-e2e.sh --phase '{phase}'
        env:
          NASTECH_E2E_WORKROOT: ${{ runner.temp }}/nastech-macos-desktop-e2e
"""

_E2E_MACOS_FORK = """name: install-e2e macos

on:
  workflow_dispatch:

jobs:
  leg:
    runs-on: macos-latest
    steps:
      - name: Stage serve repo
        run: tests/install/macos-desktop-e2e.sh --phase stage
      - name: Install
        id: install
        run: tests/install/macos-desktop-e2e.sh --phase install
      - name: Update
        id: update
        if: steps.install.outputs.bootstrap_skip != 'unavailable'
        run: tests/install/macos-desktop-e2e.sh --phase update
"""


def test_install_e2e_workflow_collision_takes_the_branded_upstream_leg(tmp_path):
    """The fork's dead bootstrap_skip guard must not displace upstream's retry.

    The candidate carries upstream's ``tests/install/`` scripts, which never
    write ``bootstrap_skip``; keeping the fork's hunk would restore a guard on a
    value nothing produces and drop the leg retry that reruns a flaky pass.
    """
    rules = BrandingRules()
    for text in (_E2E_MACOS_UPSTREAM, _E2E_MACOS_FORK):
        assert rules.transform_text(text) == text

    rel = ".github/workflows/install-e2e-macos-run.yml"
    dst, fork, hermes = _merge_tree(
        tmp_path, _E2E_MACOS_UPSTREAM, _E2E_MACOS_FORK,
        rel=rel, base_text=_E2E_MACOS_BASE)

    fixed, unresolved = _reconcile_fork_release_divergence(
        dst, fork_root=fork, upstream_src=hermes)

    assert unresolved == []
    assert (Path(dst) / rel).read_text() == _E2E_MACOS_UPSTREAM


# Upstream changed the update step without adopting the leg retry: the fork's
# guard then collides with a genuinely different region and must fail closed.
_E2E_MACOS_UPSTREAM_NO_RETRY = _E2E_MACOS_BASE.replace(
    "run: tests/install/macos-desktop-e2e.sh --phase update",
    "run: tests/install/macos-desktop-e2e.sh --phase update --retries 2",
)

# The fork dropped its guard but still edits the colliding region: the anchors
# no longer describe the old separate-step design, so the resolver refuses.
_E2E_MACOS_FORK_NO_GUARD = _E2E_MACOS_BASE.replace(
    "run: tests/install/macos-desktop-e2e.sh --phase update",
    "run: tests/install/macos-desktop-e2e.sh --phase update --fork",
)


@pytest.mark.parametrize(
    "upstream_text,fork_text",
    [
        (_E2E_MACOS_UPSTREAM_NO_RETRY, _E2E_MACOS_FORK),
        (_E2E_MACOS_UPSTREAM, _E2E_MACOS_FORK_NO_GUARD),
    ],
)
def test_install_e2e_workflow_collision_stays_fail_closed_on_drift(
    tmp_path, upstream_text, fork_text
):
    """A moved upstream leg or a fork that adopted it must not be taken blindly."""
    rel = ".github/workflows/install-e2e-macos-run.yml"
    dst, fork, hermes = _merge_tree(
        tmp_path, upstream_text, fork_text, rel=rel, base_text=_E2E_MACOS_BASE)

    _fixed, unresolved = _reconcile_fork_release_divergence(
        dst, fork_root=fork, upstream_src=hermes)

    assert unresolved == [rel]


# Windows writes the leg-retry asset path with backslashes.  The resolver's
# anchor must not assume the macOS spelling, or a clean Windows collision
# would fail closed forever.
_E2E_WINDOWS_BASE = """name: install-e2e windows

on:
  workflow_dispatch:

jobs:
  leg:
    runs-on: windows-latest
    steps:
      - name: Update
        id: update
        run: tests/install/windows-e2e.ps1 --phase update
"""

_E2E_WINDOWS_UPSTREAM = """name: install-e2e windows

on:
  workflow_dispatch:

jobs:
  leg:
    runs-on: windows-latest
    steps:
      - name: Update
        id: update
        run: |
          python tests\\install\\e2e-assets\\leg_retry.py `
            --phase stage --phase install --phase update --phase verify-stamp -- `
            tests/install/windows-e2e.ps1 --phase '{phase}'
        env:
          NASTECH_E2E_WORKROOT: ${{ runner.temp }}\\nastech-e2e
"""

_E2E_WINDOWS_FORK = _E2E_WINDOWS_BASE.replace(
    "      - name: Update\n",
    "      - name: Install\n"
    "        id: install\n"
    "        run: tests/install/windows-e2e.ps1 --phase install\n"
    "      - name: Update\n",
).replace(
    "      - name: Update\n        id: update\n",
    "      - name: Update\n        id: update\n"
    "        if: steps.install.outputs.bootstrap_skip != 'unavailable'\n",
)


def test_install_e2e_windows_collision_takes_the_backslash_leg_retry(tmp_path):
    """The Windows resolver anchor survives the path separator difference."""
    rules = BrandingRules()
    for text in (_E2E_WINDOWS_UPSTREAM, _E2E_WINDOWS_FORK):
        assert rules.transform_text(text) == text
    rel = ".github/workflows/install-e2e-windows-run.yml"
    dst, fork, hermes = _merge_tree(
        tmp_path, _E2E_WINDOWS_UPSTREAM, _E2E_WINDOWS_FORK,
        rel=rel, base_text=_E2E_WINDOWS_BASE)

    fixed, unresolved = _reconcile_fork_release_divergence(
        dst, fork_root=fork, upstream_src=hermes)

    assert unresolved == []
    assert (Path(dst) / rel).read_text() == _E2E_WINDOWS_UPSTREAM


def test_pnpm_deps_hash_divergence_is_not_a_merge_collision(tmp_path):
    """The derived digest is owned by the nix step, not a fail-closed replay.

    Both sides re-derive it independently, so a three-way merge always collides
    while neither value describes the branded lock.  The replay must leave the
    candidate's value for ``_reconcile_pnpm_deps_hash`` / the stage-pipeline's
    nix step to settle, never fail the candidate over it.
    """
    rel = "nix/pnpm-deps-hash"
    upstream = "sha256-1I16efZVEdmBemXezy+0unvA8QHmzt/SYBH1ncos33A=\n"
    fork = "sha256-HKKXyQ28M4Tdwn+B+il6l4FP4j/VhzG0anhPq9mDffY=\n"
    dst, fork_root, hermes = _merge_tree(
        tmp_path, upstream, fork, rel=rel,
        base_text="sha256-Y3jmi5nLLgGOGqcm9rgvyGbmcFJQk1Ro3+IsymICoiQ=\n")

    fixed, unresolved = _reconcile_fork_release_divergence(
        dst, fork_root=fork_root, upstream_src=hermes)

    assert unresolved == []
    assert fixed == []
    assert (Path(dst) / rel).read_text() == upstream


# A pnpm lock the fork and upstream both rewrote: upstream bumps Playwright,
# the fork keeps its older snapshot and adds its own direct UI dependency plus
# the glob/minimatch security pins.  The candidate's package.json files are
# upstream-derived, so the branded side of each collision is the only one that
# satisfies a frozen install; the fork's pins live outside the hunks.
_LOCK_FILLER = "".join(
    f"  filler-{index}:\n    resolution: {{integrity: sha512-fill{index}}}\n\n"
    for index in range(12)
)
_LOCK_BASE = """lockfileVersion: '9.0'

overrides:
  lodash: 4.17.21

importers:
  apps/desktop:
    dependencies:
      '@playwright/test':
        specifier: 1.64.0
        version: 1.64.0
      '@nastech/shared':
        specifier: workspace:*
        version: link:../shared

packages:

  '@playwright/test@1.64.0':
    resolution: {integrity: sha512-old}

""" + _LOCK_FILLER + "  zzz-tail:\n    resolution: {integrity: sha512-tail}\n\n"

_LOCK_UPSTREAM = _LOCK_BASE.replace("1.64.0", "1.65.0")

_LOCK_FORK = _LOCK_BASE.replace(
    "  lodash: 4.17.21",
    "  glob@>=9: 14.0.3\n  minimatch@>=7: 11.0.4\n  lodash: 4.17.21",
).replace(
    "      '@playwright/test':",
    "      '@nastech-research/ui':\n"
    "        specifier: 0.19.1\n"
    "        version: 0.19.1\n"
    "      '@playwright/test':",
).replace(
    "  zzz-tail:",
    "  glob@14.0.3:\n"
    "    resolution: {integrity: sha512-glob}\n\n"
    "  minimatch@11.0.4:\n"
    "    resolution: {integrity: sha512-minimatch}\n\n"
    "  zzz-tail:",
)


def _lock_merge_tree(tmp_path, upstream_text=_LOCK_UPSTREAM,
                     fork_text=_LOCK_FORK, playwright="1.65.0",
                     base_text=_LOCK_BASE):
    dst, fork, hermes = _merge_tree(
        tmp_path, upstream_text, fork_text,
        rel="pnpm-lock.yaml", base_text=base_text)
    for rel, group, deps in (
        ("apps/desktop/package.json", "dependencies",
         {"@playwright/test": playwright, "@nastech/shared": "workspace:*"}),
        ("tests-js/package.json", "devDependencies",
         {"@playwright/test": playwright}),
    ):
        path = Path(dst) / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({group: deps}))
    return dst, fork, hermes


def test_pnpm_lock_collision_follows_the_candidate_manifests(tmp_path):
    """The fork's stale dependency region must not override upstream's bump."""
    import yaml

    rules = BrandingRules()
    for text in (_LOCK_BASE, _LOCK_UPSTREAM, _LOCK_FORK):
        assert rules.transform_text(text) == text

    dst, fork, hermes = _lock_merge_tree(tmp_path)
    fixed, unresolved = _reconcile_fork_release_divergence(
        dst, fork_root=fork, upstream_src=hermes)

    assert unresolved == []
    assert fixed == ["pnpm-lock.yaml"]
    text = (Path(dst) / "pnpm-lock.yaml").read_text()
    # upstream's newer dependency and every fork security pin survive
    assert "'@playwright/test':\n        specifier: 1.65.0" in text
    assert "'@playwright/test@1.65.0':" in text
    assert "1.64.0" not in text
    assert "glob@>=9: 14.0.3" in text
    assert "minimatch@>=7: 11.0.4" in text
    assert "glob@14.0.3:" in text
    assert "minimatch@11.0.4:" in text
    assert "      '@nastech/shared':" in text
    assert "<<<<<<<" not in text
    yaml.safe_load(text)  # the resolved lock must parse, not just string-match


# Force a hunk collision the way the real fork did: both sides edited the
# Playwright specifier line.  The non-conflicting regions (pins, other deps)
# still union in.
_LOCK_FORK_CONFLICT = _LOCK_FORK.replace(
    "        specifier: 1.64.0", "        specifier: 1.64.1")


def test_pnpm_lock_conflict_takes_the_candidate_manifests_side(tmp_path):
    """When both sides really collide, the branded newer version wins."""
    dst, fork, hermes = _lock_merge_tree(tmp_path, fork_text=_LOCK_FORK_CONFLICT)
    fixed, unresolved = _reconcile_fork_release_divergence(
        dst, fork_root=fork, upstream_src=hermes)

    assert unresolved == []
    assert fixed == ["pnpm-lock.yaml"]
    text = (Path(dst) / "pnpm-lock.yaml").read_text()
    assert "specifier: 1.65.0" in text
    assert "1.64.1" not in text
    assert "glob@>=9: 14.0.3" in text
    assert "minimatch@>=7: 11.0.4" in text
    assert "      '@nastech/shared':" in text
    assert "<<<<<<<" not in text


# A clean three-way merge can still be manifest-incoherent: the baseline lock
# already carries upstream's root tooling migration (oxlint), the fork lock
# never adopted it (eslint root), and upstream's only later change is in a
# different importer.  The fork side alone "changes" the root importer and
# the package records, so the merge takes fork records under a manifest that
# declares upstream's set -- and a frozen install refuses the result.
_LOCK_ROOT_BASE = """lockfileVersion: '9.0'

overrides:
  lodash: 4.17.21
  dompurify: 3.5.0

importers:
  .:
    devDependencies:
      oxlint:
        specifier: 1.94.0
        version: 1.94.0
      typescript:
        specifier: 5.9.3
        version: 5.9.3
  apps/desktop:
    dependencies:
      '@playwright/test':
        specifier: 1.65.0
        version: 1.65.0

packages:
  oxlint@1.94.0:
    resolution: {integrity: sha512-oxlint}

  typescript@5.9.3:
    resolution: {integrity: sha512-ts}

  filler-one:
    resolution: {integrity: sha512-fill1}

  filler-two:
    resolution: {integrity: sha512-fill2}

  '@playwright/test@1.65.0':
    resolution: {integrity: sha512-pw-old}

snapshots:
  oxlint@1.94.0:

  typescript@5.9.3:

  '@playwright/test@1.65.0':
"""

_LOCK_ROOT_UPSTREAM = _LOCK_ROOT_BASE

_LOCK_ROOT_FORK = _LOCK_ROOT_BASE.replace(
    "  lodash: 4.17.21",
    "  glob@>=9: 14.0.3\n  minimatch@>=7: 11.0.4\n  lodash: 4.17.21",
).replace(
    "  dompurify: 3.5.0",
    "  dompurify: 3.4.17",
).replace(
    "      oxlint:\n        specifier: 1.94.0\n        version: 1.94.0\n"
    "      typescript:\n        specifier: 5.9.3\n        version: 5.9.3",
    "      eslint:\n        specifier: 9.0.0\n        version: 9.0.0\n"
    "      globals:\n        specifier: 15.0.0\n        version: 15.0.0",
).replace(
    "  oxlint@1.94.0:\n    resolution: {integrity: sha512-oxlint}\n\n"
    "  typescript@5.9.3:\n    resolution: {integrity: sha512-ts}\n",
    "  eslint@9.0.0:\n    resolution: {integrity: sha512-eslint}\n\n"
    "  glob@14.0.3:\n    resolution: {integrity: sha512-glob}\n\n"
    "  minimatch@11.0.4:\n    resolution: {integrity: sha512-minimatch}\n",
).replace(
    "  oxlint@1.94.0:\n\n  typescript@5.9.3:\n",
    "  eslint@9.0.0:\n\n  glob@14.0.3:\n\n  minimatch@11.0.4:\n",
).replace(
    "        specifier: 1.65.0\n        version: 1.65.0",
    "        specifier: 1.64.0\n        version: 1.64.0",
).replace(
    "  '@playwright/test@1.65.0':\n    resolution: {integrity: sha512-pw-old}",
    "  '@playwright/test@1.64.0':\n    resolution: {integrity: sha512-pw-fork}",
)


def test_pnpm_lock_clean_merge_is_synced_to_the_manifests(tmp_path):
    """Clean is not coherent: fork root records must yield to the manifests."""
    import yaml

    rules = BrandingRules()
    for text in (_LOCK_ROOT_BASE, _LOCK_ROOT_UPSTREAM, _LOCK_ROOT_FORK):
        assert rules.transform_text(text) == text

    root = tmp_path / "package.json"
    root.write_text(json.dumps({
        "devDependencies": {"oxlint": "1.94.0", "typescript": "5.9.3"},
    }))
    desktop = tmp_path / "apps" / "desktop" / "package.json"
    desktop.parent.mkdir(parents=True)
    desktop.write_text(json.dumps({
        "dependencies": {"@playwright/test": "1.65.0"},
    }))
    (tmp_path / "pnpm-workspace.yaml").write_text(
        "overrides:\n"
        "  lodash: 4.17.21\n"
        "  dompurify: 3.5.0\n"
        "  'glob@>=9': 14.0.3\n"
        "  'minimatch@>=7': 11.0.4\n",
        encoding="utf-8",
    )

    # The premise, checked directly: the clean merge keeps the fork root.
    merged, conflict = _merge_fork_edits(
        _LOCK_ROOT_BASE, _LOCK_ROOT_UPSTREAM, _LOCK_ROOT_FORK)
    assert not conflict
    assert "      eslint:" in merged

    resolved = _resolve_pnpm_lock_divergence(
        str(tmp_path), _LOCK_ROOT_UPSTREAM, _LOCK_ROOT_FORK,
        _LOCK_ROOT_BASE, rules)
    assert resolved is not None
    assert "      eslint:" not in resolved
    assert "      oxlint:\n        specifier: 1.94.0" in resolved
    assert "      typescript:\n        specifier: 5.9.3" in resolved
    assert "  oxlint@1.94.0:" in resolved
    assert "  typescript@5.9.3:" in resolved
    assert "specifier: 1.65.0" in resolved
    assert "specifier: 1.64.0" not in resolved
    assert "'@playwright/test@1.65.0':" in resolved
    assert "glob@>=9: 14.0.3" in resolved
    assert "minimatch@11.0.4:" in resolved
    assert "  dompurify: 3.5.0" in resolved
    assert "dompurify: 3.4.17" not in resolved
    assert "<<<<<<<" not in resolved
    yaml.safe_load(resolved)
    # The sync is a fixed point on its own output.
    assert _sync_lockfile_importers_to_manifests(
        str(tmp_path), resolved, _LOCK_ROOT_UPSTREAM) == resolved


# The fork's glob override in a genuine three-way collision: baseline resolved
# glob@11.0.0, upstream bumped it to 13.0.7, the fork's glob@>=9 pin forces
# 14.0.3.  The packages and snapshots entries for glob collide on all three
# sides, so taking ours would keep the override line while dropping the very
# package it resolves to (and an earlier attempt to satisfy the presence
# check by inserting bare ``glob@14.0.3`` lines made the lock unparseable --
# run 47662003210, yq ScannerError at the inserted lines).
_LOCK_GLOB_BASE = """lockfileVersion: '9.0'

overrides:
  lodash: 4.17.21

importers:
  apps/desktop:
    dependencies:
      '@playwright/test':
        specifier: 1.64.0
        version: 1.64.0

packages:

  '@playwright/test@1.64.0':
    resolution: {integrity: sha512-old}

  glob@11.0.0:
    resolution: {integrity: sha512-glob11}

  minimatch@9.0.9:
    resolution: {integrity: sha512-minimatch9}

  zzz-tail:
    resolution: {integrity: sha512-tail}

snapshots:

  '@playwright/test@1.64.0':
    dependencies:
      glob: 11.0.0

  glob@11.0.0:
    dependencies:
      minimatch: 9.0.9

  minimatch@9.0.9: {}

  zzz-tail: {}

"""

_LOCK_GLOB_UPSTREAM = (
    _LOCK_GLOB_BASE.replace("1.64.0", "1.65.0").replace("glob@11.0.0", "glob@13.0.7")
    .replace("glob: 11.0.0", "glob: 13.0.7")
)

_LOCK_GLOB_FORK = (
    _LOCK_GLOB_BASE.replace(
        "  lodash: 4.17.21",
        "  glob@>=9: 14.0.3\n  minimatch@>=7: 11.0.4\n  lodash: 4.17.21",
    ).replace("glob@11.0.0", "glob@14.0.3").replace("sha512-glob11", "sha512-glob14")
    .replace("glob: 11.0.0", "glob: 14.0.3").replace("minimatch: 9.0.9", "minimatch: 11.0.4")
    .replace("minimatch@9.0.9", "minimatch@11.0.4")
)


def test_identical_duplicate_lockfile_keys_are_collapsed_but_differing_ones_fail(tmp_path):
    """Hunk-granularity take-ours can re-insert unchanged spans; pnpm rejects
    any duplicate mapping key, so identical repeats collapse and differing
    repeats fail closed instead of picking a side silently."""
    lines = [
        "lockfileVersion: '9.0'\n",
        "\n",
        "importers:\n",
        "\n",
        "packages:\n",
        "  a@1.0.0:\n",                          # 5
        "    resolution: {integrity: sha512-a}\n",  # 6
        "\n",
        "  b@1.0.0: {}\n",
        "\n",
        "  a@1.0.0:\n",                          # 10
        "    resolution: {integrity: sha512-a}\n",  # 11
        "\n",
        "snapshots:\n",
        "  a@1.0.0: {}\n",
        "\n",
        "  a@1.0.0: {}\n",
    ]
    rendered = "".join(lines)
    result = _sync_lockfile_importers_to_manifests(str(tmp_path), rendered, rendered)
    assert result is not None
    packages = result.split("packages:\n", 1)[1].split("snapshots:", 1)[0]
    assert packages.count("a@1.0.0:") == 1
    snapshots = result.split("snapshots:\n", 1)[1]
    assert snapshots.count("a@1.0.0:") == 1
    # a repeated key whose contents differ cannot be judged; fail closed
    differing_lines = list(lines)
    differing_lines[11] = differing_lines[11].replace("sha512-a", "sha512-DIFFERENT")
    differing = "".join(differing_lines)
    assert differing != rendered
    assert _sync_lockfile_importers_to_manifests(str(tmp_path), differing, differing) is None


def test_npmrc_min_release_age_exclude_brands_scoped_package_value(tmp_path):
    """Comment-locked .npmrc keeps directives byte-identical except a scoped
    package name in min-release-age-exclude[] that would otherwise leak
    upstream branding into the candidate."""
    npmrc = tmp_path / "apps" / "docs" / ".npmrc"
    npmrc.parent.mkdir(parents=True)
    npmrc.write_text(
        "# keep comment @nous-research/image-size byte-identical\n"
        "min-release-age-exclude[]=@nous-research/image-size\n"
        "min-release-age-exclude[]=mermaid\n"
        "other-directive=@nous-research/image-size\n",
        encoding="utf-8",
    )
    changed = _reconcile_npmrc_min_release_age_exclude_brand(
        str(tmp_path), BrandingRules())
    assert changed == ["apps/docs/.npmrc"]
    rendered = npmrc.read_text(encoding="utf-8")
    assert "min-release-age-exclude[]=@nastech-research/image-size\n" in rendered
    assert "min-release-age-exclude[]=mermaid\n" in rendered
    assert "other-directive=@nous-research/image-size\n" in rendered
    assert "# keep comment @nous-research/image-size byte-identical\n" in rendered
    assert _reconcile_npmrc_min_release_age_exclude_brand(
        str(tmp_path), BrandingRules()) == []


def test_pnpm_minimum_release_age_exclusions_are_added_without_dropping_fork_entries(tmp_path):
    """Upstream exemptions inside fork-preferred conflicted hunks still matter.

    The fork-preferred replay can keep the fork's ``minimumReleaseAgeExclude``
    entries while the generated lock carries upstream packages whose publish
    time is inside ``minimumReleaseAge``; pnpm rejects those lockfile entries
    unless the upstream exemption is present.  Fork-local entries are kept.
    """
    workspace = tmp_path / "pnpm-workspace.yaml"
    workspace.write_text(
        "minimumReleaseAge: 20160\n"
        "minimumReleaseAgeExclude:\n"
        "  - electron@44.10.2  # keep\n"
        "  - pele@1.13.0  # keep\n"
        "  - tar@7.5.24  # keep fork copy\n"
        "\n"
        "overrides:\n"
        "  lodash: 4.18.1\n",
        encoding="utf-8",
    )
    changed = _reconcile_pnpm_minimum_release_age_exclusions(str(tmp_path))
    assert changed == ["pnpm-workspace.yaml"]
    rendered = workspace.read_text(encoding="utf-8")
    assert "electron@44.10.2" in rendered
    assert "pele@1.13.0" in rendered
    assert rendered.count("tar@7.5.24") == 1  # existing key is not duplicated
    assert "'@nastech-research/ui@0.19.2'" in rendered
    import yaml
    parsed = yaml.safe_load(rendered)
    assert "@nastech-research/ui@0.19.2" in parsed["minimumReleaseAgeExclude"] or any(
        str(entry).startswith("@nastech-research/ui@0.19.2")
        for entry in parsed["minimumReleaseAgeExclude"]
    )
    # idempotent
    assert _reconcile_pnpm_minimum_release_age_exclusions(str(tmp_path)) == []


def test_pnpm_workspace_exclusions_survive_the_fork_preferred_replay(tmp_path):
    """Upstream ``packages:`` exclusions dropped by the fork replay return.

    ``pnpm-workspace.yaml`` resolves fork-side per hunk, so upstream's
    ``- '!apps/docs'`` exclusion (the docs app keeps its own npm lockfile)
    is lost whenever it lands in a hunk the fork also rewrote.  The
    candidate then carries ``apps/docs/package.json`` under ``apps/*``
    with no lockfile importer for it, and every frozen install fails
    with ``ERR_PNPM_PACKAGE_MANAGER_NO_IMPORTER`` (100Ways run
    48360353577, the pnpm-deps FOD probe).  Positive upstream patterns
    are deliberately NOT unioned: the fork's member list is its own.
    """
    dst = tmp_path / "candidate"
    upstream = tmp_path / "upstream"
    dst.mkdir()
    upstream.mkdir()
    (dst / "pnpm-workspace.yaml").write_text(
        "packages:\n"
        "  - apps/*\n"
        "  - ui-tui\n"
        "  - web\n"
        "\n"
        "engineStrict: true\n"
        "\n"
        "# Minutes (14 days). Checked whenever the lockfile is resolved.\n"
        "minimumReleaseAge: 20160\n"
        "# Exemptions are exact `name@version` entries, one per line.\n"
        "minimumReleaseAgeExclude:\n"
        "  - electron@44.10.2  # keep\n"
        "\n"
        "overrides:\n"
        "  lodash: 4.18.1\n",
        encoding="utf-8",
    )
    (upstream / "pnpm-workspace.yaml").write_text(
        "packages:\n"
        "  - apps/*\n"
        "  # The docs app keeps its own npm lockfile and install.\n"
        "  - '!apps/docs'\n"
        "  - ui-tui\n"
        "  - '!apps/legacy-docs'\n"
        "  - some-upstream-only-member\n"
        "\n"
        "overrides:\n"
        "  lodash: 4.17.21\n",
        encoding="utf-8",
    )
    changed = _reconcile_pnpm_workspace_exclusions(str(dst), str(upstream))
    assert changed == ["pnpm-workspace.yaml"]
    rendered = (dst / "pnpm-workspace.yaml").read_text(encoding="utf-8")
    import yaml
    parsed = yaml.safe_load(rendered)
    assert "!apps/docs" in parsed["packages"]
    assert "!apps/legacy-docs" in parsed["packages"]
    assert "some-upstream-only-member" not in parsed["packages"]
    assert parsed["overrides"] == {"lodash": "4.18.1"}  # fork pin untouched
    assert parsed["minimumReleaseAge"] == 20160
    assert parsed["minimumReleaseAgeExclude"] == ["electron@44.10.2"]
    # idempotent
    assert _reconcile_pnpm_workspace_exclusions(str(dst), str(upstream)) == []


def test_pnpm_lock_replays_the_workspace_pins_before_resolving_its_collision(tmp_path):
    """A lock collision can need fork ``pnpm-workspace`` overrides first.

    ``_sync_lockfile_importers_to_manifests`` rebuilds a lock's ``overrides``
    section from ``pnpm-workspace.yaml`` and ``_resolve_pnpm_lock_divergence``
    refuses to resolve without the fork's pinned overrides.  Both files collide
    with upstream churn in the same replay, so the workspace file (fork-
    preferred) must replay before ``pnpm-lock.yaml`` -- processing the lock
    first fails closed on pins that would have merged in had the workspace
    file been seen.  Regression for the release-plane watchdog collision on
    pnpm-lock.yaml after upstream workspace churn.
    """
    rel_lock = "pnpm-lock.yaml"
    rel_ws = "pnpm-workspace.yaml"
    hermes = tmp_path / "hermes-agent"
    hermes.mkdir()
    subprocess.run(["git", "init", "-q", str(hermes)], check=True)
    subprocess.run(["git", "-C", str(hermes), "config", "user.email", "t@t"], check=True)
    subprocess.run(["git", "-C", str(hermes), "config", "user.name", "t"], check=True)
    hermes = str(hermes)
    ws_base = "overrides:\n  lodash: 4.17.21\n"
    ws_fork = (
        "overrides:\n"
        "  lodash: 4.17.21\n"
        "  'glob@>=9': 14.0.3\n"
        "  'minimatch@>=7': 11.0.4\n"
    )
    baseline = commit(hermes, {rel_lock: _LOCK_GLOB_BASE, rel_ws: ws_base},
                      "upstream writes the lock")
    commit(hermes, {rel_lock: _LOCK_GLOB_UPSTREAM}, "upstream bumps the lock")

    dst = tmp_path / "branded"
    dst.mkdir()
    (dst / rel_lock).write_text(_LOCK_GLOB_UPSTREAM)
    (dst / rel_ws).write_text(ws_base)
    fork = tmp_path / "nastech-agent"
    fork.mkdir()
    (fork / rel_lock).write_text(_LOCK_GLOB_FORK)
    (fork / rel_ws).write_text(ws_fork)
    (fork / "manifest.json").write_text(json.dumps({"upstream_sha": baseline}))

    for rel, group, deps in (
        ("apps/desktop/package.json", "dependencies",
         {"@playwright/test": "1.65.0", "@nastech/shared": "workspace:*"}),
        ("tests-js/package.json", "devDependencies", {"@playwright/test": "1.65.0"}),
    ):
        path = dst / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps({group: deps}))

    _fixed, unresolved = _reconcile_fork_release_divergence(
        str(dst), fork_root=str(fork), upstream_src=hermes)

    assert unresolved == []


def test_pnpm_lock_glob_collision_keeps_the_pinned_entry_and_parses(tmp_path):
    """The override's own packages/snapshots entries survive the collision."""
    import yaml

    rules = BrandingRules()
    for text in (_LOCK_GLOB_BASE, _LOCK_GLOB_UPSTREAM, _LOCK_GLOB_FORK):
        assert rules.transform_text(text) == text

    dst, fork, hermes = _lock_merge_tree(
        tmp_path, upstream_text=_LOCK_GLOB_UPSTREAM,
        fork_text=_LOCK_GLOB_FORK, base_text=_LOCK_GLOB_BASE)
    fixed, unresolved = _reconcile_fork_release_divergence(
        dst, fork_root=fork, upstream_src=hermes)

    assert unresolved == []
    assert fixed == ["pnpm-lock.yaml"]
    text = (Path(dst) / "pnpm-lock.yaml").read_text()
    assert "<<<<<<<" not in text and ">>>>>>>" not in text
    # The produced lock must PARSE: bare pin lines without ": version" once
    # satisfied string checks while the pnpm-deps derivation died on them.
    doc = yaml.safe_load(text)
    assert doc["overrides"]["glob@>=9"] == "14.0.3"
    assert doc["overrides"]["minimatch@>=7"] == "11.0.4"
    assert "glob@14.0.3" in doc["packages"]
    assert "minimatch@11.0.4" in doc["packages"]
    assert "glob@13.0.7" not in doc["packages"]
    assert "glob@11.0.0" not in doc["packages"]
    assert doc["snapshots"]["glob@14.0.3"]["dependencies"]["minimatch"] == "11.0.4"
    assert doc["snapshots"]["@playwright/test@1.65.0"]["dependencies"]["glob"] == "14.0.3"
    assert "'@playwright/test@1.65.0':" in text


# Built programmatically so a literal conflict marker never appears in this
# source file (git diff --check rejects those, even in test fixtures).
_CONFLICT_MARKERS = (
    "<" * 7 + " branded upstream tip\n",
    "=" * 7 + "\n",
    ">" * 7 + " the fork\n",
)


def test_pnpm_importer_hunk_keeps_only_manifest_declared_deps(tmp_path):
    """A mixed hunk: drop upstream's deleted UI, keep the workspace dep."""
    app = tmp_path / "apps" / "desktop"
    app.mkdir(parents=True)
    (app / "package.json").write_text(json.dumps({
        "dependencies": {"@nastech/shared": "workspace:*"},
    }))
    start, sep, end = _CONFLICT_MARKERS
    text = (
        "importers:\n  apps/desktop:\n    dependencies:\n"
        + start + sep
        + "      '@nastech-research/ui':\n"
        "        specifier: 0.19.1\n"
        "        version: 0.19.1\n"
        "      '@nastech/shared':\n"
        "        specifier: workspace:*\n"
        "        version: link:../shared\n"
        + end
    )

    resolved, unresolved = _resolve_hunks_taking_ours_keep_manifest_deps(
        text, str(tmp_path))

    assert unresolved is False
    assert "'@nastech-research/ui':" not in resolved
    assert "'@nastech/shared':" in resolved
    assert start.strip() not in resolved


def test_pnpm_importer_hunk_without_manifest_fails_closed(tmp_path):
    """No manifest means no honest answer about the importer's dependencies."""
    start, sep, end = _CONFLICT_MARKERS
    text = (
        "importers:\n  apps/desktop:\n    dependencies:\n"
        + start + sep
        + "      '@nastech/shared':\n"
        "        specifier: workspace:*\n"
        "        version: link:../shared\n"
        + end
    )
    resolved, unresolved = _resolve_hunks_taking_ours_keep_manifest_deps(
        text, str(tmp_path))
    assert unresolved is True
    assert start.strip() in resolved


@pytest.mark.parametrize(
    "upstream_text,fork_text,playwright",
    [
        # upstream dropped Playwright: the manifest's version is nowhere in
        # the branded side, so there is no honest resolution
        (_LOCK_UPSTREAM.replace(
            "\n  '@playwright/test@1.65.0':\n"
            "    resolution: {integrity: sha512-old}\n", "\n"),
         _LOCK_FORK_CONFLICT, "1.65.0"),
        # the fork dropped its own pins: nothing proves the result safe
        (_LOCK_UPSTREAM,
         _LOCK_FORK_CONFLICT.replace("  glob@>=9: 14.0.3\n", ""), "1.65.0"),
        # the candidate manifest asks for the fork's version: the branded side
        # is no longer the authority
        (_LOCK_UPSTREAM, _LOCK_FORK_CONFLICT, "1.64.0"),
    ],
)
def test_pnpm_lock_collision_stays_fail_closed_on_drift(
    tmp_path, upstream_text, fork_text, playwright
):
    """A moved version or a missing pin must not be resolved blindly."""
    dst, fork, hermes = _lock_merge_tree(
        tmp_path, upstream_text, fork_text, playwright)

    _fixed, unresolved = _reconcile_fork_release_divergence(
        dst, fork_root=fork, upstream_src=hermes)

    assert unresolved == ["pnpm-lock.yaml"]


_MERGE_QUOTE_BASE = """FEED = "https://cdn.example.test/feed"


def publish(tag: str) -> str:
    return f"{FEED}/{tag}"


def promote(channel: str) -> None:
    print("promoting", channel)
"""

# The fork retires the feed and reaps the channel it promoted; upstream moves
# the download path in a region the fork never touched.
_MERGE_QUOTE_FORK = _MERGE_QUOTE_BASE.replace(
    'FEED = "https://cdn.example.test/feed"',
    "# The bucket is retired: assets are read back from the release they were staged on.\n"
    'FEED = "https://github.com/nastechresearch/nastech-agent/releases/download"',
).replace(
    '    print("promoting", channel)\n',
    '    print("promoting", channel)\n    _reap(channel)\n',
)

_MERGE_QUOTE_TIP = _MERGE_QUOTE_BASE.replace(
    '    return f"{FEED}/{tag}"',
    '    return f"{FEED}/{tag}/download"',
)


def test_a_stale_span_quote_yields_to_the_forks_own_file(tmp_path):
    """A table that quoted part of the fork's fix into the line the fork itself
    moved collides with that file -- while the same fix merges cleanly against
    the text branding produced. The retry takes it, but only because every line
    the table added is in the fork's file too."""
    hermes = tmp_path / "hermes-agent"
    hermes.mkdir()
    subprocess.run(["git", "init", "-q", str(hermes)], check=True)
    subprocess.run(["git", "-C", str(hermes), "config", "user.email", "t@t"], check=True)
    subprocess.run(["git", "-C", str(hermes), "config", "user.name", "t"], check=True)
    baseline = commit(str(hermes), {"scripts/releases/r2.py": _MERGE_QUOTE_BASE},
                      "upstream writes the bucket feed")
    tip = commit(str(hermes), {"scripts/releases/r2.py": _MERGE_QUOTE_TIP},
                 "upstream spells the download path")
    assert tip != baseline

    # A span table quoted only the feed line -- the quote the fork has since grown.
    quoted = _MERGE_QUOTE_TIP.replace(
        'FEED = "https://cdn.example.test/feed"',
        'FEED = "https://github.com/nastechresearch/nastech-agent/releases/download"',
    )
    dst = tmp_path / "branded"
    (dst / "scripts" / "releases").mkdir(parents=True)
    (dst / "scripts" / "releases" / "r2.py").write_text(quoted)

    fork = tmp_path / "nastech-agent"
    (fork / "scripts" / "releases").mkdir(parents=True)
    (fork / "scripts" / "releases" / "r2.py").write_text(_MERGE_QUOTE_FORK)
    (fork / "manifest.json").write_text(json.dumps({"upstream_sha": baseline}))

    fixed, unresolved = _reconcile_fork_release_divergence(
        str(dst), fork_root=str(fork), upstream_src=str(hermes))

    assert unresolved == []
    text = (dst / "scripts" / "releases" / "r2.py").read_text()
    assert fixed == ["scripts/releases/r2.py"]
    assert "# The bucket is retired" in text                  # the fork's own comment
    assert 'f"{FEED}/{tag}/download"' in text                 # upstream's change
    assert "_reap(channel)" in text                           # the fork's other edit

def test_a_collision_is_reported_not_guessed_at(tmp_path):
    """Both sides rewrote the same line: keeping either alone is a silent
    decision about what users download, so the run says which file it is."""
    theirs = _MERGE_FORK
    ours = _MERGE_UPSTREAM_BASE.replace(
        'FEED = "https://cdn.example.test/feed"',
        'FEED = "https://pages.nastech.test/feed"',
    )
    dst, fork, hermes = _merge_tree(tmp_path, ours, theirs,
                                    rel="scripts/releases/r2.py")

    fixed, unresolved = _reconcile_fork_release_divergence(
        dst, fork_root=fork, upstream_src=hermes)

    assert unresolved == ["scripts/releases/r2.py"]
    assert fixed == []
    # The candidate is left exactly as branding and the span tables produced it.
    assert (Path(dst) / "scripts" / "releases" / "r2.py").read_text() == ours


# Upstream and the fork both extend the same import block; the fork also
# retires the bucket feed in a region upstream left alone.
_IMPORT_MERGE_BASE = '''"""Publish one release."""

from scripts.releases.channels import ChannelPublisher

FEED = "https://cdn.example.test/feed"


def publish(tag: str) -> str:
    return f"{FEED}/{tag}"
'''

_IMPORT_MERGE_TIP = _IMPORT_MERGE_BASE.replace(
    "from scripts.releases.channels import ChannelPublisher\n",
    "from scripts.releases.channels import ChannelPublisher\n"
    "from scripts.releases.desktop_targets import NATIVE_LEGS\n",
)

_IMPORT_MERGE_FORK = _IMPORT_MERGE_BASE.replace(
    "from scripts.releases.channels import ChannelPublisher\n",
    "from scripts.releases.channels import ChannelPublisher, write_immutable_feeds\n",
).replace(
    'FEED = "https://cdn.example.test/feed"',
    'FEED = "https://github.com/nastechresearch/nastech-agent/releases/download"',
)


def test_an_import_only_conflict_unions_both_sides(tmp_path):
    """Upstream adds one import where the fork adds another and the merge
    refuses the whole file -- that is how ``channel_releases.py`` silently
    lost the fork's termux advance for several syncs.  Import regions are
    additive, so both sides' imports land and the fork's body fix rides with
    them."""
    dst, fork, hermes = _merge_tree(tmp_path, _IMPORT_MERGE_TIP, _IMPORT_MERGE_FORK,
                                    base_text=_IMPORT_MERGE_BASE)

    fixed, unresolved = _reconcile_fork_release_divergence(
        dst, fork_root=fork, upstream_src=hermes)

    text = (Path(dst) / "scripts" / "releases" / "stable.py").read_text()
    assert unresolved == []
    assert fixed == ["scripts/releases/stable.py"]
    assert "from scripts.releases.desktop_targets import NATIVE_LEGS" in text
    assert ("from scripts.releases.channels import "
            "ChannelPublisher, write_immutable_feeds" in text)
    assert "github.com/nastechresearch/nastech-agent/releases/download" in text


def _merge_probe_tree(tmp_path, ours, theirs,
                      rel="tests/scripts/test_divergence_probe.py"):
    """The three trees the merge reads, in a path no other reconciler claims.

    ``reconcile_tree`` runs every reconciler, and the release-lane ones
    require anchors in the files they know -- a fixture colliding in
    ``scripts/releases/stable.py`` trips ``SigningGatedLaneError`` before the
    divergence merge is reached.  ``tests/scripts/`` is inside
    ``_FORK_MERGE_PREFIXES`` and outside every anchor table.
    """
    return _merge_tree(tmp_path, ours, theirs, rel=rel)


def test_a_body_collision_fails_reconcile_tree(tmp_path):
    """A collision recorded and forgotten shipped a ``sequencer.py`` that
    called a ``channel_releases.advance_termux_apt`` no sync had carried for
    several updates.  ``reconcile_tree`` now raises, so conformance reports
    the file and no candidate with a silently dropped release lane passes the
    gate."""
    theirs = _MERGE_FORK
    ours = _MERGE_UPSTREAM_BASE.replace(
        'FEED = "https://cdn.example.test/feed"',
        'FEED = "https://pages.nastech.test/feed"',
    )
    dst, fork, hermes = _merge_probe_tree(tmp_path, ours, theirs)

    with pytest.raises(ForkDivergenceMergeError) as excinfo:
        reconcile_tree(dst, fork_root=fork, upstream_src=hermes)
    assert "tests/scripts/test_divergence_probe.py" in str(excinfo.value)


def test_the_import_union_resolves_the_real_conflict_shape():
    """The exact hunk the 7d777095 sync produced: both sides extend the same
    ``scripts.releases.channels`` import differently."""
    conflicted = (
        "from scripts.releases.progress import log\n"
        "<<<<<<< ours\n"
        "from scripts.releases.desktop_targets import NATIVE_LEGS\n"
        "from scripts.releases.channels import ChannelPublisher, R2ChannelStore\n"
        "=======\n"
        "from scripts.releases.channels import ChannelPublisher, write_immutable_feeds\n"
        ">>>>>>> theirs\n"
        "from scripts.releases.r2_scope import channel_public_base\n"
    )
    resolved, conflicted_flag = _resolve_import_conflict_hunks(conflicted)

    assert conflicted_flag is False
    assert "from scripts.releases.desktop_targets import NATIVE_LEGS" in resolved
    assert ("from scripts.releases.channels import "
            "ChannelPublisher, R2ChannelStore, write_immutable_feeds" in resolved)
    assert "<<<<<<<" not in resolved


def test_a_parenthesized_from_import_stays_conflicted():
    """A multi-line from-import is not something the union can express; the
    hunk stays for the retry/`ForkDivergenceMergeError` path instead of
    shipping a mangled import."""
    conflicted = (
        "<<<<<<< ours\n"
        "from scripts.releases.channels import (\n"
        "    ChannelPublisher,\n"
        ")\n"
        "=======\n"
        "from scripts.releases.channels import ChannelPublisher\n"
        ">>>>>>> theirs\n"
    )
    resolved, conflicted_flag = _resolve_import_conflict_hunks(conflicted)

    assert conflicted_flag is True
    assert "<<<<<<<" in resolved


_POLICY_COLLISION_TIP = _MERGE_UPSTREAM_BASE.replace(
    "def _touch(channel: str) -> None:\n    return None\n",
    "def _touch(channel: str) -> None:\n    return None\n\n\nAUDIT_DAYS = 30\n",
).replace(
    "def _touch(channel: str) -> None:",
    "def _record(channel: str) -> None:",
).replace("_touch(", "_record(")

_POLICY_COLLISION_FORK = _MERGE_UPSTREAM_BASE.replace(
    'FEED = "https://cdn.example.test/feed"',
    'FEED = "https://github.com/nastechresearch/nastech-agent/releases/download"',
).replace(
    "def _touch(channel: str) -> None:",
    "def _reap(channel: str) -> None:",
).replace("_touch(", "_reap(")


def test_a_policy_table_file_resolves_its_collision_fork_side(tmp_path):
    """The fork's owned release plane has a documented collision answer.

    ``tests/scripts/test_stable_release.py`` is in
    ``_FORK_PREFERRED_DIVERGENCE_FILES``: when both sides rewrote the same
    region, the fork's side is the answer -- but only for that region.  The
    rest of the merge still unions, so upstream's dry-run (added in a region
    the fork left alone) lands alongside the fork's fix.
    """
    rel = "tests/scripts/test_stable_release.py"
    dst, fork, hermes = _merge_tree(
        tmp_path, _POLICY_COLLISION_TIP, _POLICY_COLLISION_FORK,
        rel=rel, base_text=_MERGE_UPSTREAM_BASE)

    fixed, unresolved = _reconcile_fork_release_divergence(
        dst, fork_root=fork, upstream_src=hermes)

    text = (Path(dst) / rel).read_text()
    assert unresolved == []
    assert fixed == [rel]
    # The fork's side of the collided region.
    assert "def _reap(channel: str) -> None:" in text
    assert "_record" not in text
    # Upstream's addition outside the collision still landed.
    assert "AUDIT_DAYS = 30" in text
    # The fork's non-collided fix rode the union too.
    assert "releases/download" in text


def test_the_os_lane_runner_budget_resolves_fork_side(tmp_path):
    """The fork's 4-core timeout budget survives upstream's env-block edit."""
    rel = ".github/workflows/tests-os.yml"
    base = (
        "jobs:\n"
        "  os-tests:\n"
        "    steps:\n"
        "      - name: Run\n"
        "        env:\n"
        "          NASTECH_TEST_SLICE: ${{ matrix.slice || '' }}\n"
        "          NASTECH_TEST_FILE_TIMEOUT: '900'\n"
    )
    upstream = base.replace(
        "          NASTECH_TEST_SLICE: ${{ matrix.slice || '' }}\n", ""
    ).replace(
        "          NASTECH_TEST_FILE_TIMEOUT: '900'\n", ""
    )
    fork = base.replace(
        "          NASTECH_TEST_FILE_TIMEOUT: '900'\n",
        "          NASTECH_TEST_FILE_TIMEOUT: '1200'\n",
    )
    dst, fork_root, hermes = _merge_tree(
        tmp_path, upstream, fork, rel=rel, base_text=base)

    fixed, unresolved = _reconcile_fork_release_divergence(
        dst, fork_root=fork_root, upstream_src=hermes)

    assert unresolved == []
    assert fixed == [rel]
    text = (Path(dst) / rel).read_text()
    assert "NASTECH_TEST_FILE_TIMEOUT: '1200'" in text
    assert "NASTECH_TEST_FILE_TIMEOUT: '900'" not in text
    assert "<<<<<<<" not in text


def test_the_darwin_handoff_seam_resolves_its_collision_fork_side(tmp_path):
    """``scripts/releases/darwin.py`` is the fork's owned plane too.

    The fork's handoff-store seam (#205) re-indents ``finalize``'s whole body
    under ``if transport is r2_module:``, so any upstream edit inside that
    region collides with the fork's insertion hunk.  The fork's side is the
    answer for the collided region; upstream's changes outside it still
    union in.
    """
    rel = "scripts/releases/darwin.py"
    dst, fork, hermes = _merge_tree(
        tmp_path, _POLICY_COLLISION_TIP, _POLICY_COLLISION_FORK,
        rel=rel, base_text=_MERGE_UPSTREAM_BASE)

    fixed, unresolved = _reconcile_fork_release_divergence(
        dst, fork_root=fork, upstream_src=hermes)

    text = (Path(dst) / rel).read_text()
    assert unresolved == []
    assert fixed == [rel]
    # The fork's side of the collided region.
    assert "def _reap(channel: str) -> None:" in text
    # Upstream's addition outside the collision still landed.
    assert "AUDIT_DAYS = 30" in text
    # The fork's non-collided fix rode the union too.
    assert "releases/download" in text


def test_the_docs_search_monitor_collision_resolves_fork_side(tmp_path):
    """The fork's docs-search monitor owns its repository identity outright.

    Upstream renamed the monitored repository and the docs origin in the very
    lines the fork had already branded; the fork's side is the documented answer
    for the collided region, and the rest of the workflow unions as usual.
    """
    rel = ".github/workflows/docs-search-monitor.yml"
    base = (
        "name: Docs Search Monitor\n"
        "\n"
        "on:\n"
        "  schedule:\n"
        "    - cron: '17 */6 * * *'\n"
        "\n"
        "jobs:\n"
        "  probe:\n"
        "    if: github.repository == 'NostechResearch/old-name'\n"
        "    runs-on: ubuntu-latest\n"
    )
    upstream = base.replace("NostechResearch/old-name", "NousResearch/hermes-agent")
    fork = base.replace("NostechResearch/old-name", "NastechResearch/nastech-agent")
    dst, fork_root, hermes = _merge_tree(tmp_path, upstream, fork, rel=rel, base_text=base)

    fixed, unresolved = _reconcile_fork_release_divergence(
        dst, fork_root=fork_root, upstream_src=hermes)

    assert unresolved == []
    assert fixed == [rel]
    text = (Path(dst) / rel).read_text()
    assert "github.repository == 'NastechResearch/nastech-agent'" in text
    assert "NousResearch/hermes-agent" not in text
    assert "<<<<<<<" not in text


def test_the_docs_site_checks_collision_resolves_fork_side(tmp_path):
    """The fork's docs-site-checks workflow owns its just-recipe drive.

    Upstream moved the same workflow's install step off the fork's ``just
    docs-install`` recipe onto a direct npm invocation; both sides rewrote the
    same step region, and the fork's side is the documented answer for the
    collided hunk while the rest of the workflow unions as usual.
    """
    rel = ".github/workflows/docs-site-checks.yml"
    base = (
        "name: Docs Site Checks\n"
        "\n"
        "on:\n"
        "  workflow_call:\n"
        "    inputs:\n"
        "      commit:\n"
        "        description: Commit to test and build. Empty keeps the triggering commit.\n"
        "        type: string\n"
        "        default: ''\n"
        "\n"
        "permissions:\n"
        "  contents: read\n"
        "\n"
        "jobs:\n"
        "  docs-site-checks:\n"
        "    runs-on: ubuntu-latest\n"
        "    timeout-minutes: 20\n"
        "    steps:\n"
        "      - name: Install website dependencies\n"
        "        run: just docs-install\n"
    )
    upstream = base.replace("just docs-install", "npm ci --prefix website")
    fork = base.replace(
        "just docs-install",
        "just docs-install -- --frozen-lockfile",
    )
    dst, fork_root, hermes = _merge_tree(tmp_path, upstream, fork, rel=rel, base_text=base)

    fixed, unresolved = _reconcile_fork_release_divergence(
        dst, fork_root=fork_root, upstream_src=hermes)

    assert unresolved == []
    assert fixed == [rel]
    text = (Path(dst) / rel).read_text()
    assert "just docs-install -- --frozen-lockfile" in text
    assert "npm ci --prefix website" not in text
    assert "<<<<<<<" not in text


def test_the_macos_artifact_record_collision_resolves_fork_side(tmp_path):
    """The fork's macOS update-ZIP owner-writeability fix is the fork's release fix.

    Upstream's older copy of the artifact-record test predates the Squirrel.Mac
    owner-writeability fix; both sides rewrote the same identity region, and the
    fork's side -- fix included -- is the answer.
    """
    rel = "tests/scripts/test_macos_channel_artifact_record.py"
    base = (
        'IDENTITY = "ai.nousresearch.test"\n'
        'PAYLOAD = "Product.app/Contents/Resources/payload/"\n'
    )
    upstream = (
        'IDENTITY = "ai.hermes.test"\n'
        'PAYLOAD = "Product.app/Contents/Resources/payload/"\n'
    )
    fork = (
        'IDENTITY = "ai.nastech.test"\n'
        'PAYLOAD = "Product.app/Contents/Resources/payload/"\n'
        'OWNER_WRITABLE = [\n'
        "    (PAYLOAD, 0o755, b\"\"),\n"
        "]\n"
    )
    dst, fork_root, hermes = _merge_tree(tmp_path, upstream, fork, rel=rel, base_text=base)

    fixed, unresolved = _reconcile_fork_release_divergence(
        dst, fork_root=fork_root, upstream_src=hermes)

    assert unresolved == []
    assert fixed == [rel]
    text = (Path(dst) / rel).read_text()
    assert 'IDENTITY = "ai.nastech.test"' in text
    assert "OWNER_WRITABLE" in text
    assert "<<<<<<<" not in text


def test_the_fork_pin_plane_files_resolve_fork_side(tmp_path):
    """The fork's dependency-pin plane files are fork-preferred release-plane paths.

    ``pnpm-workspace.yaml`` collided with upstream rewrites of the same override
    region and resolves to the fork's pin side.  ``pnpm-lock.yaml`` is deliberately
    absent from that table: its dedicated resolver owns the lock and stays
    fail-closed on drift, which is what the lock-collision tests pin down.
    """
    assert "pnpm-workspace.yaml" in updates._FORK_PREFERRED_DIVERGENCE_FILES
    assert "pnpm-lock.yaml" not in updates._FORK_PREFERRED_DIVERGENCE_FILES
    assert ".github/workflows/docs-search-monitor.yml" in updates._FORK_PREFERRED_DIVERGENCE_FILES
    assert ".github/workflows/docs-site-checks.yml" in updates._FORK_PREFERRED_DIVERGENCE_FILES
    assert "tests/scripts/test_macos_channel_artifact_record.py" in (
        updates._FORK_PREFERRED_DIVERGENCE_FILES
    )
    assert "tests/scripts/test_windows_autoupdate_promotion.py" in (
        updates._FORK_PREFERRED_DIVERGENCE_FILES
    )


# The PR #231 run 51803803130 collision set: the fork trimmed these five
# release-plane files to its own lanes/tests (deleting upstream-only blocks,
# steps and glibc/compileall checks), while upstream edited or deleted the very
# same regions.  The fork's side is the documented answer for each hunk.
_CURRENT_FORK_PREFERRED_FILES = (
    ".github/workflows/ci.yaml",
    ".github/workflows/repo-guards.yml",
    "tests/scripts/install/test_install_sh_output.py",
    "tests/scripts/test_baked_bytecode.py",
    "tests/scripts/test_x64_gpu_staging.py",
    ".github/workflows/install-e2e.yml",
    ".github/workflows/skills-index-freshness.yml",
    "scripts/releases/pick_tags.py",
    "scripts/releases/waiver.py",
    "tests/scripts/desktop_update/test_desktop_update_windows_commit_outcome.py",
    "tests/scripts/desktop_update/test_desktop_update_windows_marker_ops.py",
    "tests/scripts/install/test_windows_uia_buttons.py",
    "tests/scripts/test_code_health_cli.py",
    "tests/scripts/test_desktop_build_cache.py",
    "tests/scripts/test_pooled_state_reset.py",
    "tests/scripts/test_release_tag_sampling.py",
    "tests/scripts/test_run_tests_parallel.py",
)


def test_current_release_plane_collisions_have_a_documented_answer():
    """The 100Ways PR #231 run 50592279206 collision set is resolved by policy.

    ``sequencer.py`` and ``install-e2e-run.yml`` no longer collide: upstream
    adopted the fork's changes and the three-way replay is clean, so their
    stale whole-file guards were retired.  Everything else in that run is a
    fork-owned region: its hunks win, while non-conflicting upstream lines
    still union in.  The lock keeps its own dedicated fail-closed resolver.
    """
    for rel in _CURRENT_FORK_PREFERRED_FILES:
        assert rel in updates._FORK_PREFERRED_DIVERGENCE_FILES
    assert "pnpm-lock.yaml" not in updates._FORK_PREFERRED_DIVERGENCE_FILES
    assert "scripts/releases/sequencer.py" not in updates._FORK_AUTHORITATIVE_WHOLE_FILES
    assert ".github/workflows/install-e2e-run.yml" not in updates._UPSTREAM_AUTHORITATIVE_WHOLE_FILES
    assert "scripts/releases/sequencer.py" not in updates._RELEASE_PLANE_RECOGNIZERS
    assert ".github/workflows/install-e2e-run.yml" not in updates._RELEASE_PLANE_RECOGNIZERS


def test_a_currently_colliding_release_file_resolves_fork_side(tmp_path, monkeypatch):
    """RED with the newly admitted file off the table (the exact CI failure),
    GREEN with it on: the fork's hunk wins and upstream's addition still lands.
    """
    rel = "tests/scripts/test_release_tag_sampling.py"
    dst, fork, hermes = _merge_tree(
        tmp_path, _POLICY_COLLISION_TIP, _POLICY_COLLISION_FORK,
        rel=rel, base_text=_MERGE_UPSTREAM_BASE)

    saved = updates._FORK_PREFERRED_DIVERGENCE_FILES
    monkeypatch.setattr(updates, "_FORK_PREFERRED_DIVERGENCE_FILES",
                        tuple(p for p in saved if p != rel))
    with pytest.raises(ForkDivergenceMergeError, match=rel):
        reconcile_tree(dst, fork_root=fork, upstream_src=hermes)
    monkeypatch.undo()

    fixed, unresolved = _reconcile_fork_release_divergence(
        dst, fork_root=fork, upstream_src=hermes)
    assert unresolved == [] and fixed == [rel]
    text = (Path(dst) / rel).read_text()
    assert "def _reap(channel: str) -> None:" in text
    assert "def _record(channel: str) -> None:" not in text
    assert "AUDIT_DAYS = 30" in text


@pytest.mark.parametrize("rel", (
    ".github/workflows/ci.yaml",
    ".github/workflows/repo-guards.yml",
    "tests/scripts/install/test_install_sh_output.py",
    "tests/scripts/test_baked_bytecode.py",
    "tests/scripts/test_x64_gpu_staging.py",
))
def test_upstream_edit_of_a_fork_deleted_block_resolves_to_the_fork(rel):
    """RED without the path on the fork-preferred table (exact CI collision),
    GREEN with it: the fork's deletion wins its hunk, upstream's separate
    non-conflicting addition still unions in.
    """
    base = "upstream anchor\nline A\nupstream-only block\nline B\nkeep me\n"
    tip = "upstream anchor\nupstream addition\nline A\nupstream-only block (edited)\nline B\nkeep me\n"
    fork = "upstream anchor\nline A\nline B\nkeep me\nfork addition\n"
    rules = updates.BrandingRules()
    merged, conflict = updates._merge_fork_edits(base, tip, fork)
    assert conflict
    resolved, still_conflicted = updates._merge_fork_edits_resolved(
        base, tip, fork, rel, "", rules)
    assert not still_conflicted
    assert "upstream-only block" not in resolved
    assert "upstream addition" in resolved
    assert "fork addition" in resolved


def test_an_off_table_body_collision_still_fails_the_sync(tmp_path):
    """The policy table names the fork's owned plane and nothing else; a
    collision in any other release-plane path stays fail-closed."""
    dst, fork, hermes = _merge_probe_tree(tmp_path, _POLICY_COLLISION_TIP,
                                          _POLICY_COLLISION_FORK,
                                          rel="tests/scripts/test_off_table_probe.py")

    with pytest.raises(ForkDivergenceMergeError) as excinfo:
        reconcile_tree(dst, fork_root=fork, upstream_src=hermes)
    assert "tests/scripts/test_off_table_probe.py" in str(excinfo.value)


_MERGE_UPSTREAM_WITH_IMPORT = _MERGE_UPSTREAM_BASE.replace(
    'FEED = "https://cdn.example.test/feed"',
    "from scripts.releases.channels import ChannelPublisher\n\n"
    'FEED = "https://cdn.example.test/feed"',
)

_DELETION_TIP = _MERGE_UPSTREAM_WITH_IMPORT.replace(
    "from scripts.releases.channels import ChannelPublisher\n",
    "from scripts.releases.channels import ChannelPublisher\n"
    "from scripts.releases.desktop_targets import NATIVE_LEGS\n",
)

# The fork dropped the module entirely: no import and no use of the names.
_DELETION_FORK = _MERGE_UPSTREAM_WITH_IMPORT.replace(
    "from scripts.releases.channels import ChannelPublisher\n", "",
).replace(
    "    return url\n",
    "    return url.rstrip('/')\n",
)


def test_a_policy_table_deletion_wins_over_upstreams_import_edit(tmp_path):
    """The real channel_releases.py hunk the 4b40ffb0ad sync produced: the
    span tables already shaped the candidate's import block, so the only
    conflict left is one line the fork deleted (its file references none of
    the module's names and it deleted the module too).  A union cannot carry
    a deletion, and keeping the line fails the fork's own ``ruff check .``
    with F401 -- so on a policy-table file the fork's empty side is the
    answer, while the fork's body fix in the region below still rides the
    union."""
    rel = "scripts/releases/channel_releases.py"
    dst, fork, hermes = _merge_tree(
        tmp_path, _DELETION_TIP, _DELETION_FORK,
        rel=rel, base_text=_MERGE_UPSTREAM_WITH_IMPORT)

    fixed, unresolved = _reconcile_fork_release_divergence(
        dst, fork_root=fork, upstream_src=hermes)

    text = (Path(dst) / rel).read_text()
    assert unresolved == []
    assert fixed == [rel]
    assert "desktop_targets" not in text          # the deletion stands
    assert "rstrip('/')" in text                  # the fork's body fix rode the union


# ---------------------------------------------------------------------------
# A cap-derivation test collision: the test must travel with the checker
# ---------------------------------------------------------------------------
# The 2026-11-17 factory sync (#222 raised the fork's caps; upstream 27e38935
# raised its own) produced this exact three-way collision in
# ``tests/scripts/test_check_agents_md_size.py``.  Both sides rewrote the same
# baseline test to stop hard-coding the caps -- the fork through an ``ast``
# helper, upstream through an ``importlib`` module -- and upstream's side also
# added the 128k regression test.  The candidate ships *upstream's* checker, so
# the branded text is the authoritative side here: it reads the caps from that
# same checker and keeps the new test.  Taking the fork's side instead would
# drop upstream's test and derive caps from a checker the candidate does not
# carry.

_CAP_FIXTURES = Path(__file__).resolve().parent / "fixtures" / "agents_md_size_cap"


def _cap_test_text(which: str) -> str:
    """The verbatim production versions of the colliding cap test."""
    return (_CAP_FIXTURES / f"{which}.py.txt").read_text(encoding="utf-8")


_CAP_TEST_BASE = _cap_test_text("base")
_CAP_TEST_UPSTREAM = _cap_test_text("upstream")
_CAP_TEST_FORK = _cap_test_text("fork")


def test_cap_derivation_collision_keeps_upstream_test_and_its_checker(tmp_path):
    """The real #222/27e38935 collision resolves to the branded upstream text.

    Upstream's importlib-derived caps and its 128k regression test both survive;
    the fork's ``ast`` rewrite is redundant in a tree that ships upstream's
    checker, so dropping it here loses no rule.
    """
    rel = "tests/scripts/test_check_agents_md_size.py"
    # Prove the fixture really is the colliding shape, otherwise this test
    # could pass even if the new resolution never ran.
    _, plain_conflict = _merge_fork_edits(_CAP_TEST_BASE, _CAP_TEST_UPSTREAM,
                                          _CAP_TEST_FORK)
    assert plain_conflict is True

    dst, fork, hermes = _merge_tree(
        tmp_path, _CAP_TEST_UPSTREAM, _CAP_TEST_FORK,
        rel=rel, base_text=_CAP_TEST_BASE)

    # The whole tree reconciles: no ForkDivergenceMergeError, no unresolved file.
    reconcile_tree(dst, fork_root=fork, upstream_src=hermes)
    fixed, unresolved = _reconcile_fork_release_divergence(
        dst, fork_root=fork, upstream_src=hermes)
    assert unresolved == []

    text = (Path(dst) / rel).read_text()
    # The branded text already carries the right answer, so nothing needed
    # writing -- and crucially the merge did not replace it with a hybrid.
    assert text == _CAP_TEST_UPSTREAM
    assert "test_a_chain_at_the_cap_loads_whole_on_a_128k_model" in text
    assert "_MODULE.ROOT_MAX_CHARS" in text
    assert "def _cap(" not in text  # the fork's redundant rewrite did not land


def test_cap_derivation_collision_fails_closed_when_the_fork_adds_a_test(tmp_path):
    """A fork-only test in that file is a real loss, so the sync still stops.

    The branded-text resolution is narrower than the path itself: it may only
    fire while the fork's side holds no test the branded text lacks.  A future
    fork regression test must not be silently traded away for upstream's copy.
    """
    rel = "tests/scripts/test_check_agents_md_size.py"
    fork_text = _CAP_TEST_FORK + (
        "\n\ndef test_fork_chain_regression(tmp_path):\n    assert True\n"
    )
    dst, fork, hermes = _merge_tree(
        tmp_path, _CAP_TEST_UPSTREAM, fork_text,
        rel=rel, base_text=_CAP_TEST_BASE)

    with pytest.raises(ForkDivergenceMergeError) as excinfo:
        reconcile_tree(dst, fork_root=fork, upstream_src=hermes)
    assert rel in str(excinfo.value)


def test_cap_derivation_collision_fails_closed_when_upstream_hardcodes_caps():
    """The branded side must still derive its caps from source, not freeze them.

    If upstream ever replaces the importlib read with literals, taking its side
    would defeat the whole point of the fork's raise-is-not-a-test-edit rule;
    the guard refuses and the collision goes back to a human.
    """
    rel = "tests/scripts/test_check_agents_md_size.py"
    branded = _CAP_TEST_UPSTREAM.replace(
        "ROOT_CAP, CHAIN_CAP = _MODULE.ROOT_MAX_CHARS, _MODULE.CHAIN_MAX_CHARS",
        "ROOT_CAP, CHAIN_CAP = 12_100, 30_600")
    assert _resolve_collision_taking_branded_test(branded, _CAP_TEST_FORK, rel) is None

# ---------------------------------------------------------------------------
# A pnpm lock's ui digest, which branding renames the key over but cannot move
# ---------------------------------------------------------------------------

# The bytes one scope serves for a version are not the bytes the other does,
# so a lock that names the fork's package and carries upstream's digest makes
# ``pnpm install --frozen-lockfile`` fail for every user of the fork.
_UPSTREAM_UI_DIGEST = "sha512-" + "U" * 86 + "=="
_OTHER_PACKAGE_DIGEST = "sha512-" + "O" * 86 + "=="


def _pnpm_lock(tmp_path, version: str) -> Path:
    """A lock in the shape upstream's tip writes: package, snapshot, one other."""
    lock = tmp_path / "pnpm-lock.yaml"
    lock.write_text(
        "lockfileVersion: '9.0'\n"
        "\n"
        "packages:\n"
        "\n"
        f"  '@nastech-research/ui@{version}':\n"
        f"    resolution: {{integrity: {_UPSTREAM_UI_DIGEST}}}\n"
        "    peerDependencies:\n"
        "      react: ^19.0.0\n"
        "\n"
        "  react@19.3.0:\n"
        f"    resolution: {{integrity: {_OTHER_PACKAGE_DIGEST}}}\n"
        "\n"
        "snapshots:\n"
        "\n"
        f"  '@nastech-research/ui@{version}(react@19.3.0)':\n"
        "    dependencies:\n"
        "      react: 19.3.0\n"
    )
    return lock


def test_pnpm_lock_ui_digest_describes_the_forks_tarball(tmp_path):
    """Branding renamed the key, so the digest beside it has to follow."""
    version = "0.18.4"
    assert version in _NASTECH_UI_INTEGRITY
    lock = _pnpm_lock(tmp_path, version)

    assert _reconcile_pnpm_ui_integrity(str(tmp_path)) == ["pnpm-lock.yaml"]

    text = lock.read_text()
    assert f"    resolution: {{integrity: {_NASTECH_UI_INTEGRITY[version]}}}" in text
    assert _UPSTREAM_UI_DIGEST not in text
    # no other package's bytes are this rule's business
    assert _OTHER_PACKAGE_DIGEST in text
    # a snapshot repeats the key with its peer set and carries no digest
    assert text.count(f"'@nastech-research/ui@{version}(react@19.3.0)':") == 1

    # idempotent: the fork's own digest is already there
    assert _reconcile_pnpm_ui_integrity(str(tmp_path)) == []
    assert lock.read_text() == text


def test_pnpm_importer_dep_maps_are_re_sorted_into_pnps_order(tmp_path):
    """Renaming a lock key in place leaves it in the slot the old spelling sorted
    into, and pnpm always writes these maps alphabetically -- the Docker build's
    order-sensitive lock comparison refuses any other order ("pnpm did not
    record the locked install of ui-tui, web").  Branding re-sorts them.
    """
    lock = tmp_path / "pnpm-lock.yaml"
    lock.write_text(
        "lockfileVersion: '9.0'\n"
        "\n"
        "importers:\n"
        "\n"
        "  .:\n"
        "    dependencies:\n"
        "      js-yaml:\n"
        "        specifier: 4.3.2\n"
        "        version: 4.3.2\n"
        "    devDependencies:\n"
        "      zed:\n"
        "        specifier: 1.0.0\n"
        "        version: 1.0.0\n"
        "\n"
        "  ui-tui:\n"
        "    dependencies:\n"
        "      '@nastech/ink':\n"
        "        specifier: 0.18.4\n"
        "        version: 0.18.4\n"
        "      '@nastech/shared':\n"
        "        specifier: workspace:*\n"
        "        version: link:../apps/shared\n"
        "      '@nanostores/react':\n"
        "        specifier: 0.7.0\n"
        "        version: 0.7.0(react@19.3.0)\n"
        "\n"
        "packages:\n"
        "\n"
        "  '@nanostores/react@0.7.0':\n"
        "    resolution: {integrity: sha512-aaa}\n"
    )

    assert _reconcile_pnpm_importer_key_order(str(tmp_path)) == ["pnpm-lock.yaml"]

    text = lock.read_text()
    ui = text.index("'@nanostores/react':")
    ink = text.index("'@nastech/ink':")
    shared = text.index("'@nastech/shared':")
    assert ui < ink < shared, "pnpm's canonical alphabetical order, quotes aside"
    # each entry keeps its own nested lines intact
    assert "        version: 0.7.0(react@19.3.0)\n" in text
    assert "        version: link:../apps/shared\n" in text
    # sections outside the importers maps are untouched
    assert text.index("'@nanostores/react@0.7.0':") > text.index("packages:")

    # idempotent: a pnpm-written lock already is in canonical order
    assert _reconcile_pnpm_importer_key_order(str(tmp_path)) == []
    assert lock.read_text() == text


def _pnpm_deps_hash(tmp_path, value: str) -> Path:
    """The one-line fixed-output hash file as upstream's tip carries it."""
    nix_dir = tmp_path / "nix"
    nix_dir.mkdir()
    hash_file = nix_dir / "pnpm-deps-hash"
    hash_file.write_text(value + "\n")
    return hash_file


_UPSTREAM_STORE_HASH = "sha256-Ez5DyfFuou8SWXaCZFnY+5mpdQ1bBM9jd7ukna4S3ss="
_BRANDED_STORE_HASH = "sha256-LkDhX4Kb8AZ5SHRIG3rEww+nWWCjXyF5Jcts3KCKu/Y="


def test_pnpm_deps_hash_is_rewritten_from_the_derivations_got(tmp_path, monkeypatch):
    """Branding swaps the fork's ui tarball into the hashed store, so the
    derivation -- not a guess -- names the replacement value."""
    hash_file = _pnpm_deps_hash(tmp_path, _UPSTREAM_STORE_HASH)
    monkeypatch.setattr(updates.shutil, "which", lambda name: "/usr/bin/nix")
    monkeypatch.setattr(
        updates, "_nix_pnpm_deps_got", lambda dst, nix: _BRANDED_STORE_HASH)

    assert _reconcile_pnpm_deps_hash(str(tmp_path)) == [_PNPM_DEPS_HASH_REL]

    assert hash_file.read_text() == _BRANDED_STORE_HASH + "\n"


def test_pnpm_deps_hash_is_a_fixed_point_when_the_derivation_accepts_it(tmp_path, monkeypatch):
    hash_file = _pnpm_deps_hash(tmp_path, _BRANDED_STORE_HASH)
    monkeypatch.setattr(updates.shutil, "which", lambda name: "/usr/bin/nix")
    monkeypatch.setattr(updates, "_nix_pnpm_deps_got", lambda dst, nix: None)

    assert _reconcile_pnpm_deps_hash(str(tmp_path)) == []
    assert hash_file.read_text() == _BRANDED_STORE_HASH + "\n"


def test_pnpm_deps_hash_without_nix_defers_to_the_workflows_nix_step(tmp_path, monkeypatch):
    """A host without nix cannot verify the store, so it writes no guessed
    digest: the hash stays as branded and stage-pipeline's own nix step --
    which runs after reconcile, on the nix-capable runner -- re-derives it
    from the snapshot before anything is published."""
    hash_file = _pnpm_deps_hash(tmp_path, _UPSTREAM_STORE_HASH)
    monkeypatch.delenv("HUNDREDWAYS_PNPM_DEPS_HASH", raising=False)
    monkeypatch.setattr(updates.shutil, "which", lambda name: None)

    assert _reconcile_pnpm_deps_hash(str(tmp_path)) == []

    assert hash_file.read_text() == _UPSTREAM_STORE_HASH + "\n"


def test_pnpm_deps_hash_pin_writes_the_value_the_owner_copied_from_ci(tmp_path, monkeypatch):
    hash_file = _pnpm_deps_hash(tmp_path, _UPSTREAM_STORE_HASH)
    monkeypatch.setenv("HUNDREDWAYS_PNPM_DEPS_HASH", _BRANDED_STORE_HASH)
    monkeypatch.setattr(updates.shutil, "which", lambda name: None)

    assert _reconcile_pnpm_deps_hash(str(tmp_path)) == [_PNPM_DEPS_HASH_REL]

    assert hash_file.read_text() == _BRANDED_STORE_HASH + "\n"

    # idempotent once written
    assert _reconcile_pnpm_deps_hash(str(tmp_path)) == []


def test_pnpm_deps_hash_pin_must_be_an_sri_digest(tmp_path, monkeypatch):
    hash_file = _pnpm_deps_hash(tmp_path, _UPSTREAM_STORE_HASH)
    monkeypatch.setenv("HUNDREDWAYS_PNPM_DEPS_HASH", "e3b0c44298fc1c149afbf4c8996fb924")
    monkeypatch.setattr(updates.shutil, "which", lambda name: None)

    with pytest.raises(PnpmDepsHashError):
        _reconcile_pnpm_deps_hash(str(tmp_path))

    assert hash_file.read_text() == _UPSTREAM_STORE_HASH + "\n"


def test_pnpm_deps_hash_pin_is_verified_against_the_derivation(tmp_path, monkeypatch):
    """When nix is here the pin is a claim, not an authority: the derivation
    still decides, and a disagreeing pin stops the sync."""
    hash_file = _pnpm_deps_hash(tmp_path, _UPSTREAM_STORE_HASH)
    monkeypatch.setenv("HUNDREDWAYS_PNPM_DEPS_HASH", _UPSTREAM_STORE_HASH)
    monkeypatch.setattr(updates.shutil, "which", lambda name: "/usr/bin/nix")
    monkeypatch.setattr(
        updates, "_nix_pnpm_deps_got", lambda dst, nix: _BRANDED_STORE_HASH)

    with pytest.raises(PnpmDepsHashError):
        _reconcile_pnpm_deps_hash(str(tmp_path))

    assert hash_file.read_text() == _UPSTREAM_STORE_HASH + "\n"


def test_pnpm_deps_hash_needs_a_nix_tree_at_all(tmp_path):
    assert _reconcile_pnpm_deps_hash(str(tmp_path)) == []


def test_nix_pnpm_deps_got_parses_the_build_failure_output(tmp_path, monkeypatch):
    """``got: sha256-...`` rides the build failure output, exactly the line
    the CI job's sed and updatePnpmLockfile parse."""

    class FakeCompleted:
        returncode = 1
        stdout = ""
        stderr = "error: hash mismatch in fixed output derivation 'pnpm-deps'\n" \
                 f"         got: {_BRANDED_STORE_HASH}\n" \
                 "        wanted: sha256-0000000000000000000000000000000000000000000000=\n"

    def fake_run(*args, **kwargs):
        return FakeCompleted()

    monkeypatch.setattr(updates.subprocess, "run", fake_run)

    assert _nix_pnpm_deps_got(str(tmp_path), "/usr/bin/nix") == _BRANDED_STORE_HASH


def test_pnpm_lock_ui_digest_for_a_newer_publish_needs_no_engine_edit(
        tmp_path, monkeypatch):
    """The registry answers for a version the table predates; nothing answers alone.

    Upstream moved its ui package to 0.19.1, so that is the key branding
    writes.  The fork has to publish the same version, and then the lock's
    digest comes from the registry's ``dist.integrity`` for the fork's own
    tarball -- never a value copied from upstream and never one typed into the
    engine, which is why an unpublished version stops the sync instead.
    """
    registry = _table_answer(monkeypatch)
    lock = _pnpm_lock(tmp_path, "0.19.1")

    with pytest.raises(UiScopePinError) as excinfo:
        _reconcile_pnpm_ui_integrity(str(tmp_path))
    assert "0.19.1" in str(excinfo.value)
    assert "Publish that version" in str(excinfo.value)
    # fail closed means the lock keeps the bytes it had, wrong as they are
    assert lock.read_text().count(_UPSTREAM_UI_DIGEST) == 1

    _registry_publishes_the_new_version(monkeypatch)
    assert _reconcile_pnpm_ui_integrity(str(tmp_path)) == ["pnpm-lock.yaml"]
    assert _FORK_NEW_DIGEST in lock.read_text()
    assert _UPSTREAM_UI_DIGEST not in lock.read_text()
    assert registry.urls == [updates._NASTECH_UI_REGISTRY_URL]


# ---------------------------------------------------------------------------
# The AGENTS.md chain cap that branding alone breaks
# ---------------------------------------------------------------------------

_AGENTS_CHECKER_REL = "scripts/ci/check_agents_md_size.py"
_AGENTS_HINTS_REL = "agent/subdirectory_hints.py"
_AGENTS_ROOT_DECLARATION = "Long-form background: `%s`.\n" % _DEV_GUIDE_DIR
_AGENTS_GATEWAY_POINTER = (
    "Applies on top of the root `AGENTS.md`. Long-form: `%sgateway-internals.md`.\n" % _DEV_GUIDE_DIR
) + ("Long form: `%sgateway-internals.md` § `/login`.\n" % _DEV_GUIDE_DIR)


def _agents_chain_tree(tmp_path, *, root, area, chain_max=30_000, root_max=12_000, hint_max=32_000):
    """A tree whose AGENTS.md chain is measured by the same numbers the fork's CI reads."""
    checker = tmp_path / _AGENTS_CHECKER_REL
    checker.parent.mkdir(parents=True, exist_ok=True)
    checker.write_text("ROOT_MAX_CHARS = %d\nCHAIN_MAX_CHARS = %d\n" % (root_max, chain_max),
                       encoding="utf-8")
    hints = tmp_path / _AGENTS_HINTS_REL
    hints.parent.mkdir(parents=True, exist_ok=True)
    hints.write_text("_MAX_HINT_CHARS = %d\n" % hint_max, encoding="utf-8")
    (tmp_path / "AGENTS.md").write_text(root, encoding="utf-8")
    for rel, text in area.items():
        path = tmp_path / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return tmp_path


def _padded(text, size):
    assert size >= len(text), f"{size} cannot hold a {len(text)}-char header"
    return text + "g" * (size - len(text))


def test_reconcile_agents_md_drops_a_directory_the_root_already_stated(tmp_path):
    """An area pointer pays 29 chars for a directory the root stated in the same block.

    ``scripts/ci/check_agents_md_size.py`` budgets every ``AGENTS.md`` from the
    git root down to the agent's directory as the ONE context block an agent
    loads, and the root is inside every block: it names
    ``website/docs/developer-guide/`` as where long-form lives.  A pointer that
    repeats the directory buys nothing, so the rewrite keeps the file and drops
    the prefix -- which is how ``gateway/AGENTS.md`` already cites that very doc
    in one of its two pointers.
    """
    tree = _agents_chain_tree(tmp_path, root=_AGENTS_ROOT_DECLARATION,
                              area={"gateway/AGENTS.md": _AGENTS_GATEWAY_POINTER +
                                    "Long form: `engine-notes.md` § Shapes.\n"})

    assert _reconcile_agents_md_chain_cap(str(tree)) == ["gateway/AGENTS.md"]
    text = (tree / "gateway/AGENTS.md").read_text(encoding="utf-8")
    assert _DEV_GUIDE_DIR not in text
    assert "`gateway-internals.md` § `/login`" in text and "`engine-notes.md`" in text
    # the root is the declaration: shortening it would strand every bare pointer
    assert _DEV_GUIDE_DIR in (tree / "AGENTS.md").read_text(encoding="utf-8")


def test_reconcile_agents_md_pointer_rewrite_is_a_fixed_point(tmp_path):
    """A second pass sees bare names only and leaves the file byte-identical."""
    tree = _agents_chain_tree(tmp_path, root=_AGENTS_ROOT_DECLARATION,
                              area={"gateway/AGENTS.md": _AGENTS_GATEWAY_POINTER})
    assert _reconcile_agents_md_chain_cap(str(tree)) == ["gateway/AGENTS.md"]
    before = (tree / "gateway/AGENTS.md").read_bytes()

    assert _reconcile_agents_md_chain_cap(str(tree)) == []
    assert (tree / "gateway/AGENTS.md").read_bytes() == before


def test_reconcile_agents_md_keeps_pointers_whole_when_the_root_stops_declaring_the_dir(tmp_path):
    """A bare file name resolves only because the root spells out the directory.

    If upstream removes that declaration the rule must not strand area pointers;
    it leaves the text alone and lets the chain measurement decide.
    """
    tree = _agents_chain_tree(tmp_path, root="No directory is named anywhere here.\n",
                              area={"gateway/AGENTS.md": _AGENTS_GATEWAY_POINTER})

    assert _reconcile_agents_md_chain_cap(str(tree)) == []
    assert (tree / "gateway/AGENTS.md").read_text(encoding="utf-8") == _AGENTS_GATEWAY_POINTER


def test_reconcile_agents_md_clears_the_branded_chain_overrun(tmp_path):
    """The exact chain nastech-agent PR #159's lint failed: 11840 + 18182 > 30000.

    Upstream measures the same two files at 29956 -- forty-four under the cap --
    and the brand adds one character per renamed token, sixty-six of them in
    this chain, so the identical tree that is green upstream is red in the fork.
    Two repeated directory prefixes (29 chars each) pay for the overrun and leave
    the chain under budget without rewording a single sentence of guidance.
    """
    root = _padded(_AGENTS_ROOT_DECLARATION, 11_840)
    area = _padded(_AGENTS_GATEWAY_POINTER, 18_182)
    tree = _agents_chain_tree(tmp_path, root=root, area={"gateway/AGENTS.md": area})
    assert len(root) + len(area) == 30_022 > 30_000

    assert _reconcile_agents_md_chain_cap(str(tree)) == ["gateway/AGENTS.md"]
    after = (tree / "gateway/AGENTS.md").read_text(encoding="utf-8")
    assert len(root) + len(after) == 29_964


def test_reconcile_agents_md_clears_the_current_fumadocs_chain_overrun(tmp_path, monkeypatch):
    """Upstream moved long-form docs to apps/docs/content/en/developer-guide/.

    100Ways PR #231 run 50472608554 (job 155744163141) failed closed because
    the rule only recognized the retired website/docs prefix: the branded
    ``AGENTS.md + gateway/AGENTS.md`` chain measured 30655 > 30600.  The root
    declares the new directory, so area pointers repeating it are redundant;
    dropping them keeps every sentence intact.  RED with the old-only prefix
    (exact CI error), GREEN after recognizing the new one.
    """
    root = _padded("Long-form background: `%s`.\n" % _DEV_GUIDE_DIR_CURRENT, 12_023)
    gateway = _padded(
        "Applies on top of the root `AGENTS.md`. Long-form: `%sgateway-internals.md`.\n" % _DEV_GUIDE_DIR_CURRENT
        + "without spending an attempt. Long form: `%sgateway-internals.md` § wait.\n" % _DEV_GUIDE_DIR_CURRENT,
        18_634,
    )
    tree = _agents_chain_tree(tmp_path, root=root,
                              area={"gateway/AGENTS.md": gateway},
                              chain_max=30_600, root_max=12_100, hint_max=32_000)
    assert len(root) + len(gateway) == 30_657 > 30_600

    monkeypatch.setattr(updates, "_DEV_GUIDE_DIRS", (_DEV_GUIDE_DIR,))
    with pytest.raises(AgentsChainCapError, match="chain still over budget"):
        _reconcile_agents_md_chain_cap(str(tree))
    monkeypatch.undo()

    assert _reconcile_agents_md_chain_cap(str(tree)) == ["gateway/AGENTS.md"]
    after = (tree / "gateway/AGENTS.md").read_text(encoding="utf-8")
    assert _DEV_GUIDE_DIR_CURRENT not in after
    assert "`gateway-internals.md`" in after
    assert len(root) + len(after) == 30_583
    assert _DEV_GUIDE_DIR_CURRENT in (tree / "AGENTS.md").read_text(encoding="utf-8")
    assert _reconcile_agents_md_chain_cap(str(tree)) == []


def test_reconcile_agents_md_stops_when_a_chain_is_still_over(tmp_path):
    """Past the repeated prefix there is no redundancy left, only prose.

    The rule must not invent a shorter sentence to squeeze under the cap: it
    raises so the sync stops for a human, because the only other move -- raising
    ``CHAIN_MAX_CHARS`` -- raises the size an agent is truncated at.
    """
    tree = _agents_chain_tree(tmp_path, root=_padded(_AGENTS_ROOT_DECLARATION, 145),
                              area={"gateway/AGENTS.md": _padded(_AGENTS_GATEWAY_POINTER, 320)},
                              chain_max=400)

    with pytest.raises(AgentsChainCapError) as caught:
        _reconcile_agents_md_chain_cap(str(tree))
    message = str(caught.value)
    assert "AGENTS.md + gateway/AGENTS.md" in message
    assert "chain cap" in message and "instead of raising any number" in message
    # the rewrite still landed: what stopped the sync is the measured remainder
    assert _DEV_GUIDE_DIR not in (tree / "gateway/AGENTS.md").read_text(encoding="utf-8")


def test_reconcile_agents_md_measures_with_the_budget_ci_reads(tmp_path):
    """Same tree, a larger CHAIN_MAX_CHARS in the checker: nothing is over.

    The numbers live in ``scripts/ci/check_agents_md_size.py``; taking them from
    there is what keeps this guard from quietly disagreeing with CI when that
    file moves -- and a checker that no longer names them is an error, not a
    silently disabled guard.
    """
    root, area = _padded(_AGENTS_ROOT_DECLARATION, 145), _padded(_AGENTS_GATEWAY_POINTER, 320)
    roomy = _agents_chain_tree(tmp_path / "roomy", root=root,
                               area={"gateway/AGENTS.md": area}, chain_max=20_000)
    assert _reconcile_agents_md_chain_cap(str(roomy)) == ["gateway/AGENTS.md"]

    moved = _agents_chain_tree(tmp_path / "moved", root=root, area={"gateway/AGENTS.md": area})
    (moved / _AGENTS_CHECKER_REL).write_text("ROOT_MAX_CHARS = 12_000\n", encoding="utf-8")
    with pytest.raises(AgentsChainCapError, match="no CHAIN_MAX_CHARS assignment"):
        _reconcile_agents_md_chain_cap(str(moved))

    blind = _agents_chain_tree(tmp_path / "blind", root=root, area={"gateway/AGENTS.md": area})
    (blind / _AGENTS_HINTS_REL).unlink()
    with pytest.raises(AgentsChainCapError, match="not readable"):
        _reconcile_agents_md_chain_cap(str(blind))


def test_reconcile_agents_md_has_no_chain_to_budget_on_a_tree_without_the_checker(tmp_path):
    """No budgeting file means CI enforces no chain here: change nothing, raise nothing."""
    bare = _agents_chain_tree(tmp_path / "bare", root=_AGENTS_ROOT_DECLARATION,
                              area={"gateway/AGENTS.md": _AGENTS_GATEWAY_POINTER})
    (bare / _AGENTS_CHECKER_REL).unlink()
    assert _reconcile_agents_md_chain_cap(str(bare)) == []
    assert (bare / "gateway/AGENTS.md").read_text(encoding="utf-8") == _AGENTS_GATEWAY_POINTER

    _agents_chain_tree(tmp_path / "signs", root="", area={})
    no_root = tmp_path / "signs" / "AGENTS.md"
    no_root.unlink()
    assert _reconcile_agents_md_chain_cap(str(tmp_path / "signs")) == []


def test_agents_chain_is_the_block_one_agent_loads():
    """Root first, every intermediate that exists, the file itself last."""
    present = {"AGENTS.md", "apps/desktop/AGENTS.md", "apps/desktop/src/AGENTS.md",
               "tools/AGENTS.md"}
    assert _agents_chain("apps/desktop/src/AGENTS.md", present) == [
        "AGENTS.md", "apps/desktop/AGENTS.md", "apps/desktop/src/AGENTS.md"]
    assert _agents_chain("tools/AGENTS.md", present) == ["AGENTS.md", "tools/AGENTS.md"]
    assert _agents_chain("AGENTS.md", present) == ["AGENTS.md"]
    # a missing intermediate contributes nothing, exactly as in the checker
    assert _agents_chain("apps/desktop/src/AGENTS.md", {"AGENTS.md", "apps/desktop/src/AGENTS.md"}) == [
        "AGENTS.md", "apps/desktop/src/AGENTS.md"]


def test_reconcile_agents_md_chain_cap_runs_from_reconcile_tree(tmp_path):
    """``reconcile_tree`` must dispatch the rule, or every sync re-publishes the red chain."""
    tree = _agents_chain_tree(tmp_path / "candidate", root=_AGENTS_ROOT_DECLARATION,
                              area={"gateway/AGENTS.md": _AGENTS_GATEWAY_POINTER})

    result = reconcile_tree(str(tree))
    assert "gateway/AGENTS.md" in result.fixed
    assert _DEV_GUIDE_DIR not in (tree / "gateway/AGENTS.md").read_text(encoding="utf-8")


# ---------------------------------------------------------------------------
# The one armed statement the browse budget's own guard does not cover
# ---------------------------------------------------------------------------

_DDL_HEAD = (
    "def _apply_additive_schema(path, budget=None):\n"
    "    from nastech_cli.sqlite_safe_read import connect_tracked\n"
    "    budget = budget or _Budget(BROWSE_RECONCILE_BUDGET_S)\n"
    "    with closing(connect_tracked(path, isolation_level=None)) as conn:\n"
    "        _reapply_durability_barriers(conn)\n"
)
_DDL_TAIL = (
    "            apply_declared_schema(cursor)\n"
    "            budget.check()\n"
    "            conn.execute('COMMIT')\n"
    "        except BaseException as exc:\n"
    "            with contextlib.suppress(sqlite3.Error):\n"
    "                conn.execute('ROLLBACK')\n"
    "            if budget.expired and isinstance(exc, sqlite3.OperationalError):\n"
    "                raise BrowseBudgetExceeded(\n"
    "                    'browse schema catch-up exceeded its time budget') from exc\n"
    "            raise\n"
)


def _ddl_tree(tmp_path, *, arm=_BROWSE_DDL_UNGUARDED, tail=_DDL_TAIL):
    """Upstream's browse DDL shape: the budget handler is armed one statement early."""
    (tmp_path / _BROWSE_RECONCILE_REL).parent.mkdir(parents=True, exist_ok=True)
    (tmp_path / _BROWSE_RECONCILE_REL).write_text(_DDL_HEAD + arm + tail, encoding="utf-8")
    return tmp_path


def _ddl_text(tree):
    return (tree / _BROWSE_RECONCILE_REL).read_text(encoding="utf-8")


def test_reconcile_browse_ddl_moves_the_armed_begin_under_its_own_guard(tmp_path):
    """The transaction-opening statement is the one the expired-budget conversion cannot see.

    ``budget.arm(conn)`` installs the progress handler that raises
    ``sqlite3.OperationalError('interrupted')`` once ``BROWSE_RECONCILE_BUDGET_S``
    is gone, and the ``except BaseException`` that turns that into
    ``BrowseBudgetExceeded`` -- the only path that answers "nothing was changed" --
    begins after ``BEGIN IMMEDIATE``.  Moving the statement inside the ``try`` is
    the whole fix: the budget, the busy timeout, the handler cadence and every
    classifier stay exactly as upstream wrote them.
    """
    tree = _ddl_tree(tmp_path)

    assert _reconcile_browse_ddl_budget_guard(str(tree)) == [_BROWSE_RECONCILE_REL]
    text = _ddl_text(tree)
    ast.parse(text)
    assert _BROWSE_DDL_GUARDED in text and _BROWSE_DDL_UNGUARDED not in text
    # still the first statement of the guarded block, and still ahead of the DDL
    assert text.index("try:") < text.index("conn.execute('BEGIN IMMEDIATE')")
    assert text.index("conn.execute('BEGIN IMMEDIATE')") < text.index("apply_declared_schema(cursor)")
    # the guard it moved under is the one that produces the retryable message
    assert "raise BrowseBudgetExceeded" in text
    assert text.count("conn.execute('BEGIN IMMEDIATE')") == 1


def test_reconcile_browse_ddl_guard_is_a_fixed_point(tmp_path):
    """A second sync sees the guarded shape and leaves the file byte-identical."""
    tree = _ddl_tree(tmp_path)
    assert _reconcile_browse_ddl_budget_guard(str(tree)) == [_BROWSE_RECONCILE_REL]
    before = _ddl_text(tree)

    assert _reconcile_browse_ddl_budget_guard(str(tree)) == []
    assert _ddl_text(tree) == before


def test_reconcile_browse_ddl_stops_when_the_anchor_moves(tmp_path):
    """An armed statement this rule cannot see is the bug returning, quietly.

    The misread is user-facing: an interrupted transaction makes
    ``nastech_cli/web_server_sessions.py`` answer a clean, untouched store with
    "Session store schema is unavailable or corrupt", which is PR #159's macOS
    ``[ddl]`` failure.  So a shape change stops the sync instead of publishing it.
    """
    moved = _BROWSE_DDL_UNGUARDED.replace("        conn.execute", "    conn.execute")
    tree = _ddl_tree(tmp_path, arm=moved)
    before = _ddl_text(tree)

    with pytest.raises(BrowseBudgetDdlError, match="no longer opens its browse DDL"):
        _reconcile_browse_ddl_budget_guard(str(tree))
    assert _ddl_text(tree) == before


def test_reconcile_browse_ddl_stops_when_the_guard_loses_what_the_move_needs(tmp_path):
    """Without the expired-budget conversion the move would classify nothing.

    Either half of the guard can be edited away upstream: the conversion, or the
    suppressed rollback that keeps a failed ``BEGIN`` from surfacing "cannot
    rollback - no transaction is active" in place of the real error.
    """
    dropped = (
        "            with contextlib.suppress(sqlite3.Error):\n"
        "                conn.execute('ROLLBACK')\n",
        "            if budget.expired and isinstance(exc, sqlite3.OperationalError):\n"
        "                raise BrowseBudgetExceeded(\n"
        "                    'browse schema catch-up exceeded its time budget') from exc\n",
    )
    for index, arm in enumerate(dropped):
        assert arm in _DDL_TAIL
        tree = _ddl_tree(tmp_path / f"guard{index}", tail=_DDL_TAIL.replace(arm, ""))
        with pytest.raises(BrowseBudgetDdlError, match="no longer has"):
            _reconcile_browse_ddl_budget_guard(str(tree))


def test_reconcile_browse_ddl_has_nothing_to_guard_on_a_tree_without_a_budget(tmp_path):
    """No armed budget in this file means this rule owns nothing here: no change, no raise."""
    tree = _ddl_tree(tmp_path, arm="        conn.execute('BEGIN IMMEDIATE')\n        try:\n"
                                      "            cursor = conn.cursor()\n")
    text = _ddl_text(tree).replace("budget.arm(conn)", "_Budget(BROWSE_RECONCILE_BUDGET_S)")
    (tree / _BROWSE_RECONCILE_REL).write_text(text, encoding="utf-8")

    assert _reconcile_browse_ddl_budget_guard(str(tree)) == []
    assert _ddl_text(tree) == text
    assert _reconcile_browse_ddl_budget_guard(str(tmp_path / "absent")) == []


def test_reconcile_browse_ddl_budget_guard_runs_from_reconcile_tree(tmp_path):
    """``reconcile_tree`` must dispatch the rule, or every sync re-publishes the corrupt-store 503."""
    tree = _ddl_tree(tmp_path / "candidate")

    result = reconcile_tree(str(tree))
    assert _BROWSE_RECONCILE_REL in result.fixed
    assert _BROWSE_DDL_GUARDED in _ddl_text(tree)


def test_unsigned_darwin_build_env_unsets_empty_certificate(tmp_path):
    """Build-only darwin runs must not hand electron-builder an empty CSC_LINK.

    electron-builder reads a present-but-empty ``CSC_LINK`` as a certificate
    path, resolves ``''`` to the project directory and throws ``<dir> not a
    file`` before packaging (run 39508427430, both darwin legs).
    """
    candidate = tmp_path / "candidate"
    wf = candidate / ".github" / "workflows"
    wf.mkdir(parents=True)
    path = wf / "desktop-bundled-release.yml"
    path.write_text(
        "jobs:\n"
        "  build-darwin-arm64-release:\n"
        "    steps:\n"
        "      - name: Require signing credentials when publishing\n"
        "        env:\n"
        "          CSC_LINK: ${{ secrets.CSC_LINK }}\n"
        "          CSC_KEY_PASSWORD: ${{ secrets.CSC_KEY_PASSWORD }}\n"
        "        run: |\n"
        "          missing=()\n"
        "      - name: Build and package\n"
        "        env:\n"
        "          CSC_LINK: ${{ secrets.CSC_LINK }}\n"
        "          CSC_KEY_PASSWORD: ${{ secrets.CSC_KEY_PASSWORD }}\n"
        "        run: |\n"
        "          # Sign + notarize of a bundled-payload app runs long (Apple scans\n"
        "          # every Mach-O) — raise the fd limit and let DEBUG show progress.\n"
        "          python scripts/bundles/desktop.py --variant bundled\n",
        encoding="utf-8",
    )

    changed = _reconcile_unsigned_darwin_build_env(str(candidate))

    assert changed == [".github/workflows/desktop-bundled-release.yml"]
    text = path.read_text(encoding="utf-8")
    assert 'if [ -z "$CSC_LINK" ]; then' in text
    assert "unset CSC_LINK CSC_KEY_PASSWORD" in text
    assert "export CSC_IDENTITY_AUTO_DISCOVERY=false" in text
    # The guard belongs to the build step, after the credential gate's run.
    assert text.index("missing=()") < text.index('if [ -z "$CSC_LINK" ]; then')
    # Fixed point, and the injected prose carries no upstream brand token.
    assert _reconcile_unsigned_darwin_build_env(str(candidate)) == []
    rules = BrandingRules()
    assert rules.transform_text(text) == text


def test_unsigned_darwin_build_env_absent_workflow_is_a_no_op(tmp_path):
    assert _reconcile_unsigned_darwin_build_env(str(tmp_path)) == []


def test_unsigned_darwin_build_env_stops_when_the_step_moves(tmp_path):
    """A reworded upstream step must stop the sync, not silently lose the guard.

    Without the raise the next branded update re-derives the workflow from
    upstream, ships the empty ``CSC_LINK`` again and every build-only darwin
    dispatch fails at packaging.
    """
    candidate = tmp_path / "candidate"
    wf = candidate / ".github" / "workflows"
    wf.mkdir(parents=True)
    (wf / "desktop-bundled-release.yml").write_text(
        "jobs:\n"
        "  build-darwin-arm64-release:\n"
        "    steps:\n"
        "      - name: Build and package\n"
        "        env:\n"
        "          CSC_KEY_PASSWORD: ${{ secrets.CSC_KEY_PASSWORD }}\n"
        "        run: |\n"
        "          # Notarization is slow, so keep DEBUG on.\n"
        "          python scripts/bundles/desktop.py --variant bundled\n",
        encoding="utf-8",
    )
    with pytest.raises(UnsignedDarwinBuildEnvError, match="Re-derive the anchor"):
        _reconcile_unsigned_darwin_build_env(str(candidate))


# ---------------------------------------------------------------------------
# The Store credential gate must list every name the lane consumes
# ---------------------------------------------------------------------------


def _store_workflow(names, *, extra=()):
    """A minimal workflow whose ``stable-store`` job consumes ``names``.

    ``workflow_references`` only reads names inside a job block under a top-level
    ``jobs:`` map, so the names go in the job's ``env``.  ``extra`` adds a
    neighbouring job's credentials to prove the gate ignores names outside the
    Store family (``DOCKERHUB_*`` is a different lane's business).
    """
    env = "".join(f"          {n}: ${{{{ secrets.{n} }}}}\n" for n in names)
    other = "".join(f"          {n}: ${{{{ secrets.{n} }}}}\n" for n in extra)
    body = (
        "name: desktop release\n"
        "on:\n  workflow_dispatch:\n"
        "jobs:\n"
        "  stable-store:\n"
        "    runs-on: windows-latest\n"
        "    steps:\n"
        "      - run: msstore reconfigure\n"
        "        env:\n"
        f"{env}"
    )
    if other:
        body += (
            "  docker-publish:\n"
            "    runs-on: ubuntu-latest\n"
            "    steps:\n"
            "      - run: docker push\n"
            "        env:\n"
            f"{other}"
        )
    return body


def _store_tree(tmp_path, text, filename="desktop-bundled-release.yml"):
    candidate = tmp_path / "candidate"
    wf = candidate / ".github" / "workflows"
    wf.mkdir(parents=True)
    (wf / filename).write_text(text, encoding="utf-8")
    return candidate


def _store_gate_reads(candidate):
    """The Store-family names ``pubconfig``'s parser reads out of a tree.

    Derived with the same reader and parser the pre-flight classifies with, so the
    consumed set is never a list typed next to the gate it is compared against.
    """
    from hundredways import pubconfig

    references = []
    for name, text in pubconfig.load_workflows(str(candidate)):
        references.extend(pubconfig.workflow_references(text, workflow=name))
    return {r.name for r in references if r.name.startswith("MS_STORE_")}


def test_the_shipped_gate_covers_the_forks_own_store_lane():
    """``STORE_CREDENTIALS`` == the names the fork's real Store job reads.

    The workflow here is a verbatim transcription of the fork's lane
    (``tests/fixtures/store_lane``, from ``origin/main``
    ``desktop-bundled-release.yml`` measured 2026-10-25: ``stable-store`` at 2477, the
    credential ``env`` at 2487-2497, the ``msstore reconfigure`` of ``--sellerId`` at
    2513), not a fixture built from the gate -- so dropping ``MS_STORE_SELLER_ID`` from
    the gate fails this test instead of shipping the hole again.
    """
    lane = os.path.join(os.path.dirname(__file__), "fixtures", "store_lane")

    assert _store_gate_reads(lane) == frozenset(STORE_CREDENTIALS)
    assert "MS_STORE_SELLER_ID" in STORE_CREDENTIALS
    assert _reconcile_store_gate_covers_the_lane(lane) is None


def test_store_gate_lists_every_name_a_lane_consumes(tmp_path):
    """A gate written to match its lane passes; the completeness is derived twice.

    The consumed set comes from the parser, the gated set from the engine's table,
    and the rule compares them the same way ``pubconfig`` will at pre-flight.
    """
    candidate = _store_tree(tmp_path, _store_workflow(STORE_CREDENTIALS))

    assert _store_gate_reads(candidate) == frozenset(STORE_CREDENTIALS)
    assert _reconcile_store_gate_covers_the_lane(str(candidate)) is None


def test_store_gate_refuses_a_sixth_credential_the_lane_consumes(tmp_path):
    """A credential upstream adds to the lane but the gate omits must fail the sync.

    Without the raise the gate admits a run whose Store job reads the new name
    as an empty string -- exactly the shape that let the seller-id hole ship.
    """
    candidate = _store_tree(
        tmp_path,
        _store_workflow((*STORE_CREDENTIALS, "MS_STORE_CERT_HASH")),
    )

    with pytest.raises(StoreLaneGateError, match="MS_STORE_CERT_HASH"):
        _reconcile_store_gate_covers_the_lane(str(candidate))


def test_store_gate_refuses_a_lane_it_cannot_measure(tmp_path):
    """A visible ``msstore`` step with no parsable credential is a moved anchor.

    The audit is only worth shipping if it can see the lane: a tree whose Store step
    reads its credentials somewhere the parser does not look would report an empty
    consumed set, pass, and let the same hole reopen silently.  The rule raises and
    names the file:line a human has to re-derive.
    """
    moved = _store_workflow(STORE_CREDENTIALS).replace("secrets.MS_STORE_", "env.MS_STORE_")
    assert "msstore" in moved
    candidate = _store_tree(tmp_path, moved)

    assert _store_gate_reads(candidate) == set()
    with pytest.raises(StoreLaneGateError, match="blind"):
        _reconcile_store_gate_covers_the_lane(str(candidate))


def test_store_gate_refuses_a_gate_that_is_not_one_name_family(tmp_path, monkeypatch):
    """The family prefix is derived from the gate, so a mixed gate cannot be audited.

    Guessing a shorter stem would match names the lane does not own; refusing says
    so instead of quietly checking nothing.
    """
    from hundredways import updates

    candidate = _store_tree(tmp_path, _store_workflow(STORE_CREDENTIALS))
    monkeypatch.setattr(updates, "STORE_CREDENTIALS", ("MS_STORE_TENANT_ID", "DOCKERHUB_TOKEN"))

    with pytest.raises(StoreLaneGateError, match="name-family prefix"):
        updates._reconcile_store_gate_covers_the_lane(str(candidate))


def test_store_gate_ignores_a_neighbour_lanes_credentials(tmp_path):
    """A name outside the Store family is another lane's hole, not a short gate.

    Refusing here would widen the guard onto credentials the Store lane never
    reads (``DOCKERHUB_TOKEN`` belongs to the image publish), which is not this
    rule's job and would block a sync whose Store lane is complete.
    """
    candidate = _store_tree(
        tmp_path,
        _store_workflow(STORE_CREDENTIALS, extra=("DOCKERHUB_TOKEN",)),
    )

    assert _reconcile_store_gate_covers_the_lane(str(candidate)) is None


def test_store_gate_is_read_only_and_absent_ci_is_a_no_op(tmp_path):
    """The rule audits, it never edits: a pass leaves the tree byte-for-byte alone."""
    candidate = _store_tree(tmp_path, _store_workflow(STORE_CREDENTIALS))
    workflow = candidate / ".github/workflows/desktop-bundled-release.yml"
    before = workflow.read_bytes()
    empty_ci = tmp_path / "empty-ci"
    (empty_ci / ".github" / "workflows").mkdir(parents=True)

    assert _reconcile_store_gate_covers_the_lane(str(candidate)) is None
    assert _reconcile_store_gate_covers_the_lane(str(candidate)) is None
    assert workflow.read_bytes() == before
    # no CI directory at all, and a CI directory holding no workflow, are both
    # "nothing to audit" -- not a crash and not a silently green gate.
    assert _reconcile_store_gate_covers_the_lane(str(tmp_path / "empty")) is None
    assert _reconcile_store_gate_covers_the_lane(str(empty_ci)) is None


def test_store_gate_runs_from_reconcile_tree(tmp_path):
    """``reconcile_tree`` must dispatch the gate check, or the fork ships the hole.

    The lane goes in its own workflow file here because the audit reads *every*
    workflow while the unrelated darwin-anchor rule only knows
    ``desktop-bundled-release.yml``; naming the real file would make this test fail
    on that rule's anchor instead of on the dispatch it pins.
    """
    candidate = _store_tree(
        tmp_path,
        _store_workflow((*STORE_CREDENTIALS, "MS_STORE_CERT_HASH")),
        filename="store-lane.yml",
    )

    with pytest.raises(StoreLaneGateError, match="MS_STORE_CERT_HASH"):
        reconcile_tree(str(candidate))


def test_store_gate_is_dispatched_after_every_workflow_writer():
    """Ordering is load-bearing: the audit measures the tree the sync ships.

    Derived from the engine's own AST rather than a remembered list: every
    ``_reconcile_*`` rule that touches a ``.github/workflows/`` path -- by literal,
    through a module constant holding one, or through a rule it calls -- must be
    dispatched before the Store-gate audit, or the audit grades a workflow a later
    rule then rewrites.
    """
    from hundredways import updates as updates_module

    tree = ast.parse(open(updates_module.__file__, encoding="utf-8").read())
    path_consts = set()
    for node in tree.body:
        if not isinstance(node, ast.Assign) or not isinstance(node.value, ast.Constant):
            continue
        if isinstance(node.value.value, str) and node.value.value.startswith(".github/workflows/"):
            path_consts.update(t.id for t in node.targets if isinstance(t, ast.Name))
    rules = {
        node.name: node
        for node in tree.body
        if isinstance(node, ast.FunctionDef) and node.name.startswith("_reconcile_")
    }

    def touches_a_workflow(node):
        for sub in ast.walk(node):
            if (
                isinstance(sub, ast.Constant)
                and isinstance(sub.value, str)
                and sub.value.startswith(".github/workflows/")
            ):
                return True
            if isinstance(sub, ast.Name) and sub.id in path_consts:
                return True
        return False

    writers = {name for name, node in rules.items() if touches_a_workflow(node)}
    grown = True
    while grown:
        grown = False
        for name, node in rules.items():
            if name in writers:
                continue
            called = {
                sub.func.id
                for sub in ast.walk(node)
                if isinstance(sub, ast.Call) and isinstance(sub.func, ast.Name)
            }
            if called & writers:
                writers.add(name)
                grown = True

    body = next(
        node
        for node in tree.body
        if isinstance(node, ast.FunctionDef) and node.name == "reconcile_tree"
    )
    order = {}
    for sub in ast.walk(body):
        if isinstance(sub, ast.Call) and isinstance(sub.func, ast.Name) and sub.func.id in rules:
            order[sub.func.id] = min(sub.lineno, order.get(sub.func.id, sub.lineno))

    assert writers, "the sync writes workflows, so this ordering has to be pinned"
    assert "_reconcile_store_gate_covers_the_lane" in order
    audit = order["_reconcile_store_gate_covers_the_lane"]
    late = sorted(name for name, line in order.items() if name in writers and line > audit)
    assert not late, f"the Store audit runs before workflow writers: {late}"


def test_store_credentials_gate_has_no_ungated_store_name(tmp_path):
    """The pre-flight agrees: with the fix the Store lane has no ungated-consumed name."""
    from hundredways import pubconfig

    candidate = _store_tree(tmp_path, _store_workflow(STORE_CREDENTIALS))
    (candidate / ".github/workflows/docker.yml").write_text(
        _store_workflow((), extra=("DOCKERHUB_TOKEN",)), encoding="utf-8"
    )
    found = pubconfig.analyze_root(str(candidate), pubconfig.ActionsInventory())

    ungated = {f.name for f in found if f.verdict == pubconfig.UNGATED_CONSUMED}
    assert not {n for n in ungated if n.startswith("MS_STORE_")}
    assert _reconcile_store_gate_covers_the_lane(str(candidate)) is None


def test_store_rest_credentials_stay_the_four_the_script_reads(tmp_path):
    """The lane set grew, the ``store.py`` fold did not: it still reads only REST names."""
    from hundredways.updates import _reconcile_signing_gated_store

    fixture = os.path.join(os.path.dirname(__file__), "fixtures", "signing_lanes")
    candidate = tmp_path / "fork"
    shutil.copytree(fixture, str(candidate))
    store_py = candidate / "scripts/releases/store.py"

    assert _reconcile_signing_gated_store(str(candidate)) is True
    after = store_py.read_text(encoding="utf-8")

    # The injected tuple names exactly the REST set, so the seller id -- which the
    # workflow's msstore CLI uses but the Partner Center call never reads -- does
    # not turn a configured submission into a false skip.
    injected = after.split("_STORE_CREDENTIALS = (", 1)[1].split(")", 1)[0]
    for name in STORE_REST_CREDENTIALS:
        assert f'"{name}"' in injected
    assert "MS_STORE_SELLER_ID" not in injected
    # The fold is idempotent: a second pass changes the file not at all.
    assert _reconcile_signing_gated_store(str(candidate)) is False
# The receipt's commit prose lives in a data log, not in the JSON the fork lints
# ---------------------------------------------------------------------------

_TMP_SUBJECT = "test(gateway): compare against the server's resolved home (macOS /tmp is a symlink)"


def test_the_receipt_keeps_commit_prose_out_of_the_linted_json(tmp_path):
    manifest = {
        "number": 2,
        "upstream_sha": "5e5be7c2f114144ed96266acd2afab643c7172fe",
        "commit_subjects": ["fix(tui): /save always reports a failed write", _TMP_SUBJECT],
    }

    receipt = split_manifest_subjects(manifest, str(tmp_path))

    assert "commit_subjects" not in receipt
    assert receipt["commit_subjects_file"] == "commit-subjects.jsonl"
    assert receipt["commit_subject_count"] == 2
    assert "/tmp" not in json.dumps(receipt), "the /tmp subject must not survive in the receipt"
    assert (tmp_path / "commit-subjects.jsonl").read_text(encoding="utf-8").splitlines() == [
        json.dumps("fix(tui): /save always reports a failed write"),
        json.dumps(_TMP_SUBJECT),
    ]


def test_every_subject_is_kept_verbatim_and_in_order(tmp_path):
    subjects = ['fix(a): quote " and \\ survive', "feat(b): ünïcode — dash", _TMP_SUBJECT]

    split_manifest_subjects({"commit_subjects": subjects}, str(tmp_path))

    lines = (tmp_path / "commit-subjects.jsonl").read_text(encoding="utf-8").splitlines()
    assert [json.loads(line) for line in lines] == subjects


def test_the_loader_folds_the_log_back_where_the_narrative_reads_it(tmp_path):
    manifest = {"number": 3, "commit_subjects": ["fix(a): one", _TMP_SUBJECT]}
    receipt = split_manifest_subjects(manifest, str(tmp_path))
    path = tmp_path / "manifest.json"
    path.write_text(json.dumps(receipt), encoding="utf-8")

    assert read_manifest_with_subjects(str(path))["commit_subjects"] == manifest["commit_subjects"]


def test_a_receipt_that_still_inlines_its_subjects_reads_the_same(tmp_path):
    path = tmp_path / "manifest.json"
    path.write_text(json.dumps({"commit_subjects": ["fix(a): one"]}), encoding="utf-8")

    assert read_manifest_with_subjects(str(path))["commit_subjects"] == ["fix(a): one"]


def test_a_receipt_with_no_subjects_at_all_still_reads(tmp_path):
    path = tmp_path / "manifest.json"
    path.write_text(json.dumps({"number": 4}), encoding="utf-8")

    assert read_manifest_with_subjects(str(path)) == {"number": 4}


def _orphan_picker_tree(tmp_path, body=None):
    path = tmp_path / _ORPHAN_PICKER_TEST_REL
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        '"""Regression tests for the setup pickers."""\n'
        "from unittest.mock import patch\n\n\n"
        "def test_prompt_model_selection_uses_curses_radiolist():\n"
        "    from nastech_cli.auth import _prompt_model_selection\n"
        "    from nastech_cli.curses_ui import radio_item_plain\n\n"
        "    seen = {}\n\n"
        + (_ORPHAN_PICKER_TEST_MIRRORED if body is None else body)
        + "\n\n"
        + (
            ""
            if body is not None
            else '    with patch("nastech_cli.curses_ui.curses_radiolist", side_effect=_fake):\n'
            '        _prompt_model_selection(["model-a", "model-b"])\n\n'
            '    assert seen["title"] == "Select default model:"\n'
            '    assert [radio_item_plain(item) for item in seen["items"]]\n'
        ),
        encoding="utf-8",
    )
    return path


def test_the_orphan_picker_fake_binds_the_live_widget_signature(tmp_path):
    path = _orphan_picker_tree(tmp_path)

    changed = _reconcile_orphan_picker_fake(str(tmp_path), [_ORPHAN_PICKER_TEST_REL])

    assert changed == [_ORPHAN_PICKER_TEST_REL]
    text = path.read_text(encoding="utf-8")
    assert "bind = signature(curses_ui.curses_radiolist).bind" in text
    assert "def _fake(*args, **kwargs):" in text
    assert "search_labels=None," not in text, "the mirrored keyword list must be gone"


def test_a_second_pass_over_the_bound_fake_changes_nothing(tmp_path):
    path = _orphan_picker_tree(tmp_path)
    _reconcile_orphan_picker_fake(str(tmp_path), [_ORPHAN_PICKER_TEST_REL])
    first = path.read_text(encoding="utf-8")

    assert _reconcile_orphan_picker_fake(str(tmp_path), [_ORPHAN_PICKER_TEST_REL]) == []
    assert path.read_text(encoding="utf-8") == first


def test_a_tree_without_the_orphan_test_is_left_alone(tmp_path):
    assert _reconcile_orphan_picker_fake(str(tmp_path), []) == []
    assert list(tmp_path.iterdir()) == []


def test_a_picker_file_preservation_did_not_carry_is_left_alone(tmp_path):
    """Only ``preserve_fork_files`` puts this path in the tree, so that list is the scope.

    Upstream deleted its copy, so a sync whose fork has since dropped the test too
    must not stop on a ``OrphanPickerFakeError`` about a file nobody ships.
    """
    path = _orphan_picker_tree(tmp_path)
    before = path.read_text(encoding="utf-8")

    assert _reconcile_orphan_picker_fake(str(tmp_path), ["optional-skills/other.md"]) == []
    assert path.read_text(encoding="utf-8") == before


def test_a_fake_the_rule_does_not_recognise_stops_the_sync(tmp_path):
    _orphan_picker_tree(tmp_path, body="    def _fake(something_else):\n        return 1\n")

    with pytest.raises(OrphanPickerFakeError, match="keyword set moved again"):
        _reconcile_orphan_picker_fake(str(tmp_path), [_ORPHAN_PICKER_TEST_REL])


def _names_called_inside(module, function_name: str) -> set:
    """Every bare function call inside ``function_name``, closures included."""
    tree = ast.parse(Path(module.__file__).read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name == function_name:
            return {
                child.func.id
                for child in ast.walk(node)
                if isinstance(child, ast.Call) and isinstance(child.func, ast.Name)
            }
    raise AssertionError(f"{function_name} is not in {module.__file__}")


@pytest.mark.parametrize(
    "rule",
    [
        "_reconcile_orphan_picker_fake",
        "_reconcile_fork_skill_catalogs",
        "_reconcile_docs_posix_separators",
        "_reconcile_fork_skill_sidebars",
        "_reconcile_assets_worker_config",
        "_reconcile_assets_worker_index",
    ],
)
def test_a_rule_that_needs_a_fork_only_file_never_runs_before_preservation(rule):
    """``reconcile_tree`` is the stage *before* ``preserve_fork_files``.

    A fork-only path does not exist while it runs, so a rule that rewrites one from
    inside ``reconcile_tree`` reads ``None``, returns ``[]`` and reports success.  That
    is how #155 merged green -- its unit test created the file first -- while every
    published candidate kept shipping the stale mirrored radiolist fake the rule
    exists to repair, and the fork's CI stayed red for it.  Each of these rules is
    therefore called from the preserve stage with the paths preservation carried in.
    """
    assert rule not in _names_called_inside(updates, "reconcile_tree")
    assert rule in _names_called_inside(updates, "_preserve")


def test_the_parity_rebuild_replays_the_preserved_picker_fix():
    """Without the replay, ``verify_final_candidate`` expects the stale bytes and
    reports the repaired candidate as a source-parity mismatch, so the fix cannot ship.
    """
    assert "_reconcile_orphan_picker_fake" in _names_called_inside(
        conformance, "verify_final_candidate"
    )


def test_a_set_element_branding_collapsed_keeps_one_copy(tmp_path):
    """Two upstream constants that brand to one name must not both be listed.

    Upstream ``plugins/config_backends/remote/credentials.py`` names both
    ``HERMES_PORTAL_BASE_URL`` and ``NOUS_PORTAL_BASE_URL`` inside one
    ``frozenset``; both tokens rename to ``nastech``, so the branded file lists
    ``"NASTECH_PORTAL_BASE_URL"`` twice -- semantically identical, but ruff
    B033, a blocker in the publication-readiness gate (measured 2026-10-28 at
    upstream ``0c74cc6``, step 13).
    """
    from hundredways.updates import _dedupe_set_literals, _reconcile_collapsed_set_elements

    source = (
        "PLANE_CREDENTIAL_ENV_NAMES = frozenset({\n"
        '    "NASTECH_CONFIG_BACKEND", "NASTECH_PORTAL_BASE_URL", "NASTECH_PORTAL_BASE_URL",\n'
        "    *(PREFIX + k.upper() for k in _IDP_KEYS),\n"
        '    "NASTECH_SHARED_AUTH_DIR",\n'
        "})\n"
    )
    deduped = _dedupe_set_literals(source)
    assert deduped is not None
    assert deduped.count('"NASTECH_PORTAL_BASE_URL"') == 1
    compile(deduped, "credentials.py", "exec")
    # a second pass is a no-op, and the starred sibling is untouched
    assert _dedupe_set_literals(deduped) is None
    assert "*(PREFIX + k.upper() for k in _IDP_KEYS)" in deduped

    # a list or a call keeps its repeated argument: order and arity are meaning
    assert _dedupe_set_literals('L = ["A", "A"]\n') is None
    assert _dedupe_set_literals('f("A", "A")\n') is None

    (tmp_path / "credentials.py").write_text(source, encoding="utf-8")
    assert _reconcile_collapsed_set_elements(str(tmp_path)) == ["credentials.py"]
    written = (tmp_path / "credentials.py").read_text(encoding="utf-8")
    assert written.count('"NASTECH_PORTAL_BASE_URL"') == 1
    compile(written, "credentials.py", "exec")
    assert _reconcile_collapsed_set_elements(str(tmp_path)) == []


def test_the_bundle_audit_ignores_sounddevice_vendored_dlls(tmp_path):
    """A mac or linux payload can never load a PE shipped as package data.

    Measured 2026-10-28 (run 40697271031, step "Audit bundle architecture"):
    four Windows portaudio DLLs from ``_sounddevice_data`` failed the shared
    ``bundled`` audit on darwin-arm64 and win32-arm64.  The audit already lists
    this class for ``discord/bin/libopus-*.dll`` and ``pvporcupine/lib/``; the
    engine adds the sounddevice entry where the fork would otherwise re-publish
    the red every sync.
    """
    from hundredways.updates import ArchAuditAnchorError, _reconcile_arch_audit_exemptions

    scripts = tmp_path / "apps" / "desktop" / "scripts"
    scripts.mkdir(parents=True)
    audit = scripts / "audit-bundle-arch.mjs"
    audit.write_text("const EXEMPT_PATTERNS = [\n]\n", encoding="utf-8")

    assert _reconcile_arch_audit_exemptions(str(tmp_path)) is True
    written = audit.read_text(encoding="utf-8")
    assert "_sounddevice_data" in written
    assert written.index("const EXEMPT_PATTERNS = [") < written.index("_sounddevice_data")
    # idempotent: the marker is the entry itself
    assert _reconcile_arch_audit_exemptions(str(tmp_path)) is False

    # a moved anchor fails loudly rather than re-publishing the red
    audit.write_text("const PATTERNS = [\n]\n", encoding="utf-8")
    try:
        _reconcile_arch_audit_exemptions(str(tmp_path))
    except ArchAuditAnchorError as exc:
        assert "audit-bundle-arch.mjs" in str(exc)
    else:
        raise AssertionError("a moved anchor must raise")


def test_the_bundled_workflow_records_its_artifact_sizes(tmp_path):
    """Nothing else keeps a size: no release assets, no artifact, no log line.

    Measured 2026-10-29: `gh release view` reports `assets=0` for every fork
    release and every upstream release, the bundled workflow uploads only to
    R2, and the smoke workflow has no successful run.  The GitHub-native
    migration and its 2 GiB publish gate therefore had nothing but an estimate,
    so the workflow records the numbers itself.
    """
    import yaml

    from hundredways.updates import BundleSizeRecordError, _reconcile_bundle_size_record

    anchor = (
        "          node apps/desktop/scripts/audit-bundle-arch.mjs \\\n"
        '            --arch="${MATRIX_LABEL##*-}" --root=apps/desktop/release\n'
    )
    workflow = (
        "jobs:\n"
        "  build:\n"
        "    steps:\n"
        "      - name: Audit bundle architecture\n"
        "        run: |\n"
        '          MATRIX_LABEL="darwin-arm64"\n' + anchor
    )
    target = tmp_path / ".github" / "workflows"
    target.mkdir(parents=True)
    path = target / "desktop-bundled-release.yml"
    path.write_text(workflow, encoding="utf-8")

    assert _reconcile_bundle_size_record(str(tmp_path)) is True
    written = path.read_text(encoding="utf-8")
    assert written.count("name: Record artifact sizes") == 1
    assert "bundle-sizes-${{ matrix.target.label }}" in written
    assert "if: always()" in written
    doc = yaml.safe_load(written)
    names = [s.get("name") for s in doc["jobs"]["build"]["steps"]]
    assert names == ["Audit bundle architecture", "Record artifact sizes", "Upload artifact sizes"]
    # idempotent by the marker
    assert _reconcile_bundle_size_record(str(tmp_path)) is False

    # a moved anchor fails loudly instead of silently leaving sizes unrecorded
    path.write_text(workflow.replace("audit-bundle-arch.mjs", "audit-arch.mjs"), encoding="utf-8")
    try:
        _reconcile_bundle_size_record(str(tmp_path))
    except BundleSizeRecordError as exc:
        assert "desktop-bundled-release.yml" in str(exc)
    else:
        raise AssertionError("a moved anchor must raise")


# ---------------------------------------------------------------------------
# The code-health ratchet: inherited upstream sites are waived inline
# ---------------------------------------------------------------------------

_RATCHET_WHY = updates.HEALTH_WAIVER_REASON


def _ratchet_inherited_line(tmp_path, branded_rel="pkg/mod.py", line="        env = os.environ.copy()"):
    """A candidate tree and an upstream tree sharing one branded line verbatim.

    Returns (dst, upstream) directory strings.  The candidate's line 2 and the
    branded upstream text carry the same code, so the ratchet's site on it is
    inherited debt, not fork-written code.
    """
    dst = tmp_path / "dst"
    upstream = tmp_path / "upstream"
    (dst / "pkg").mkdir(parents=True)
    (upstream / "pkg").mkdir(parents=True)
    (dst / branded_rel).write_text(f"line one\n{line}\nline three\n")
    (upstream / branded_rel).write_text(f"line one\n{line}\nline three\n")
    return str(dst), str(upstream)


def _ratchet_fork_with_main(tmp_path):
    """A tiny fork checkout whose ``main`` ref resolves, as CI's base does."""
    fork = tmp_path / "fork"
    fork.mkdir()
    subprocess.run(["git", "init", "-q", "-b", "main", str(fork)], check=True)
    (fork / "README.md").write_text("fork main\n")
    for args in (
        ["add", "-A"],
        ["-c", "user.name=t", "-c", "user.email=t@i", "commit", "-qm", "init"],
    ):
        subprocess.run(["git", "-C", str(fork), *args], check=True)
    return str(fork)


def _ratchet_site(rel="pkg/mod.py", rule="HX006", line=2):
    return {"path": rel, "rule": rule, "line": line, "blocking": True}


def test_the_ratchet_merges_a_new_rule_into_an_existing_waiver(tmp_path, monkeypatch):
    """A line already waived for one rule may gain a second blocking rule.

    Upstream can reshape a line so the ratchet flags a new rule on a site
    that already carries a waiver for a different rule. Skipping the line
    leaves the new rule uncovered and the verification re-run fails
    ("waived sites did not silence the ratchet"); duplicating the comment
    would leave only the first comment's rule list readable. The waiver must
    be merged into the single existing allow comment.
    """
    dst, upstream = _ratchet_inherited_line(tmp_path)
    # Pre-existing waiver for a different rule on the same upstream line.
    p = Path(dst) / "pkg/mod.py"
    p.write_text(
        "line one\n"
        "        env = os.environ.copy()  # health: allow HX006 -- inherited verbatim from upstream\n"
        "line three\n"
    )
    fork = _ratchet_fork_with_main(tmp_path)
    calls = []

    def fake_blocking(_dst, _fork, _git):
        calls.append(1)
        # First run: ratchet now also flags CC on that already-waived line.
        # Second run (verification): clean because CC was merged into the waiver.
        return [] if len(calls) > 1 else [
            {"path": "pkg/mod.py", "rule": "HX006", "line": 2, "blocking": True},
            {"path": "pkg/mod.py", "rule": "CC", "line": 2, "blocking": True},
        ]

    monkeypatch.setattr(updates, "_ratchet_blocking", fake_blocking)
    assert updates._reconcile_code_health_ratchet(dst, fork, upstream) == ["pkg/mod.py"]
    assert len(calls) == 2
    waived = p.read_text().splitlines()[1]
    assert "health: allow" in waived
    assert "HX006" in waived
    assert "CC" in waived
    assert waived.count("health: allow") == 1
    assert _RATCHET_WHY in waived


def test_health_waiver_groups_one_lines_rules_into_a_single_comment(tmp_path):
    """Two rules blocking on one line share one ``allow`` comment."""
    text = "a\n    time.sleep(0)\nb\n"
    out = updates._ratchet_insert_waivers(text, "pkg/mod.py", {2: ["HX006", "HX008"]})
    lines = out.splitlines()
    assert "health: allow HX006, HX008" in lines[1]
    assert lines[1].rstrip().endswith(f"-- {_RATCHET_WHY}")
    assert len(lines) == 3, "an own-line waiver adds no line"


def test_health_waivers_insert_bottom_up_so_earlier_lines_hold(tmp_path):
    """Inserting for line 3 must not shift the answer for line 2."""
    text = "a\n    b = open(f)\n    c = (1 + \\\n        2)\n"
    out = updates._ratchet_insert_waivers(text, "pkg/mod.py", {2: ["HX006"], 3: ["HX006"]})
    lines = out.splitlines()
    assert "health: allow HX006" in lines[1], "line 2 answered on its own line"
    assert "health: allow HX006" in lines[2], "line 3's answer rides the comment-only line above"
    assert lines[3].rstrip().endswith("\\"), "the continued line is untouched"
    assert len(lines) == 5, "exactly one line was inserted"


def test_health_file_lines_waiver_sits_below_the_shebang(tmp_path):
    """FILE_LINES is answered in lines 1-5; a shebang keeps line 1."""
    text = "#!/usr/bin/env python3\nx = 1\n"
    out = updates._ratchet_insert_waivers(text, "big.py", {1: ["FILE_LINES"]})
    lines = out.splitlines()
    assert lines[0].startswith("#!")
    assert lines[1] == f"# health: allow FILE_LINES -- {_RATCHET_WHY}"
    # ... and without a shebang it is line 1.
    out = updates._ratchet_insert_waivers("x = 1\n", "big.py", {1: ["FILE_LINES"]})
    assert out.splitlines()[0] == f"# health: allow FILE_LINES -- {_RATCHET_WHY}"


def test_health_waiver_on_a_continuation_line_rides_the_line_above(tmp_path):
    """A comment may not follow a line-continuation backslash."""
    text = "a\n    total = (\n        1 + \\\n        2)\nb\n"
    out = updates._ratchet_insert_waivers(text, "pkg/mod.py", {3: ["HX013"]})
    lines = out.splitlines()
    assert "health: allow HX013" in lines[2], "the comment-only line above"
    assert lines[3].rstrip().endswith("\\"), "the continued line is untouched"


def test_health_waiver_merges_missing_rules_into_existing_comment(tmp_path):
    """A second ``health: allow`` comment would bury the first rule list; merge instead.

    When a line already carries a waiver for one rule but the ratchet now
    blocks on an additional rule at the same site, the missing rule must be
    merged into the single existing comment so the verification re-run sees it.
    If the existing comment already covers every wanted rule, it is left alone.
    """
    text = f"a\n    x = 1  # health: allow HX006 -- {_RATCHET_WHY}\nb\n"
    # missing HX013 -> merge it in, keep one comment
    out = updates._ratchet_insert_waivers(text, "pkg/mod.py", {2: ["HX006", "HX013"]})
    assert "HX006" in out and "HX013" in out
    assert out.count("health: allow") == 1
    assert _RATCHET_WHY in out
    # already covers everything -> unchanged
    out2 = updates._ratchet_insert_waivers(out, "pkg/mod.py", {2: ["HX006", "HX013"]})
    assert out2 == out


def test_health_waiver_in_ts_rides_the_line_above_a_declaration_opening():
    """A trailing waiver on a TS declaration-opening line is invisible to the ratchet.

    The fork's TS measurer collects allow comments from node trivia
    (``allowComments`` in ``ts_units.mjs``), so a comment appended to
    ``const f = async (`` or ``const f = (...) => {`` -- lines no node ends
    on -- is never read back, and the verification re-run blocks on the
    same line ("waived sites did not silence the ratchet", run
    47615645650: CC ``use-gateway-boot.ts:569`` and ``use-keybinds.ts:569``,
    both declaration-opening lines).  A comment-only line directly above
    IS collected and is where the fork writes its own TS waivers, so the
    slash form goes there and the declaration line stays byte-identical.
    """
    for opening in (
        "    const attemptReconnect = async (",
        "    const onKeyDown = (event: KeyboardEvent) => {",
    ):
        text = f"export function useHook() {{\n{opening}\n      return 1\n}}\n"
        out = updates._ratchet_insert_waivers(text, "pkg/mod.ts", {2: ["CC"]})
        lines = out.splitlines()
        assert lines[1] == f"    // health: allow CC -- {_RATCHET_WHY}", opening
        assert lines[2] == opening, "the declaration line carries no trailing comment"
        assert len(lines) == len(text.splitlines()) + 1


def test_health_waiver_in_ts_merges_into_a_comment_only_waiver_above():
    """An existing comment-only waiver above a TS finding gains the new rule there."""
    text = (
        f"// health: allow HX006 -- {_RATCHET_WHY}\n"
        "const onKeyDown = (event: KeyboardEvent) => {\n"
        "  return 1\n"
        "}\n"
    )
    out = updates._ratchet_insert_waivers(text, "pkg/mod.ts", {2: ["CC"]})
    lines = out.splitlines()
    assert len(lines) == 4, "merged in place: no line inserted"
    assert "HX006" in lines[0] and "CC" in lines[0]
    assert out.count("health: allow") == 1
    assert "health: allow" not in lines[1]


def test_health_waiver_in_ts_never_merges_into_a_trailing_waiver():
    """Merging into a trailing waiver on a declaration line keeps it invisible.

    The trailing comment may name another rule, but no node ends on a
    declaration-opening line, so the fork's collector never reaches it;
    the new rule must land on the readable line above instead.
    """
    opening = (
        "const onKeyDown = (event: KeyboardEvent) => "
        f"{{  // health: allow HX006 -- {_RATCHET_WHY}"
    )
    text = f"{opening}\n  return 1\n}}\n"
    out = updates._ratchet_insert_waivers(text, "pkg/mod.ts", {1: ["CC"]})
    lines = out.splitlines()
    assert lines[0] == f"// health: allow CC -- {_RATCHET_WHY}"
    assert lines[1] == opening, "the invisible trailing waiver is left untouched"
    assert "CC" not in lines[1].split("health: allow", 1)[1]


def test_the_ratchet_waives_an_inherited_ts_site_above_the_declaration(tmp_path, monkeypatch):
    """End to end through the reconcile: a TS CC site is waived above its declaration."""
    dst, upstream = _ratchet_inherited_line(
        tmp_path,
        branded_rel="pkg/mod.ts",
        line="    const onKeyDown = (event: KeyboardEvent) => {",
    )
    fork = _ratchet_fork_with_main(tmp_path)
    calls = []

    def fake_blocking(_dst, _fork, _git):
        calls.append(1)
        return [] if len(calls) > 1 else [
            {"path": "pkg/mod.ts", "rule": "CC", "line": 2, "blocking": True},
        ]

    monkeypatch.setattr(updates, "_ratchet_blocking", fake_blocking)
    assert updates._reconcile_code_health_ratchet(dst, fork, upstream) == ["pkg/mod.ts"]
    assert len(calls) == 2
    lines = (Path(dst) / "pkg/mod.ts").read_text().splitlines()
    assert lines[1] == f"    // health: allow CC -- {_RATCHET_WHY}"
    assert lines[2] == "    const onKeyDown = (event: KeyboardEvent) => {"
    assert "health: allow" not in lines[2]


def test_health_waiver_syntax_fails_closed_without_a_comment_form(tmp_path):
    text = "a\nb\n"
    with pytest.raises(updates.CodeHealthRatchetError) as exc:
        updates._ratchet_insert_waivers(text, "data/blob.bin", {1: ["HX006"]})
    assert "blob.bin" in str(exc.value)


def test_the_ratchet_no_ops_without_a_fork_checkout(tmp_path):
    """No fork checkout means no base CI could judge against; nothing is written."""
    dst, upstream = _ratchet_inherited_line(tmp_path)
    assert updates._reconcile_code_health_ratchet(dst, None, upstream) == []
    assert (Path(dst) / "pkg/mod.py").read_text().splitlines()[1] == "        env = os.environ.copy()"


def test_the_ratchet_waives_an_inherited_site_and_reruns_clean(tmp_path, monkeypatch):
    """The honest path: the site is upstream's line, the waiver lands inline,
    and the verification re-run must come back clean before anything publishes."""
    dst, upstream = _ratchet_inherited_line(tmp_path)
    fork = _ratchet_fork_with_main(tmp_path)
    calls = []

    def fake_blocking(_dst, _fork, _git):
        calls.append(1)
        return [] if len(calls) > 1 else [_ratchet_site()]

    monkeypatch.setattr(updates, "_ratchet_blocking", fake_blocking)
    assert updates._reconcile_code_health_ratchet(dst, fork, upstream) == ["pkg/mod.py"]
    assert len(calls) == 2, "a verification re-run, not a single measurement"
    waived = (Path(dst) / "pkg/mod.py").read_text().splitlines()[1]
    assert "health: allow HX006" in waived and _RATCHET_WHY in waived


def test_the_ratchet_fails_closed_on_a_site_upstream_does_not_carry(tmp_path, monkeypatch):
    """A waiver on fork-written code would bury a real regression."""
    dst, upstream = _ratchet_inherited_line(tmp_path)
    fork = _ratchet_fork_with_main(tmp_path)
    # The candidate's line 2 exists only in the candidate: upstream says
    # something else on every line.
    (Path(upstream) / "pkg/mod.py").write_text("other\nlines\nhere\n")
    monkeypatch.setattr(
        updates, "_ratchet_blocking", lambda *_a: [_ratchet_site()])
    with pytest.raises(updates.CodeHealthRatchetError) as exc:
        updates._reconcile_code_health_ratchet(dst, fork, upstream)
    assert "not in the branded upstream text" in str(exc.value)
    waived = (Path(dst) / "pkg/mod.py").read_text()
    assert "health: allow" not in waived, "nothing is written on a failed sync"


def test_the_ratchet_fails_closed_on_a_file_no_upstream_source_maps(tmp_path, monkeypatch):
    dst, upstream = _ratchet_inherited_line(tmp_path)
    fork = _ratchet_fork_with_main(tmp_path)
    monkeypatch.setattr(
        updates, "_ratchet_blocking",
        lambda *_a: [_ratchet_site(rel="forkonly/mod.py")])
    with pytest.raises(updates.CodeHealthRatchetError) as exc:
        updates._reconcile_code_health_ratchet(dst, fork, upstream)
    assert "no upstream source" in str(exc.value)


def test_the_ratchet_resolves_the_forks_relative_fork_root(tmp_path, monkeypatch):
    """The factory passes --fork-root as a workspace-relative directory; the
    ratchet's staging fetches from it with cwd inside its own temp repo, so
    it must be resolved before that fetch runs."""
    seen = {}

    def fake_blocking(dst, fork_root, git):
        seen["fork_root"] = fork_root
        return []

    monkeypatch.setattr(updates, "_ratchet_blocking", fake_blocking)
    monkeypatch.chdir(tmp_path)
    _ratchet_fork_with_main(tmp_path)
    dst, upstream = _ratchet_inherited_line(tmp_path / "tree")
    assert updates._reconcile_code_health_ratchet(dst, "fork", upstream) == []
    assert os.path.isabs(seen["fork_root"])


def test_the_ratchet_names_its_base_from_the_forks_main_ref(tmp_path):
    fork = _ratchet_fork_with_main(tmp_path)
    git = shutil.which("git")
    assert updates._ratchet_fork_base_ref(fork, git) is not None
    assert updates._ratchet_fork_base_ref(str(tmp_path / "absent"), git) is None


_RATCHET_FAKE_CODE_HEALTH = '''\
"""Fake fork ratchet: measure only what the base..head diff carries."""
import json, subprocess
from pathlib import Path

diff = subprocess.run(
    ["git", "diff", "--name-only", "base", "head"],
    capture_output=True, text=True, check=False).stdout
if "pkg/mod.py" not in diff:
    print(json.dumps([]))
elif "health: allow" in Path("pkg/mod.py").read_text():
    print(json.dumps([]))
else:
    print(json.dumps([
        {"path": "pkg/mod.py", "rule": "HX006", "line": 2, "blocking": True},
    ]))
'''


def _ratchet_fork_tooling(dst: str) -> None:
    """Stage the fake fork ratchet into the candidate tree as scripts.code_health."""
    scripts = Path(dst) / "scripts"
    scripts.mkdir()
    (scripts / "__init__.py").write_text("")
    (scripts / "code_health.py").write_text(_RATCHET_FAKE_CODE_HEALTH)


def test_the_ratchet_staging_commits_the_candidate_onto_its_own_head(tmp_path):
    """The staged candidate must diff against fork main.

    Committing on ``base`` advanced the base ref to the candidate, so the
    staged base and head named the same commit and the measured diff was
    empty: the ratchet answered clean on a tree it never measured and the
    sync published unjudged sites. ``head`` now starts where base is and
    takes the candidate's tree, so the diff is the candidate.
    """
    dst, upstream = _ratchet_inherited_line(tmp_path)
    fork = _ratchet_fork_with_main(tmp_path)
    _ratchet_fork_tooling(dst)

    # No _ratchet_blocking mock: the real staging and the real subprocess
    # ratchet answer for the staged tree.
    assert updates._reconcile_code_health_ratchet(dst, fork, upstream) == ["pkg/mod.py"]
    waived = (Path(dst) / "pkg/mod.py").read_text().splitlines()[1]
    assert "health: allow HX006" in waived and _RATCHET_WHY in waived


def test_the_ratchet_stages_the_base_from_a_shallow_fork_clone(tmp_path):
    """The factory's fork checkout is a ``--depth=1`` clone, and a shallow
    source cannot serve its tip over fetch; the staging must still stage fork
    main as the base by reading the fork's own object store."""
    fork = _ratchet_fork_with_main(tmp_path)
    shallow = tmp_path / "fork-shallow"
    subprocess.run(
        ["git", "clone", "-q", "--depth=1", "file://" + str(fork), str(shallow)],
        check=True)
    assert (shallow / ".git" / "shallow").is_file(), (
        "the regression needs a genuinely shallow clone; local --depth against "
        "a plain path is ignored")
    dst, upstream = _ratchet_inherited_line(tmp_path)
    _ratchet_fork_tooling(dst)

    assert updates._reconcile_code_health_ratchet(dst, str(shallow), upstream) == [
        "pkg/mod.py"]
    waived = (Path(dst) / "pkg/mod.py").read_text().splitlines()[1]
    assert "health: allow HX006" in waived and _RATCHET_WHY in waived


def _ruff_lane_tree(root, table_body, select_body='select = ["RUF100", "PIE807"]\n'):
    """A checkout whose active ruff config is a root ``ruff.toml``."""
    root = Path(root)
    root.mkdir(parents=True, exist_ok=True)
    (root / "ruff.toml").write_text(
        "line-length = 88\n\n[lint]\n" + select_body
        + "\n[lint.per-file-ignores]\n" + table_body
        + "\n[lint.mccabe]\nmax-complexity = 20\n")
    return str(root)


_FAKE_RUFF = r'''#!/usr/bin/env python3
"""A fake ruff: reports and strips ``# noqa: FAKE123`` the way the real one does."""
import json, os, sys

argv = sys.argv[1:]
if "--fix" in argv:
    for base, _dirs, files in os.walk("."):
        if ".git" in base.split(os.sep):
            continue
        for name in files:
            if not name.endswith(".py"):
                continue
            path = os.path.join(base, name)
            with open(path, encoding="utf-8") as fh:
                text = fh.read()
            updated = "\n".join(
                line for line in text.splitlines() if "# noqa: FAKE123" not in line
            ) + "\n"
            if updated != text:
                with open(path, "w", encoding="utf-8") as fh:
                    fh.write(updated)
    print("Found 0 errors (fixed).")
    sys.exit(0)
findings = []
for base, _dirs, files in os.walk("."):
    if ".git" in base.split(os.sep):
        continue
    for name in files:
        if not name.endswith(".py"):
            continue
        path = os.path.join(base, name)
        with open(path, encoding="utf-8") as fh:
            for no, line in enumerate(fh.read().splitlines(), 1):
                if "# noqa: FAKE123" in line:
                    findings.append({
                        "filename": os.path.abspath(path),
                        "code": "FAKE123",
                        "location": {"row": no},
                    })
print(json.dumps(findings))
sys.exit(1 if findings else 0)
'''


def _ruff_lane_fake_ruff(tmp_path):
    fake = tmp_path / "fake-ruff"
    fake.write_text(_FAKE_RUFF)
    fake.chmod(0o755)
    return str(fake)


def _ruff_lane_seeded(dst, fork_table, cand_table=None):
    """A candidate carrying an upstream-style unused noqa plus both configs."""
    _ruff_lane_tree(Path(dst), fork_table if cand_table is None else cand_table)
    (Path(dst) / "pm").mkdir()
    (Path(dst) / "pm" / "mod.py").write_text(
        "from pm.environment import X  # noqa: FAKE123\nfrom pm._uv import Y\n")


def test_the_ruff_lane_does_not_leave_a_cache_in_the_candidate(tmp_path, monkeypatch):
    """A ruff lint of a candidate must not write .ruff_cache into a tree that
    is about to be packaged -- final conformance rejects every cached entry as
    an unexpected candidate path."""
    seen = {}

    class _Proc:
        stdout = "[]"
        stderr = ""
        returncode = 0

    def _fake_run(cmd, **kwargs):
        seen["cmd"] = cmd
        return _Proc()

    monkeypatch.setattr(updates.subprocess, "run", _fake_run)

    updates._ruff_lane_run("/usr/bin/ruff", ["--fix"], str(tmp_path))
    assert seen["cmd"] == ["/usr/bin/ruff", "check", "--no-cache", ".", "--fix"]

    updates._ruff_lane_run("/usr/bin/ruff", ["--output-format", "json"], str(tmp_path))
    assert seen["cmd"] == [
        "/usr/bin/ruff", "check", "--no-cache", ".", "--output-format", "json"
    ]


def test_the_ruff_lane_makes_the_forks_ruff_config_the_candidates(tmp_path, monkeypatch):
    """Upstream's config drift the fork never declared does not survive the sync:
    the candidate's active ruff config becomes the fork's declared file verbatim."""
    dst = tmp_path / "dst"
    fork = tmp_path / "fork"
    fork.mkdir()
    fork_table = '"pm/**" = ["FAKE123"]\n'
    _ruff_lane_tree(fork, fork_table)
    _ruff_lane_tree(
        dst, fork_table + '"tests/**" = ["FAKE123"]\n',
        select_body='select = ["RUF100", "PIE807", "FAKE456"]\n')
    monkeypatch.setattr(updates.forklint, "_ruff_executable", lambda: "")

    assert updates._reconcile_fork_ruff_lane(str(dst), str(fork)) == ["ruff.toml"]
    assert (dst / "ruff.toml").read_text() == (fork / "ruff.toml").read_text()


def test_the_ruff_lane_strips_the_noqas_the_forks_config_makes_dead(tmp_path, monkeypatch):
    """The fork ignores a rule for pm/** wholesale, upstream silences it inline:
    the branded tree carries upstream's comments under the fork's config, where
    they are dead weight the fork's own ruff flags and then fixes itself."""
    dst = tmp_path / "dst"
    fork = tmp_path / "fork"
    fork.mkdir()
    _ruff_lane_seeded(str(dst), '"pm/**" = ["FAKE123"]\n')
    _ruff_lane_tree(fork, '"pm/**" = ["FAKE123"]\n')
    monkeypatch.setattr(updates.forklint, "_ruff_executable",
                        lambda: _ruff_lane_fake_ruff(tmp_path))

    assert updates._reconcile_fork_ruff_lane(str(dst), str(fork)) == ["pm/mod.py"]
    assert "# noqa" not in (dst / "pm" / "mod.py").read_text()


def test_the_ruff_lane_reports_a_clean_candidate_as_unchanged(tmp_path, monkeypatch):
    dst = tmp_path / "dst"
    fork = tmp_path / "fork"
    fork.mkdir()
    _ruff_lane_tree(fork, '"pm/**" = ["FAKE123"]\n')
    _ruff_lane_tree(dst, '"pm/**" = ["FAKE123"]\n')
    (dst / "pm").mkdir()
    (dst / "pm" / "mod.py").write_text("from pm.environment import X\n")
    monkeypatch.setattr(updates.forklint, "_ruff_executable",
                        lambda: _ruff_lane_fake_ruff(tmp_path))

    assert updates._reconcile_fork_ruff_lane(str(dst), str(fork)) == []


_FAKE_RUFF_STUBBORN = r'''#!/usr/bin/env python3
"""A fake ruff that always reports one finding and never fixes anything."""
import json, os, sys

argv = sys.argv[1:]
if "--fix" in argv:
    print("Found 1 error (0 fixed, 1 remaining).")
    sys.exit(1)
print(json.dumps([{
    "filename": os.path.abspath("pm/mod.py"),
    "code": "FAKE123",
    "location": {"row": 1},
}]))
sys.exit(1)
'''


def test_the_ruff_lane_leaves_unfixable_findings_for_the_gate(tmp_path, monkeypatch):
    """A finding ruff cannot fix safely stays in the tree: the publication gate
    reports it as blocking and the sync stops, rather than the engine hand-
    editing code ruff would not fix."""
    dst = tmp_path / "dst"
    fork = tmp_path / "fork"
    fork.mkdir()
    _ruff_lane_seeded(str(dst), '"pm/**" = ["FAKE123"]\n')
    _ruff_lane_tree(fork, '"pm/**" = ["FAKE123"]\n')
    stubborn = tmp_path / "stubborn-ruff"
    stubborn.write_text(_FAKE_RUFF_STUBBORN)
    stubborn.chmod(0o755)
    monkeypatch.setattr(updates.forklint, "_ruff_executable", lambda: str(stubborn))

    assert updates._reconcile_fork_ruff_lane(str(dst), str(fork)) == []
    assert "# noqa: FAKE123" in (dst / "pm" / "mod.py").read_text()


def test_the_ruff_lane_no_ops_without_a_fork_checkout(tmp_path):
    dst = tmp_path / "dst"
    dst.mkdir()
    _ruff_lane_seeded(str(dst), '"pm/**" = ["FAKE123"]\n')
    assert updates._reconcile_fork_ruff_lane(str(dst), None) == []


@pytest.mark.skipif(shutil.which("ruff") is None, reason="ruff is not installed")
def test_the_ruff_lane_matches_the_real_ruffs_contract(tmp_path):
    """The fake-ruff tests encode ruff's CLI contract; this one runs the real
    binary so the contract cannot drift unnoticed."""
    dst = tmp_path / "dst"
    fork = tmp_path / "fork"
    fork.mkdir()
    table = "\n"
    _ruff_lane_tree(fork, table)
    _ruff_lane_tree(dst, table, select_body='select = ["RUF100", "PIE807"]\n')
    (dst / "pm").mkdir()
    (dst / "pm" / "mod.py").write_text("x = lambda: {}\n" + "y = 1  # noqa: PIE790\n")

    assert updates._reconcile_fork_ruff_lane(str(dst), str(fork)) == ["pm/mod.py"]
    text = (dst / "pm" / "mod.py").read_text()
    assert "# noqa" not in text


def test_the_ratchet_staging_fails_closed_on_a_base_identical_candidate(tmp_path):
    """A candidate identical to fork main has nothing to commit onto head;
    staging must fail loudly instead of measuring base against itself."""
    fork = _ratchet_fork_with_main(tmp_path)
    dst = tmp_path / "candidate"
    dst.mkdir()
    shutil.copy(str(Path(fork) / "README.md"), str(dst / "README.md"))
    upstream = tmp_path / "upstream"
    upstream.mkdir()
    (upstream / "README.md").write_text("fork main\n")

    with pytest.raises(updates.CodeHealthRatchetError) as exc:
        updates._reconcile_code_health_ratchet(str(dst), fork, str(upstream))
    assert "staging" in str(exc.value)


# ---------------------------------------------------------------------------
# rc.7 gate-stability reconciles
# ---------------------------------------------------------------------------


def test_reconcile_pm_client_slow_worker_exit(tmp_path):
    candidate = tmp_path / "candidate"
    target = candidate / "pm" / "client.py"
    target.parent.mkdir(parents=True)
    target.write_text(
        "def _request():\n"
        "        try:\n"
        "            writer.close()\n"
        "            if process.wait(timeout=5):\n"
        '                raise InstallError("pm", "worker exited unsuccessfully")\n'
        '            receipt.accept_worker_receipt(response.get("receipt"), update_id)\n'
        "            if callback_error is not None:\n"
        "                raise callback_error\n"
        '            return response["result"]\n'
        "        except TimeoutExpired as exc:\n"
        '            exc.add_note("pause_durable timed out waiting for PM worker to exit")\n'
        "            raise\n"
        "        finally:\n"
        "            if monitor is not None:\n"
        "                monitor.join()\n"
        "            if process.poll() is None:\n"
        "                process.terminate()\n"
        "                process.wait(timeout=5)\n",
        encoding="utf-8",
    )
    assert _reconcile_pm_client_slow_worker_exit(str(candidate)) == 1
    updated = target.read_text(encoding="utf-8")
    assert "process.wait(timeout=30)" in updated
    assert "terminate/kill on timeout" not in updated
    assert "TimeoutExpired" in updated
    assert "process.kill()" in updated
    assert _reconcile_pm_client_slow_worker_exit(str(candidate)) == 0


def test_reconcile_update_takeover_watchdog(tmp_path):
    candidate = tmp_path / "candidate"
    target = candidate / "nastech_cli" / "_update_takeover.py"
    target.parent.mkdir(parents=True)
    target.write_text(
        "def main() -> int:\n"
        "    context, result = map(Path, sys.argv[1:3])\n"
        '    request = json.loads(context.read_text(encoding="utf-8-sig"))\n'
        '    sys.path.insert(0, request["root"])\n'
        "    from nastech_agent.compat import install\n"
        "    # ...\n"
        '    request["update_id"] = update_receipt.current_correlation_id()\n'
        "    try:\n"
        "        try:\n"
        "            python, env = prepare(request)\n",
        encoding="utf-8",
    )
    assert _reconcile_update_takeover_watchdog(str(candidate)) == 1
    updated = target.read_text(encoding="utf-8")
    assert "_start_prepare_watchdog" in updated
    assert "Update takeover started." in updated
    assert "faulthandler.dump_traceback" in updated
    assert "_start_prepare_watchdog()" in updated
    assert _reconcile_update_takeover_watchdog(str(candidate)) == 0


def test_reconcile_windows_e2e_open_app_update_churn(tmp_path):
    candidate = tmp_path / "candidate"
    target = candidate / "tests" / "install" / "windows-e2e.ps1"
    target.parent.mkdir(parents=True)
    target.write_text(
        "function Invoke-GuiUpdateDesktopRoute([string]$TargetSha) {\n"
        "\n"
        "    $env:NASTECH_HOME = $NastechHome\n"
        "\n"
        "    # The update becomes available the way it does for a real user: the\n"
        "    # remote's main moves forward. (Install ran against main = OLD.)\n"
        '    Invoke-Git @("-C", $ServeRepo, "update-ref", "refs/heads/main", $TargetSha) | Out-Null\n',
        encoding="utf-8",
    )
    assert _reconcile_windows_e2e_open_app_update_churn(str(candidate)) == 1
    updated = target.read_text(encoding="utf-8")
    assert "Clear-HistoricalInstallerChurn" in updated
    assert "installer-generated state" in updated
    assert _reconcile_windows_e2e_open_app_update_churn(str(candidate)) == 0


def test_reconcile_windows_e2e_mode_a_timeout(tmp_path):
    candidate = tmp_path / "candidate"
    target = candidate / "tests" / "install" / "windows-e2e.ps1"
    target.parent.mkdir(parents=True)
    target.write_text(
        "        # 30 min, not the 10 min default: from v2026.9.24 the app's update\n"
        "        # runs the historical venv->PM takeover plus a full Desktop rebuild\n"
        "        # (9m43s measured), like the 35 min open-app-update wait below.\n"
        '        & $node (Join-Path $AssetsDir "launch-from-spec.mjs") --spec $spec `\n'
        "            --old-sha (Read-State).old --chat-out $chatOut --mock-url $env:NASTECH_E2E_MOCK_URL `\n"
        '            --result (Join-Path $NastechHome ".nastech-update-result.json") `\n'
        "            --expect-sha $TargetSha --repo-dir $InstallDir --timeout-ms 1800000 2>&1 |\n"
        '            ForEach-Object { Write-Host "  pw| $_" }\n',
        encoding="utf-8",
    )
    assert _reconcile_windows_e2e_mode_a_timeout(str(candidate)) == 1
    updated = target.read_text(encoding="utf-8")
    assert "--timeout-ms 2100000" in updated
    assert "--timeout-ms 1800000" not in updated
    assert _reconcile_windows_e2e_mode_a_timeout(str(candidate)) == 0


def test_reconcile_windows_install_update_e2e_timeout(tmp_path):
    candidate = tmp_path / "candidate"
    target = candidate / ".github" / "workflows" / "windows-install-update-e2e.yml"
    target.parent.mkdir(parents=True)
    target.write_text(
        "          # test_crash_cells.py runs its whole journey (install, gateway phase, six crash cells)\n"
        "          # inside one file: ~2,100 s on a normal runner, past 2,400 s on a slow one.\n"
        "          NASTECH_TEST_FILE_TIMEOUT: '3600'\n",
        encoding="utf-8",
    )
    assert _reconcile_windows_install_update_e2e_timeout(str(candidate)) == 1
    updated = target.read_text(encoding="utf-8")
    assert "NASTECH_TEST_FILE_TIMEOUT: '5400'" in updated
    assert "NASTECH_TEST_FILE_TIMEOUT: '3600'" not in updated
    assert _reconcile_windows_install_update_e2e_timeout(str(candidate)) == 0




def test_reconcile_pm_client_worker_wait_test_created(tmp_path):
    candidate = tmp_path / "candidate"
    (candidate / "tests" / "pm").mkdir(parents=True)
    assert _reconcile_pm_client_worker_wait_test(str(candidate)) == 1
    target = candidate / "tests" / "pm" / "test_client_worker_wait.py"
    assert target.is_file()
    text = target.read_text(encoding="utf-8")
    assert "slow_worker_exit_after_result" in text
    assert "prune_cache" in text
    assert _reconcile_pm_client_worker_wait_test(str(candidate)) == 0


def test_reconcile_installer_script_e2e_quiescence(tmp_path):
    candidate = tmp_path / "candidate"
    target = candidate / "tests" / "install" / "installer-script-e2e.sh"
    target.parent.mkdir(parents=True)
    target.write_text(
        "#!/bin/bash\n"
        "# --- update OLD -> HEAD ----------------------------------------------------------\n"
        "\n"
        "step \"advancing served main\"\n"
        "case \"$UPDATE_METHOD\" in\n"
        "  nastech-update)\n"
        "    NASTECH=\"$(source_nastech \"$INSTALL_DIR\")\" || fail \"no installed update command\"\n"
        "    help=\"$(source_build_env \"$NASTECH\" update --help 2>&1)\" || fail \"installed update --help failed: $help\"\n"
        "    build_source_update_command \"$NASTECH\" \"$help\"\n"
        "    rc=0\n"
        "    ;;\n"
        "  desktop-update)\n"
        "    ASSETS=\"$REPO_ROOT/tests/install/e2e-assets\"\n"
        "    SPEC=\"$WORK_ROOT/launch-spec.json\"\n\n"
        "    # A REAL configured provider: the mock inference server (the desktop E2E\n"
        "    echo ok\n"
        "    ;;\n"
        "esac\n",
        encoding="utf-8",
    )
    assert _reconcile_installer_script_e2e_quiescence(str(candidate)) == 1
    updated = target.read_text(encoding="utf-8")
    assert "wait_for_update_quiescence" in updated
    assert "checkout_lock_held" in updated
    assert "timed out waiting for update/build activity to clear before nastech update" in updated
    assert "timed out waiting for update/build activity to clear before nastech desktop capture" in updated
    assert _reconcile_installer_script_e2e_quiescence(str(candidate)) == 0


# ---------------------------------------------------------------------------
# rc.7 gate-stability reconciles
# ---------------------------------------------------------------------------


def test_reconcile_pm_client_slow_worker_exit(tmp_path):
    candidate = tmp_path / "candidate"
    target = candidate / "pm" / "client.py"
    target.parent.mkdir(parents=True)
    target.write_text(
        "def _request():\n"
        "        try:\n"
        "            writer.close()\n"
        "            if process.wait(timeout=5):\n"
        '                raise InstallError("pm", "worker exited unsuccessfully")\n'
        '            receipt.accept_worker_receipt(response.get("receipt"), update_id)\n'
        "            if callback_error is not None:\n"
        "                raise callback_error\n"
        '            return response["result"]\n'
        "        except TimeoutExpired as exc:\n"
        '            exc.add_note("pause_durable timed out waiting for PM worker to exit")\n'
        "            raise\n"
        "        finally:\n"
        "            if monitor is not None:\n"
        "                monitor.join()\n"
        "            if process.poll() is None:\n"
        "                process.terminate()\n"
        "                process.wait(timeout=5)\n",
        encoding="utf-8",
    )
    assert _reconcile_pm_client_slow_worker_exit(str(candidate)) == 1
    updated = target.read_text(encoding="utf-8")
    assert "process.wait(timeout=30)" in updated
    assert "process.kill()" in updated
    assert _reconcile_pm_client_slow_worker_exit(str(candidate)) == 0


def test_reconcile_update_takeover_watchdog(tmp_path):
    candidate = tmp_path / "candidate"
    target = candidate / "nastech_cli" / "_update_takeover.py"
    target.parent.mkdir(parents=True)
    target.write_text(
        "def main() -> int:\n"
        "    context, result = map(Path, sys.argv[1:3])\n"
        '    request = json.loads(context.read_text(encoding="utf-8-sig"))\n'
        '    sys.path.insert(0, request["root"])\n'
        "    from nastech_agent.compat import install\n"
        "    # ...\n"
        '    request["update_id"] = update_receipt.current_correlation_id()\n'
        "    try:\n"
        "        try:\n"
        "            python, env = prepare(request)\n",
        encoding="utf-8",
    )
    assert _reconcile_update_takeover_watchdog(str(candidate)) == 1
    updated = target.read_text(encoding="utf-8")
    assert "_start_prepare_watchdog" in updated
    assert "Update takeover started." in updated
    assert "faulthandler.dump_traceback" in updated
    assert _reconcile_update_takeover_watchdog(str(candidate)) == 0


def test_reconcile_windows_e2e_open_app_update_churn(tmp_path):
    candidate = tmp_path / "candidate"
    target = candidate / "tests" / "install" / "windows-e2e.ps1"
    target.parent.mkdir(parents=True)
    target.write_text(
        "function Invoke-GuiUpdateDesktopRoute([string]$TargetSha) {\n"
        "\n"
        "    $env:NASTECH_HOME = $NastechHome\n"
        "\n"
        "    # The update becomes available the way it does for a real user: the\n"
        "    # remote's main moves forward. (Install ran against main = OLD.)\n"
        '    Invoke-Git @("-C", $ServeRepo, "update-ref", "refs/heads/main", $TargetSha) | Out-Null\n',
        encoding="utf-8",
    )
    assert _reconcile_windows_e2e_open_app_update_churn(str(candidate)) == 1
    updated = target.read_text(encoding="utf-8")
    assert "Clear-HistoricalInstallerChurn" in updated
    assert _reconcile_windows_e2e_open_app_update_churn(str(candidate)) == 0


def test_reconcile_windows_e2e_mode_a_timeout(tmp_path):
    candidate = tmp_path / "candidate"
    target = candidate / "tests" / "install" / "windows-e2e.ps1"
    target.parent.mkdir(parents=True)
    target.write_text(
        "        # 30 min, not the 10 min default: from v2026.9.24 the app's update\n"
        "        # runs the historical venv->PM takeover plus a full Desktop rebuild\n"
        "        # (9m43s measured), like the 35 min open-app-update wait below.\n"
        '        & $node (Join-Path $AssetsDir "launch-from-spec.mjs") --spec $spec `\n'
        "            --old-sha (Read-State).old --chat-out $chatOut --mock-url $env:NASTECH_E2E_MOCK_URL `\n"
        '            --result (Join-Path $NastechHome ".nastech-update-result.json") `\n'
        "            --expect-sha $TargetSha --repo-dir $InstallDir --timeout-ms 1800000 2>&1 |\n"
        '            ForEach-Object { Write-Host "  pw| $_" }\n',
        encoding="utf-8",
    )
    assert _reconcile_windows_e2e_mode_a_timeout(str(candidate)) == 1
    updated = target.read_text(encoding="utf-8")
    assert "--timeout-ms 2100000" in updated
    assert _reconcile_windows_e2e_mode_a_timeout(str(candidate)) == 0


def test_reconcile_windows_install_update_e2e_timeout(tmp_path):
    candidate = tmp_path / "candidate"
    target = candidate / ".github" / "workflows" / "windows-install-update-e2e.yml"
    target.parent.mkdir(parents=True)
    target.write_text(
        "          # test_crash_cells.py runs its whole journey (install, gateway phase, six crash cells)\n"
        "          # inside one file: ~2,100 s on a normal runner, past 2,400 s on a slow one.\n"
        "          NASTECH_TEST_FILE_TIMEOUT: '3600'\n",
        encoding="utf-8",
    )
    assert _reconcile_windows_install_update_e2e_timeout(str(candidate)) == 1
    updated = target.read_text(encoding="utf-8")
    assert "NASTECH_TEST_FILE_TIMEOUT: '5400'" in updated
    assert _reconcile_windows_install_update_e2e_timeout(str(candidate)) == 0




def test_reconcile_pm_client_worker_wait_test_created(tmp_path):
    candidate = tmp_path / "candidate"
    (candidate / "tests" / "pm").mkdir(parents=True)
    assert _reconcile_pm_client_worker_wait_test(str(candidate)) == 1
    target = candidate / "tests" / "pm" / "test_client_worker_wait.py"
    assert target.is_file()
    assert "slow_worker_exit_after_result" in target.read_text(encoding="utf-8")
    assert _reconcile_pm_client_worker_wait_test(str(candidate)) == 0


def test_reconcile_installer_script_e2e_quiescence(tmp_path):
    candidate = tmp_path / "candidate"
    target = candidate / "tests" / "install" / "installer-script-e2e.sh"
    target.parent.mkdir(parents=True)
    target.write_text(
        "#!/bin/bash\n"
        "# --- update OLD -> HEAD ----------------------------------------------------------\n"
        "\n"
        "step \"advancing served main\"\n"
        "case \"$UPDATE_METHOD\" in\n"
        "  nastech-update)\n"
        "    NASTECH=\"$(source_nastech \"$INSTALL_DIR\")\" || fail \"no installed update command\"\n"
        "    help=\"$(source_build_env \"$NASTECH\" update --help 2>&1)\" || fail \"installed update --help failed: $help\"\n"
        "    build_source_update_command \"$NASTECH\" \"$help\"\n"
        "    rc=0\n"
        "    ;;\n"
        "  desktop-update)\n"
        "    ASSETS=\"$REPO_ROOT/tests/install/e2e-assets\"\n"
        "    SPEC=\"$WORK_ROOT/launch-spec.json\"\n\n"
        "    # A REAL configured provider: the mock inference server (the desktop E2E\n"
        "    echo ok\n"
        "    ;;\n"
        "esac\n",
        encoding="utf-8",
    )
    assert _reconcile_installer_script_e2e_quiescence(str(candidate)) == 1
    updated = target.read_text(encoding="utf-8")
    assert "wait_for_update_quiescence" in updated
    assert "checkout_lock_held" in updated
    assert _reconcile_installer_script_e2e_quiescence(str(candidate)) == 0


def test_payload_collision_keeps_the_branded_upstream_payload(tmp_path):
    """A stale fork copy must not drop upstream's eol/bridge correctness fix."""
    rel = "scripts/bundles/payload.py"
    base = (
        "SNAPSHOT_RUNTIME_TREES = ()\n\n\ndef _archive():\n"
        "    CALL = ['git', 'archive']\n\n\ndef snapshot():\n    _archive()\n"
    )
    upstream = (
        "SNAPSHOT = 1\nSNAPSHOT_RUNTIME_TREES = ('scripts/whatsapp-bridge',)\n\n\n"
        "def _archive():\n"
        "    CALL = ['git', '-c', 'core.autocrlf=false', 'archive']\n\n"
        "def snapshot():\n"
        "    with TemporaryDirectory(prefix='nastech-archive-'):\n        _archive()\n"
    )
    fork = (
        "SNAPSHOT = 1\nSNAPSHOT_RUNTIME_TREES = ()\n\n\ndef _archive():\n"
        "    CALL = ['git', 'archive', '--fork-only']\n\n\ndef snapshot():\n    _archive()\n"
    )
    assert _merge_fork_edits(base, upstream, fork)[1] is True
    dst, fork_root, hermes = _merge_tree(tmp_path, upstream, fork, rel=rel, base_text=base)
    reconcile_tree(dst, fork_root=fork_root, upstream_src=hermes)
    text = (Path(dst) / rel).read_text()
    assert text == upstream
    assert "core.autocrlf=false" in text and "nastech-archive-" in text
    assert "--fork-only" not in text


def test_r2_multipart_collision_keeps_the_branded_upstream_download(tmp_path):
    """The fork's pre-rewrite multipart copy must not drop upstream's slot-pool download."""
    rel = "scripts/releases/r2_multipart.py"
    base = (
        "DOWNLOAD_PART_SIZE = 8 * 1024 * 1024\n\n\n"
        "def download_file():\n    return 'old'\n"
    )
    upstream = (
        "DOWNLOAD_PART_SIZE = 16 * 1024 * 1024\n\n\n"
        "def _fetch_chunk_zero():\n    return 'chunk0'\n\n\n"
        "def download_file():\n    return _fetch_chunk_zero()\n"
    )
    fork = (
        "DOWNLOAD_PART_SIZE = 8 * 1024 * 1024\n\n\n"
        "def download_file():\n    return 'fork-stale-download'\n"
    )
    assert _merge_fork_edits(base, upstream, fork)[1] is True
    dst, fork_root, hermes = _merge_tree(tmp_path, upstream, fork, rel=rel, base_text=base)
    reconcile_tree(dst, fork_root=fork_root, upstream_src=hermes)
    text = (Path(dst) / rel).read_text()
    assert text == upstream
    assert "fork-stale-download" not in text


def test_e2e_desktop_core_collision_keeps_the_branded_sharded_shape(tmp_path):
    """The fork's static three-shard copy must not drop upstream's dynamic matrix."""
    rel = ".github/workflows/e2e-desktop-core.yml"
    base = (
        "  core:\n"
        "    name: Desktop core E2E (Linux)\n"
        "    timeout-minutes: 40\n"
    )
    upstream = (
        "  core:\n"
        "    name: Desktop core E2E (Linux, ${{ matrix.shard }}/${{ strategy.job-total }})\n"
        "    timeout-minutes: 30\n"
        "    strategy:\n"
        "      matrix:\n"
        "        shard: ${{ fromJSON(inputs.specs != '' && '[1]' || '[1, 2, 3, 4, 5, 6, 7, 8, 9, 10]') }}\n"
    )
    fork = (
        "  core:\n"
        "    name: Desktop core E2E (Linux)\n"
        "    timeout-minutes: 40\n"
        "    strategy:\n"
        "      matrix:\n"
        "        shard: [1, 2, 3]\n"
    )
    assert _merge_fork_edits(base, upstream, fork)[1] is True
    dst, fork_root, hermes = _merge_tree(tmp_path, upstream, fork, rel=rel, base_text=base)
    reconcile_tree(dst, fork_root=fork_root, upstream_src=hermes)
    text = (Path(dst) / rel).read_text()
    assert text == upstream
    assert "matrix.shard" in text and "timeout-minutes: 30" in text


def test_native_collision_keeps_branded_expanded_first_use_set():
    """Upstream expanded _FIRST_USE_TOOLS (llamacpp engines, Windows signing set).

    The fork's stale copy defers Chromium only; taking it whole would pack the
    engines upstream now leaves to on-demand install.  The branded candidate
    (with the deferral table's unconditional left_out) owns the file.
    """
    rel = "scripts/bundles/native.py"
    ours = (
        '_SIGNED_ON_WINDOWS = frozenset({"chromium"})\n'
        '_FIRST_USE_TOOLS = frozenset({"chromium", "llamacpp-cpu"})\n'
        "left_out = _FIRST_USE_TOOLS\n"
        "def pack_uv_cache_archive():\n"
        "    pass\n"
    )
    theirs = (
        '_FIRST_USE_TOOLS = frozenset({"chromium"})\n'
        "left_out = _FIRST_USE_TOOLS\n"
    )
    assert updates._resolve_owned_plane_whole_file(ours, theirs, rel, ".", BrandingRules()) == ours


def test_waiver_collision_keeps_branded_packaged_bundle_name():
    """Upstream renamed the packaged-bundle leg; the candidate's plan matches the new name."""
    rel = "tests/scripts/test_release_waiver.py"
    ours = 'bundle = f"{signed} / Windows packaged bundle (open-app-update)"\n'
    theirs = 'bundle = f"{signed} / packaged bundle (open-app-update)"\n'
    assert updates._resolve_collision_taking_branded_release_plane(
        ours, theirs, rel, BrandingRules()) == ours


def test_smoke_workflow_collision_keeps_branded_single_job_shape():
    """Upstream collapsed the smoke workflow to one job; the fork's multi-job
    copy (anchors &smoke-env/*smoke-steps) must not hybridize onto it.

    Fork-preferred hunks produced a file with two `jobs:` keys and dangling
    aliases in the PR #280 candidate; the branded single-job shape (with the
    handoff table's env pins already applied candidate-side) owns the file.
    """
    rel = ".github/workflows/desktop-bundle-smoke.yml"
    ours = (
        "env:\n"
        "  RELEASE_CHANNEL_STORE: github\n"
        "  RELEASE_HANDOFF_STORE: github\n"
        "jobs:\n"
        "  smoke:\n"
        "    env:\n"
        "      GH_TOKEN: ${{ github.token }}\n"
        "      PLATFORM: ${{ inputs.platform }}\n"
        "    steps:\n"
        "      - id: validate-target\n"
        "        run: echo ok\n"
    )
    theirs = (
        "jobs:\n"
        "  validate:\n"
        "    steps: []\n"
        "  macos:\n"
        "    env: &smoke-env\n"
        "      GH_TOKEN: ${{ github.token }}\n"
        "    steps: &smoke-steps\n"
        "      - run: echo fork\n"
        "  windows:\n"
        "    steps: *smoke-steps\n"
    )
    assert _resolve_owned_plane_whole_file(ours, theirs, rel, ".", BrandingRules()) == ours


def test_r2_collision_keeps_branded_and_reapplies_fork_deltas(tmp_path):
    """The branded download plane wins; the fork transport layer rides again after it."""
    rel = "scripts/releases/r2.py"
    base = (
        "def signed_request():\n    return 'old'\n\n\n"
        "def read_public_receipt(base, key):\n"
        "    conn.request('GET', parsed.path)\n"
    )
    from hundredways.updates import _HANDOFF_R2_OLD_1

    upstream = (
        "def signed_request():\n    return 'new'\n\n\n"
        "def _wait_for_retry():\n    return True\n\n\n"
        "class _DownloadCancelled(Exception):\n    pass\n\n\n"
        + _HANDOFF_R2_OLD_1 + "\n\n"
        "def download_public_object(base, key, file, headers):\n"
        "    _download_url(public_artifact_url(base, key), file, headers,\n"
        "                  expected_size=1, expected_sha256='x', ranged=True)\n\n\n"
        "def public_url_for(base_url: str, key: str) -> str:\n"
        "    return f\"{base_url.rstrip('/')}/{quote(key, safe='/')}\"\n\n\n"
        'DEFAULT_PUBLIC_URL = "https://nastech-assets.nastechresearch.com"\n'
        "def _copy():\n"
        "    try:\n"
        "        root = ET.fromstring(text)  # noqa: S314 -- release tooling runs on CI's stdlib-only Python; parses our own R2 bucket's API response\n"
        "    except Exception:\n        raise\n"
    )
    fork = (
        "def signed_request():\n    return 'fork-stale'\n\n\n"
        "class OutsideArchive(ValueError):\n    pass\n\n\n"
        "def public_artifact_path(base, archive, url):\n    return url\n"
    )
    assert _merge_fork_edits(base, upstream, fork)[1] is True
    dst, fork_root, hermes = _merge_tree(tmp_path, upstream, fork, rel=rel, base_text=base)
    reconcile_tree(dst, fork_root=fork_root, upstream_src=hermes)
    text = (Path(dst) / rel).read_text()
    assert "def _wait_for_retry(" in text and "class _DownloadCancelled" in text
    assert "class OutsideArchive" in text and "def public_artifact_path(" in text
    assert "parsed.path.replace('%2B', '+')" in text
    assert "safe='/+'" in text and "workers.dev" in text
    assert "noqa: S314" not in text
    assert "fork-stale" not in text
    assert _reconcile_r2_fork_deltas(dst) == []


def test_r2_fork_deltas_fail_closed_without_either_shape(tmp_path):
    """Neither the fork delta nor its branded anchor: refuse instead of shipping r2 bare."""
    rel = "scripts/releases/r2.py"
    path = tmp_path.joinpath(*rel.split("/"))
    path.parent.mkdir(parents=True)
    path.write_text("def signed_request():\n    return 'x'\n", encoding="utf-8")
    with pytest.raises(ValueError, match="re-derive"):
        _reconcile_r2_fork_deltas(str(tmp_path))


def test_validate_installed_collision_keeps_branded_and_reapplies_ld_paths(tmp_path):
    """Upstream's build_validation_env wins; the fork's two LD entries ride again after it."""
    rel = "scripts/termux/validate_installed.py"
    base = (
        "def main():\n"
        "    env = {\n"
        '        "LD_LIBRARY_PATH": ":".join((\n'
        '            str(root / "tools/node" / prefix.relative_to("/") / "lib"),\n'
        '            str(root / "runtime-libs/lib"),\n'
        "        )),\n"
        "    }\n"
    )
    upstream = (
        "def proof_home_dir():\n    pass\n\n\n"
        "def _wait_processes_gone():\n    pass\n\n\n"
        "def build_validation_env(prefix, root, home):\n"
        "    return {\n"
        '        "LD_LIBRARY_PATH": ":".join((\n'
        '            str(root / "tools/node" / prefix.relative_to("/") / "lib"),\n'
        '            str(root / "tools/ffmpeg" / prefix.relative_to("/") / "lib"),\n'
        '            str(root / "runtime-libs/lib"),\n'
        "        )),\n"
        "    }\n"
    )
    fork = (
        "def main():\n"
        "    env = {\n"
        '        "LD_LIBRARY_PATH": ":".join((\n'
        '            str(root / "tools/python" / prefix.relative_to("/") / "lib"),\n'
        '            str(root / "tools/node" / prefix.relative_to("/") / "lib"),\n'
        '            str(root / "runtime-libs/lib"), str(prefix / "lib"),\n'
        "        )),\n"
        "    }\n"
    )
    assert _merge_fork_edits(base, upstream, fork)[1] is True
    dst, fork_root, hermes = _merge_tree(tmp_path, upstream, fork, rel=rel, base_text=base)
    reconcile_tree(dst, fork_root=fork_root, upstream_src=hermes)
    text = (Path(dst) / rel).read_text()
    assert "def build_validation_env" in text and "def proof_home_dir" in text
    assert 'str(root / "tools/python" / prefix.relative_to("/") / "lib")' in text
    assert 'str(root / "runtime-libs/lib"), str(prefix / "lib"),' in text
    assert _reconcile_validate_installed_ld_paths(dst) == []


def test_validate_installed_ld_paths_fail_closed_without_either_shape(tmp_path):
    """No upstream block and no fork entries: refuse instead of shipping the proof env."""
    rel = "scripts/termux/validate_installed.py"
    path = tmp_path.joinpath(*rel.split("/"))
    path.parent.mkdir(parents=True)
    path.write_text("def main():\n    pass\n", encoding="utf-8")
    with pytest.raises(ValueError, match="LD_LIBRARY_PATH"):
        _reconcile_validate_installed_ld_paths(str(tmp_path))


def _marker_collision_text(timeout, extra=""):
    return (
        "MARKER = '.nastech-update-in-progress'\n\n\ndef _protected_pid():\n"
        "    out = subprocess.run(\n        ['powershell', '-Command', 'rows'],\n"
        f"        capture_output=True, text=True, timeout={timeout}, check=True,\n"
        "    ).stdout.splitlines()\n    candidates = []\n" + extra
        + "\n\ndef test_owner():\n    pass\n"
    )


def test_marker_collision_keeps_upstream_owner_pick_and_fork_budget(tmp_path):
    """Upstream's live-owner pick lands, with the fork's runner headroom."""
    rel = "tests/scripts/desktop_update/test_desktop_update_windows_marker.py"
    base = _marker_collision_text(60)
    upstream = _marker_collision_text(
        120, "\n\ndef _live_protected_owner():\n    pass  # start_time_readable\n")
    fork = _marker_collision_text(180)
    assert _merge_fork_edits(base, upstream, fork)[1] is True
    dst, fork_root, hermes = _merge_tree(tmp_path, upstream, fork, rel=rel, base_text=base)
    reconcile_tree(dst, fork_root=fork_root, upstream_src=hermes)
    text = (Path(dst) / rel).read_text()
    assert "_live_protected_owner" in text and "start_time_readable" in text
    assert "nastech-update-in-progress" in text
    assert "timeout=240, check=True" in text and "timeout=120, check=True" not in text


def test_marker_budget_resolution_stays_fail_closed_for_a_fork_test(tmp_path):
    """A future fork-only test must still stop the sync."""
    rel = "tests/scripts/desktop_update/test_desktop_update_windows_marker.py"
    base = _marker_collision_text(60)
    upstream = _marker_collision_text(
        120, "\n\ndef _live_protected_owner():\n    pass  # start_time_readable\n")
    fork = _marker_collision_text(180) + "\n\ndef test_fork_only_regression():\n    pass\n"
    dst, fork_root, hermes = _merge_tree(tmp_path, upstream, fork, rel=rel, base_text=base)
    with pytest.raises(ForkDivergenceMergeError) as excinfo:
        reconcile_tree(dst, fork_root=fork_root, upstream_src=hermes)
    assert rel in str(excinfo.value)


def test_handoff_r2_pinned_read_keeps_upstreams_request_budget(tmp_path):
    """The public handoff read must not drop upstream's per-request time budget.

    Upstream moved ``read_public_receipt`` from a literal 60 s socket timeout to
    ``_effective_timeout(60.0)``.  The fork's ``read_public_text`` is derived from
    that function, so its replacement must carry the new call or a release run
    would wait past the budget a caller already spent on the same request.
    """
    candidate = _handoff_plane_tree(tmp_path)
    assert _reconcile_github_release_handoff_plane(str(candidate))
    text = (candidate / _HANDOFF_R2_REL).read_text(encoding="utf-8")
    read = text[text.index("def read_public_text("):]
    read = read[:read.index("\n\ndef read_public_receipt(")]
    assert "conn = _connection(url, timeout=_effective_timeout(60.0))" in read
    assert "conn = _connection(url, timeout=60.0)" not in read


def test_catalog_ensure_sorted_installed_is_resorted_after_rename(tmp_path):
    rel = "tests/nastech_cli/test_default_plugins_ensure.py"
    path = tmp_path / rel
    path.parent.mkdir(parents=True)
    path.write_text(
        'assert sorted(name for _, name in calls) == ["nastech-security", "langfuse"]\n',
        encoding="utf-8",
    )
    assert _reconcile_catalog_ensure_sorted_installed(str(tmp_path)) == 1
    assert path.read_text(encoding="utf-8") == (
        'assert sorted(name for _, name in calls) == ["langfuse", "nastech-security"]\n'
    )
    assert _reconcile_catalog_ensure_sorted_installed(str(tmp_path)) == 0


def test_browser_log_redaction_keys_are_rebranded(tmp_path):
    rel = "apps/desktop/src/lib/browser-client-log-redaction.ts"
    path = tmp_path / rel
    path.parent.mkdir(parents=True)
    path.write_text(
        "const names = new Set([\n"
        "  'hermessession',\n"
        "  'hermesdashboardsessiontoken',\n"
        "  'xhermessessiontoken',\n"
        "])\n",
        encoding="utf-8",
    )
    assert _reconcile_browser_log_redaction_keys(str(tmp_path)) == 1
    text = path.read_text(encoding="utf-8")
    assert "'nastechsession'" in text
    assert "'nastechdashboardsessiontoken'" in text
    assert "'xnastechsessiontoken'" in text
    assert "hermes" not in text
    assert _reconcile_browser_log_redaction_keys(str(tmp_path)) == 0


def test_shared_named_export_blocks_are_resorted_after_rename():
    text = (
        "export { NASTECH_CLOUD_MANAGED, isNastechCloudUrl } from './nastech-cloud'\n"
        "export {\n"
        "  BROWSER_NATIVE_DIAL,\n"
        "  buildNastechWebSocketUrl,\n"
        "  type GatewayAuthMode,\n"
        "  type NastechWebSocketUrlOptions,\n"
        "  isGatewayReauthRequired,\n"
        "  normalizeBasePath,\n"
        "} from './websocket-url'\n"
        "export { gamma, alpha } from './unbranded'\n"
    )
    updated = _sort_brand_named_export_blocks(text)
    assert "export { isNastechCloudUrl, NASTECH_CLOUD_MANAGED }" in updated
    assert updated.index("isGatewayReauthRequired") < updated.index("type NastechWebSocketUrlOptions")
    # Blocks without a branded name are not this rule's business.
    assert "export { gamma, alpha } from './unbranded'" in updated
    assert _sort_brand_named_export_blocks(updated) == updated


def test_ui_tui_import_blocks_are_resorted_after_rename():
    text = (
        "import { tmpdir } from 'node:os'\n"
        "import { join } from 'node:path'\n"
        "\n"
        "import {\n"
        "  renderSync,\n"
        "  Text,\n"
        "} from '@nastech/ink'\n"
        "import { useStore } from '@nanostores/react'\n"
        "import { useEffect } from 'react'\n"
        "\n"
        "import { t } from '../i18n/runtime.js'\n"
    )
    updated = _sort_brand_import_statements(text)
    lines = updated.splitlines()
    assert lines.index("import { useStore } from '@nanostores/react'") == 3
    # Multi-line statements travel whole, groups stay separated by the blank line.
    assert "} from '@nastech/ink'" in updated
    assert updated.index("'react'") > updated.index("'@nastech/ink'")
    assert updated.index("../i18n/runtime.js") > updated.index("'react'")
    assert _sort_brand_import_statements(updated) == updated


def test_desktop_import_blocks_are_resorted_to_the_lint_order(tmp_path):
    """Desktop files sorted under the fork's warn-level rule must meet the error-level order."""
    text = (
        "import { NastechGateway } from '@/nastech'\n"
        "import { McpTestResult } from '@/lib/mcp'\n"
        "import {\n"
        "  NASTECH_CLOUD_MANAGED,\n"
        "  isNastechCloudUrl,\n"
        "} from '@/lib/cloud'\n"
    )
    updated = _sort_brand_named_import_blocks(_sort_brand_import_statements(text))
    lines = updated.splitlines()
    assert lines.index("} from '@/lib/cloud'") == 3
    assert lines.index("import { McpTestResult } from '@/lib/mcp'") == 4
    assert lines.index("import { NastechGateway } from '@/nastech'") == 5
    assert updated.index("isNastechCloudUrl") < updated.index("NASTECH_CLOUD_MANAGED")
    assert _sort_brand_named_import_blocks(
        _sort_brand_import_statements(updated)) == updated
    # The reconcile walks only the desktop tree and is idempotent.
    target = tmp_path / "apps/desktop/src/x.ts"
    target.parent.mkdir(parents=True)
    target.write_text(text, encoding="utf-8")
    assert _reconcile_desktop_import_order(str(tmp_path)) == ["apps/desktop/src/x.ts"]
    assert _reconcile_desktop_import_order(str(tmp_path)) == []


def test_import_sorter_skips_from_less_import_lines_without_stalling():
    """A template-embedded ``import json, sys`` line starts a run the sorter cannot read.

    The run parser finds no ``from`` clause before the blank line, marks the
    run unclean, and must emit the line and move on -- retrying the same line
    forever hung the CI pipeline at full CPU in this loop.
    """
    text = (
        "const script = `\n"
        "import json, sys\n"
        "\n"
        "print(sys.argv)\n"
        "`\n"
        "import { b } from './b'\n"
        "import { a } from './a'\n"
    )
    updated = _sort_brand_import_statements(text)
    assert "import json, sys" in updated
    assert updated.index("'./a'") < updated.index("'./b'")
    assert _sort_brand_import_statements(updated) == updated


def test_named_import_blocks_sort_by_local_name():
    """Perfectionist sorts named imports by the local binding name.

    ``setWorkspaceScope as publishWorkspaceScope`` orders by its alias, not
    its imported name -- the alias is what the lint error names.
    """
    text = (
        "import {\n"
        "  setWorkspaceOwnerLabel,\n"
        "  setWorkspaceScope as publishWorkspaceScope,\n"
        "} from '@/components/pane-shell/workspace-scope'\n"
    )
    updated = _sort_brand_named_import_blocks(text)
    assert updated.index("publishWorkspaceScope") < updated.index("setWorkspaceOwnerLabel")
    assert _sort_brand_named_import_blocks(updated) == updated


def test_workflow_with_duplicates_dedupe_identical_and_fail_on_differing(tmp_path):
    """A replay-unioned duplicate input dies; a genuine conflict stops the sync."""
    rel = ".github/workflows/stable-release.yml"
    path = tmp_path.joinpath(*rel.split("/"))
    path.parent.mkdir(parents=True)
    path.write_text(
        "jobs:\n"
        "  candidates:\n"
        "    uses: ./.github/workflows/desktop-bundled-release.yml\n"
        "    with:\n"
        "      skip-signed: true\n"
        "      tag: ${{ needs.admit.outputs.tag }}\n"
        "      skip-tests: true\n"
        "      skip-signed: true\n",
        encoding="utf-8",
    )
    assert _reconcile_workflow_with_duplicates(str(tmp_path)) == [rel]
    text = path.read_text(encoding="utf-8")
    assert text.count("skip-signed: true") == 1
    assert _reconcile_workflow_with_duplicates(str(tmp_path)) == []
    path.write_text(
        "jobs:\n"
        "  candidates:\n"
        "    with:\n"
        "      skip-signed: true\n"
        "      skip-signed: ${{ inputs.lane }}\n",
        encoding="utf-8",
    )
    with pytest.raises(ValueError, match="differing"):
        _reconcile_workflow_with_duplicates(str(tmp_path))


def test_canary_e2e_manual_only_strips_workflow_run_trigger(tmp_path):
    """Canary E2E is manual-only upstream; the chained trigger must not survive."""
    rel = ".github/workflows/canary-e2e.yml"
    path = tmp_path.joinpath(*rel.split("/"))
    path.parent.mkdir(parents=True)
    path.write_text(
        "on:\n"
        "  workflow_run:\n"
        "    workflows: ['Canary Release']\n"
        "    types: [completed]\n"
        "  workflow_dispatch:\n"
        "    inputs:\n"
        "      commit:\n"
        "        default: ''\n",
        encoding="utf-8",
    )
    assert _reconcile_e2e_manual_only_triggers(str(tmp_path)) == [rel]
    text = path.read_text(encoding="utf-8")
    assert "workflow_run:" not in text and "workflow_dispatch:" in text
    assert _reconcile_e2e_manual_only_triggers(str(tmp_path)) == []


def test_kanban_worker_argv_sorted_expectation_is_repaired(tmp_path):
    """sorted() can never equal a bootstrap-first literal; accept only the sorted form."""
    rel = "tests/nastech_cli/test_kanban_worker_argv.py"
    path = tmp_path.joinpath(*rel.split("/"))
    path.parent.mkdir(parents=True)
    path.write_text(
        'assert sorted(p.name for p in workspace.iterdir()) == ["nastech_bootstrap.py", "inspect.py"]\n',
        encoding="utf-8",
    )
    assert _reconcile_kanban_worker_argv_sorted_expectation(str(tmp_path)) == [rel]
    assert '== ["inspect.py", "nastech_bootstrap.py"]' in path.read_text(encoding="utf-8")
    assert _reconcile_kanban_worker_argv_sorted_expectation(str(tmp_path)) == []


def test_codeql_trusted_pins_repin_branding_only_changes(tmp_path):
    """A branded body re-pins; a genuinely diverged body stops the sync."""
    import hashlib

    def stub_hash(source: str, name: str) -> str:
        node = next(n for n in ast.walk(ast.parse(source))
                    if getattr(n, "name", None) == name)
        return hashlib.sha256(ast.dump(node).encode()).hexdigest()

    upstream_body = "def get_profile_dir(name):\n    return hermes_home() / name\n"
    pin = stub_hash(upstream_body, "get_profile_dir")

    def tree(root: Path, body: str) -> Path:
        mod = root / "nastech_cli" / "profiles.py"
        mod.parent.mkdir(parents=True, exist_ok=True)
        mod.write_text(body, encoding="utf-8")
        return mod

    candidate = tmp_path / "candidate"
    upstream = tmp_path / "upstream"
    tree(candidate, "def get_profile_dir(name):\n    return nastech_home() / name\n")
    up_mod = upstream / "hermes_cli" / "profiles.py"
    up_mod.parent.mkdir(parents=True, exist_ok=True)
    up_mod.write_text(upstream_body, encoding="utf-8")
    checker = candidate / "scripts" / "ci" / "check_codeql_trusted_functions.py"
    checker.parent.mkdir(parents=True, exist_ok=True)
    checker.write_text(
        "import ast, hashlib\n"
        "def code_hash(source, name):\n"
        "    for node in ast.walk(ast.parse(source)):\n"
        "        if getattr(node, 'name', None) == name:\n"
        "            return hashlib.sha256(ast.dump(node).encode()).hexdigest()\n"
        "    return None\n",
        encoding="utf-8",
    )
    pin_path = candidate / ".github" / "codeql" / "trusted-functions.json"
    pin_path.parent.mkdir(parents=True, exist_ok=True)
    pin_path.write_text(json.dumps(
        {"trusted": [{"file": "nastech_cli/profiles.py", "name": "get_profile_dir",
                      "trusted_for": "x", "sha256": pin}]}), encoding="utf-8")

    assert _reconcile_codeql_trusted_pins(
        str(candidate), str(upstream), BrandingRules()) == [
        ".github/codeql/trusted-functions.json"]
    assert json.loads(pin_path.read_text(encoding="utf-8"))["trusted"][0]["sha256"] != pin
    assert _reconcile_codeql_trusted_pins(
        str(candidate), str(upstream), BrandingRules()) == []

    tree(candidate, "def get_profile_dir(name):\n    return evil_home() / name\n")
    pin_path.write_text(json.dumps(
        {"trusted": [{"file": "nastech_cli/profiles.py", "name": "get_profile_dir",
                      "trusted_for": "x", "sha256": pin}]}), encoding="utf-8")
    with pytest.raises(ValueError, match="not the branded form"):
        _reconcile_codeql_trusted_pins(str(candidate), str(upstream), BrandingRules())


def test_commit_claim_trust_boundary_strips_sizes_and_pins_receipt_cache(tmp_path):
    """Commit jobs upload only their claim artifact; receipt jobs never write cache."""
    rel = ".github/workflows/desktop-bundled-release.yml"
    path = tmp_path.joinpath(*rel.split("/"))
    path.parent.mkdir(parents=True)
    path.write_text(
        "jobs:\n"
        "  build-darwin-arm64-commit:\n"
        "    steps:\n"
        "      - name: Upload artifact sizes\n"
        "        uses: actions/upload-artifact@v7\n"
        "        with:\n"
        "          name: sizes\n"
        "      - name: Upload commit claim artifacts for staging\n"
        "        id: commit_artifact\n"
        "        uses: actions/upload-artifact@v7\n"
        "  stage-receipt-darwin-arm64:\n"
        "    environment: release-signing\n"
        "    steps:\n"
        "      - uses: actions/checkout@v7\n",
        encoding="utf-8",
    )
    assert _reconcile_commit_claim_trust_boundary(str(tmp_path)) == [rel]
    text = path.read_text(encoding="utf-8")
    assert "Upload artifact sizes" not in text
    assert "    cache-mode: read\n" in text
    assert _reconcile_commit_claim_trust_boundary(str(tmp_path)) == []


def test_native_chromium_deferral_applies_on_all_targets(tmp_path):
    """Chromium stays out of every bundle until first use, not only on macOS."""
    rel = "scripts/bundles/native.py"
    path = tmp_path.joinpath(*rel.split("/"))
    path.parent.mkdir(parents=True)
    path.write_text(
        '_FIRST_USE_TOOLS = frozenset({"chromium"})\n'
        '_SIGNED_ON_WINDOWS = frozenset({"chromium"})\n'
        '    left_out = _FIRST_USE_TOOLS - _SIGNED_ON_WINDOWS if target.startswith("win32-") else _FIRST_USE_TOOLS\n',
        encoding="utf-8",
    )
    assert _reconcile_native_chromium_deferral(str(tmp_path)) == [rel]
    assert "left_out = _FIRST_USE_TOOLS\n" in path.read_text(encoding="utf-8")
    assert _reconcile_native_chromium_deferral(str(tmp_path)) == []


def test_handoff_env_pins_after_replay_restore_fork_env_blocks(tmp_path):
    """The replay restores fork env blocks without the pin; re-pin them."""
    bundled = tmp_path / ".github" / "workflows" / "desktop-bundled-release.yml"
    bundled.parent.mkdir(parents=True)
    bundled.write_text(
        "env:\n"
        "  RELEASE_CHANNEL_STORE: github\n"
        "  # The handoff plane (each leg's packages, blockmaps and receipts) uses the\n"
        "  # default R2 store. A GitHub-Releases handoff 404s on asset upload and leaves\n"
        "  # releases with zero assets.\n"
        "  RELEASE_CLAIM_TAG: ${{ inputs.claim-tag }}\n"
        "jobs:\n"
        "  stage-commit-win32-x64:\n"
        "    env:\n"
        "      TARGET: win32-x64\n"
        "    steps:\n"
        "      - run: python -m scripts.releases.handoff stage --channel-request x\n",
        encoding="utf-8",
    )
    smoke = tmp_path / ".github" / "workflows" / "desktop-bundle-smoke.yml"
    smoke.write_text(
        "env:\n"
        "  RELEASE_CHANNEL_STORE: github\n"
        "  # Handoff reads use the default R2 store, the same plane the release legs write.\n"
        "jobs:\n"
        "  smoke:\n"
        "    steps:\n"
        "      - run: python -m scripts.releases.handoff fetch --public-base \"$PUBLIC_BASE\" \"${args[@]}\"\n",
        encoding="utf-8",
    )
    changed = _reconcile_handoff_env_pins_after_replay(str(tmp_path))
    assert set(changed) == {
        ".github/workflows/desktop-bundled-release.yml",
        ".github/workflows/desktop-bundle-smoke.yml",
    }
    assert "RELEASE_HANDOFF_STORE: github" in bundled.read_text(encoding="utf-8")
    assert "      GH_TOKEN: ${{ github.token }}\n" in bundled.read_text(encoding="utf-8")
    assert "RELEASE_HANDOFF_STORE: github" in smoke.read_text(encoding="utf-8")
    assert "--public-base" not in smoke.read_text(encoding="utf-8")
    assert _reconcile_handoff_env_pins_after_replay(str(tmp_path)) == []


def test_release_artifacts_download_helpers_port_upstream_block(tmp_path):
    """The fork file gains upstream's urllib helpers; only the R2 branch routes there."""
    rel = "scripts/bundles/release_artifacts.py"
    path = tmp_path.joinpath(*rel.split("/"))
    path.parent.mkdir(parents=True)
    path.write_text(
        "import urllib.request\n"
        "from dataclasses import dataclass\n"
        "from typing import Iterable\n"
        "from scripts.releases.stable import read_admitted_candidate, accepted_smoke_results, validate_candidates\n"
        "def release_channel(tag):\n"
        "    return \"stable\"\n"
        "def materialize(manifest, root, *, public_base):\n"
        "    from scripts.releases.handoff import store\n"
        "    chosen = store(public_base)\n"
        "    for item in manifest['files']:\n"
        "        key = 'k'\n"
        "        chosen.download_public_object(public_base, key, root / relative,\n"
        "                                      expected_size=item[\"size\"], expected_sha256=item[\"sha256\"])\n",
        encoding="utf-8",
    )
    assert _reconcile_release_artifacts_download_helpers(str(tmp_path)) == [rel]
    text = path.read_text(encoding="utf-8")
    assert "def _download_verified_artifact(" in text
    assert "def _verify_public_head_size(" in text
    assert "def _pointer_publisher(" in text
    assert "if chosen is gh_transport:" in text
    assert "from scripts.releases import gh_transport" in text
    assert _reconcile_release_artifacts_download_helpers(str(tmp_path)) == []


def test_release_artifacts_helpers_with_lint_comment_are_accepted(tmp_path):
    """The fork's helpers carry a lint annotation on one line; that is not a move.

    Pipeline run 48658701165 failed closed: the fork file's feed-verification
    helpers match upstream's verbatim except a ``health: allow F821`` suffix on
    the sha512 line, which the verbatim check read as "helpers have moved".
    Present helper definitions are the acceptance test, not byte identity.
    """
    rel = "scripts/bundles/release_artifacts.py"
    path = tmp_path.joinpath(*rel.split("/"))
    path.parent.mkdir(parents=True)
    path.write_text(
        "import http.client\n"
        "import ssl\n"
        "import time\n"
        "import urllib.error\n"
        "import urllib.request\n"
        "from collections.abc import Callable\n"
        "from dataclasses import dataclass, field\n"
        "from urllib.parse import unquote, urlsplit\n"
        "def _download_verified_artifact(*args):\n"
        "    pass\n"
        "def _sha512_base64(file):\n"
        "    return base64.b64encode(hashlib.file_digest(file.open('rb'), 'sha512').digest()).decode('ascii')  # health: allow F821 -- inherited verbatim from upstream\n"
        "def _verify_blockmap_size(artifact):\n"
        "    pass\n"
        "def _require_feed_entry(feed_name, entries, artifact):\n"
        "    pass\n"
        "def _verify_mac_feed_dmg(root, package, dmg, *, expect_feed):\n"
        "    pass\n"
        "def _verify_macos_dmg(root, arch, package, expected_team, *, expect_feed):\n"
        "    pass\n"
        "def materialize(manifest, root, *, public_base):\n"
        "    if chosen is gh_transport:\n"
        "        pass\n",
        encoding="utf-8",
    )
    assert _reconcile_release_artifacts_download_helpers(str(tmp_path)) == []
    assert _reconcile_release_artifacts_download_helpers(str(tmp_path)) == []


def test_desktop_overview_link_expectation_follows_the_branded_fixture(tmp_path):
    """The pane names the button by the fixture href's host+path; the expectation must too."""
    rel = "apps/desktop/src/app/redesign/overview-pane.test.tsx"
    path = tmp_path.joinpath(*rel.split("/"))
    path.parent.mkdir(parents=True)
    path.write_text(
        "expect(within(items).getByRole('button', { name: /nastechresearch\\.github\\.io\\/release/ })).toBeTruthy()\n"
        "const url = 'Review https://nastechresearch.github.io/nastech-agent/release before shipping.'\n",
        encoding="utf-8",
    )
    assert _reconcile_desktop_overview_link_expectation(str(tmp_path)) == [rel]
    updated = path.read_text(encoding="utf-8")
    assert r"/nastechresearch\.github\.io\/nastech-agent\/release/" in updated
    assert _reconcile_desktop_overview_link_expectation(str(tmp_path)) == []


def test_floating_promise_sites_are_voided(tmp_path):
    sites = {
        "web/src/lib/use-learn-handoff.ts": "    getController().enqueue(seed);\n",
        "web/src/pages/McpPage.tsx": "    loadServers().finally(() => setLoading(false));\n",
        "web/src/pages/SkillsPage.tsx": "    navigate(target, { state: learnState });\n",
        "ui-tui/src/__tests__/inkPluginCardReconnect.test.tsx": "    lifecycle.resumeById('s')\n",
        "ui-tui/src/__tests__/submitExactRegistryName.test.tsx": "      submission.submit(text)\n",
        "ui-tui/src/app/slash/commands/display.ts": (
            "      ctx.gateway.rpc<ConfigSetResponse>('config.set', { key: 'indicator', value }).then(\n"
        ),
        "web/src/pages/ChatPage.tsx": (
            "    },\n"
            "  }, [\n"
            "    hasActivated, channel, clearReconnectTimer, learnHandoff,\n"
            "  ]);\n"
        ),
    }
    for rel, content in sites.items():
        path = tmp_path / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
    changed = _reconcile_floating_promise_sites(str(tmp_path))
    assert set(changed) == set(sites)
    for rel in sites:
        assert "void " in (tmp_path / rel).read_text(encoding="utf-8") or "eslint-disable" in (
            tmp_path / rel
        ).read_text(encoding="utf-8"), rel
    chat = (tmp_path / "web/src/pages/ChatPage.tsx").read_text(encoding="utf-8")
    assert "    // eslint-disable-next-line react-hooks/exhaustive-deps\n  }, [" in chat
    assert _reconcile_floating_promise_sites(str(tmp_path)) == []


def test_pm_wire_write_resilience_is_restored(tmp_path):
    worker = tmp_path / "pm" / "worker.py"
    client = tmp_path / "pm" / "client.py"
    worker.parent.mkdir(parents=True)
    worker.write_text(
        "import json\n"
        "\n"
        "def _serve(request, receive, wire, pause):\n"
        "    def send(data):\n"
        '        wire.write(json.dumps({"id": request["id"], **data}) + "\\n")\n',
        encoding="utf-8",
    )
    client.write_text(
        "import json\n"
        "\n"
        "def _exchange(process, message, *, callbacks, pause_event):\n"
        "    def send(data):\n"
        '            writer.write(json.dumps({"id": request_id, "cancel": cancelled, **data}) + "\\n")\n'
        "            writer.flush()\n",
        encoding="utf-8",
    )
    changed = _reconcile_pm_wire_write_resilience(str(tmp_path))
    assert set(changed) == {"pm/worker.py", "pm/client.py"}
    worker_text = worker.read_text(encoding="utf-8")
    client_text = client.read_text(encoding="utf-8")
    assert "def _write_json_line" in worker_text
    assert "    import os\n" in worker_text
    assert "PM worker wire write failed" in worker_text
    assert "_write_json_line(wire.fileno(), message)" in worker_text
    assert "PM client wire write failed" in client_text
    assert "_write_json_line(writer.fileno(), message)" in client_text
    compile(worker_text, str(worker), "exec")
    compile(client_text, str(client), "exec")
    assert _reconcile_pm_wire_write_resilience(str(tmp_path)) == []


def test_ci_budgets_js_legs_are_added(tmp_path):
    path = tmp_path / "scripts" / "ci" / "ci_budgets.json"
    path.parent.mkdir(parents=True)
    path.write_text(
        '{\n  "budgets": [\n'
        '    { "pattern": "JS & TS checks (*/*)", "max_s": 270 },\n'
        '    { "pattern": "Catalog tests", "max_s": 430 }\n'
        "  ]\n}\n",
        encoding="utf-8",
    )
    assert _reconcile_ci_budgets_js_legs(str(tmp_path)) == ["scripts/ci/ci_budgets.json"]
    text = path.read_text(encoding="utf-8")
    assert '"JS & TS checks (workspace)"' in text
    assert '"JS & TS checks (ui-*)"' in text
    assert _reconcile_ci_budgets_js_legs(str(tmp_path)) == []


def test_js_check_skip_is_contained_at_both_spawns(tmp_path):
    test_rel = "tests-js/run-workspace-checks.test.mjs"
    script_rel = ".github/scripts/run-workspace-checks.mjs"
    test_path = tmp_path / test_rel
    script_path = tmp_path / script_rel
    test_path.parent.mkdir(parents=True)
    script_path.parent.mkdir(parents=True)
    test_path.write_text(
        "const env = Object.fromEntries(Object.entries(process.env).filter(([name]) => name !== 'GITHUB_ACTIONS'))\n",
        encoding="utf-8",
    )
    script_path.write_text(
        "    const child = spawn(PNPM, ['--dir', unit.pkg, 'run', unit.script, ...unit.args], {\n"
        "      // Buffer, and do not inherit. Children that share one stdout\n"
        "      // interleave their lines, and a failure is then hard to read.\n"
        "      stdio: ['ignore', 'pipe', 'pipe'],\n"
        "      shell: process.platform === 'win32',\n"
        "    })\n",
        encoding="utf-8",
    )
    changed = _reconcile_js_check_skip_containment(str(tmp_path))
    assert set(changed) == {test_rel, script_rel}
    assert "name !== 'JS_CHECK_SKIP'" in test_path.read_text(encoding="utf-8")
    script_text = script_path.read_text(encoding="utf-8")
    assert "delete env.JS_CHECK_SKIP" in script_text
    assert "      env,\n" in script_text
    assert _reconcile_js_check_skip_containment(str(tmp_path)) == []


def test_desktop_workflow_canary_tags_are_modernized(tmp_path):
    rel = ".github/workflows/desktop-bundled-release.yml"
    path = tmp_path / rel
    path.parent.mkdir(parents=True)
    path.write_text(
        "        description: 'Release tag to bundle (vX.Y.Z or vX.Y.Z+canary.YYYYMMDDTHHMMSSZ). Must exist on the repo.'\n"
        '            \'\') [[ "$TAG" == *+canary.* ]] || { echo \'Use Stable Release for stable tags\' >&2; exit 1; } ;;\n'
        "            v[0-9]*.[0-9]*.[0-9]*+canary.20[0-9][0-9][0-9][0-9][0-9][0-9]T[0-9][0-9][0-9][0-9][0-9][0-9]Z)\n"
        '              echo "::error::\'$TAG\' is not a release tag (vX.Y.Z or vX.Y.Z+canary.YYYYMMDDTHHMMSSZ)"\n'
        "            *+canary.*)\n"
        '          instant = dt.datetime.strptime(sys.argv[1].split("+canary.", 1)[1], "%Y%m%dT%H%M%SZ").replace(tzinfo=dt.UTC)\n'
        '          if ($env:NASTECH_PAYLOAD_TAG -notlike "*+canary.*") {\n'
        '          [[ "$NASTECH_PAYLOAD_TAG" == *+canary.* ]]\n'
        "      && contains(inputs.tag, '+canary.')\n",
        encoding="utf-8",
    )
    assert _reconcile_desktop_workflow_canary_tags(str(tmp_path)) == [rel]
    text = path.read_text(encoding="utf-8")
    assert "+canary" not in text
    assert '[[ "$TAG" == canary.* ]]' in text
    assert "canary.20[0-9][0-9][0-9][0-9][0-9][0-9]T[0-9][0-9][0-9][0-9][0-9][0-9]Z-v[0-9]*" in text
    assert 'split(".", 1)[1].split("-", 1)[0]' in text
    assert '-notlike "canary.*"' in text
    assert "startsWith(inputs.tag, 'canary.')" in text
    assert _reconcile_desktop_workflow_canary_tags(str(tmp_path)) == []


def test_desktop_smoke_controller_ref_is_guarded(tmp_path):
    rel = ".github/workflows/desktop-bundle-smoke.yml"
    path = tmp_path / rel
    path.parent.mkdir(parents=True)
    path.write_text(
        "          ref: ${{ github.event_name == 'workflow_dispatch' && github.sha "
        "|| inputs.channel-build != '' && inputs.controller-sha || inputs.sha }}\n",
        encoding="utf-8",
    )
    assert _reconcile_desktop_smoke_controller_ref(str(tmp_path)) == [rel]
    text = path.read_text(encoding="utf-8")
    assert "(inputs.channel-build != '' || startsWith(inputs.tag, 'commit.')) && inputs.controller-sha" in text
    assert _reconcile_desktop_smoke_controller_ref(str(tmp_path)) == []


def test_desktop_workflow_notary_preflight_follows_key_write(tmp_path):
    rel = ".github/workflows/desktop-bundled-release.yml"
    path = tmp_path / rel
    path.parent.mkdir(parents=True)
    anchor = (
        "          printf '%s\\n' \"$APPLE_API_KEY_P8\" > \"$RUNNER_TEMP/apple-api-key.p8\"\n"
        '          echo "APPLE_API_KEY=$RUNNER_TEMP/apple-api-key.p8" >> "$GITHUB_ENV"\n'
    )
    path.write_text(
        "      - name: Write App Store Connect key for notarytool\n"
        + anchor
        + "\n"
        "      - name: Select Xcode 26 for the macOS 26 layered icon\n",
        encoding="utf-8",
    )
    assert _reconcile_desktop_workflow_notary_preflight(str(tmp_path)) == [rel]
    text = path.read_text(encoding="utf-8")
    assert anchor + "\n      - name: Verify App Store Connect credentials for notarytool\n" in text
    assert "check_macos_notary_auth" in text
    assert "APPLE_API_KEY_ID: ${{ secrets.APPLE_API_KEY_ID }}" in text
    assert "APPLE_API_KEY:" not in text.split("Verify App Store Connect")[1].split("run:")[0]
    assert _reconcile_desktop_workflow_notary_preflight(str(tmp_path)) == []


def test_pnpm_lock_final_sync_repairs_the_replayed_lock(tmp_path):
    """After the replay, the lock is re-derived from the final manifests.

    The dst lock below is the fork's lock (eslint root records, fork
    override values) sitting under branded manifests, with the workspace
    file already replay-merged (fork pins present, upstream values for
    the rest).  The final sync must return oxlint root records, the
    workspace's override values with the pins in lockfile style, and the
    branded package records the fork lock lacks.
    """
    import yaml

    dst = tmp_path / "candidate"
    upstream = tmp_path / "upstream"
    desktop = dst / "apps" / "desktop"
    desktop.mkdir(parents=True)
    upstream.mkdir(parents=True)
    (dst / "package.json").write_text(json.dumps({
        "devDependencies": {"oxlint": "1.94.0", "typescript": "5.9.3"},
    }))
    (desktop / "package.json").write_text(json.dumps({
        "dependencies": {"@playwright/test": "1.65.0"},
    }))
    (dst / "pnpm-workspace.yaml").write_text(
        "overrides:\n"
        "  lodash: 4.17.21\n"
        "  dompurify: 3.5.0\n"
        "  'glob@>=9': 14.0.3\n"
        "  'minimatch@>=7': 11.0.4\n",
        encoding="utf-8",
    )
    (dst / "pnpm-lock.yaml").write_text(_LOCK_ROOT_FORK, encoding="utf-8")
    (upstream / "pnpm-lock.yaml").write_text(_LOCK_ROOT_UPSTREAM, encoding="utf-8")

    changed = _reconcile_pnpm_lock_final_sync(
        str(dst), str(upstream), BrandingRules())
    assert changed == ["pnpm-lock.yaml"]
    text = (dst / "pnpm-lock.yaml").read_text(encoding="utf-8")
    doc = yaml.safe_load(text)
    assert set(doc["importers"]["."]["devDependencies"]) == {"oxlint", "typescript"}
    assert doc["overrides"]["dompurify"] == "3.5.0"
    assert doc["overrides"]["glob@>=9"] == "14.0.3"
    assert "  glob@>=9: 14.0.3" in text
    assert "oxlint@1.94.0" in doc["packages"]
    assert "glob@14.0.3" in doc["packages"]
    # Idempotent on its own output.
    assert _reconcile_pnpm_lock_final_sync(
        str(dst), str(upstream), BrandingRules()) == []


def test_pnpm_lock_final_sync_repoints_ui_digest_at_fork_tarball(tmp_path):
    """The final sync must not leave upstream's ui digest under the fork's key.

    Branding renames ``@nous-research/ui`` to the fork scope, whose tarball
    has different bytes and therefore a different integrity.  Restoring
    package records from the branded upstream lock puts upstream's digest
    back under the fork's key (the earlier ui-integrity pass already ran),
    and a frozen install then fails integrity.  The final sync repoints
    the digest at the fork's published tarball as its last act.
    """
    version = sorted(_NASTECH_UI_INTEGRITY)[-1]
    expected = _NASTECH_UI_INTEGRITY[version]
    dst = tmp_path / "candidate"
    upstream = tmp_path / "upstream"
    dst.mkdir(parents=True)
    upstream.mkdir(parents=True)
    (dst / "package.json").write_text(json.dumps({
        "devDependencies": {"@nastech-research/ui": version},
    }))
    lock_template = (
        "lockfileVersion: '9.0'\n"
        "\n"
        "importers:\n"
        "  .:\n"
        "    devDependencies:\n"
        "      '@{scope}/ui':\n"
        f"        specifier: {version}\n"
        f"        version: {version}\n"
        "\n"
        "packages:\n"
        "  '@{scope}/ui@{version}':\n"
        "    resolution: {integrity: sha512-AAAAAAAA}\n"
        "\n"
        "snapshots:\n"
        "  '@{scope}/ui@{version}':\n"
    )
    (upstream / "pnpm-lock.yaml").write_text(
        lock_template.replace("{scope}", "nous-research").replace("{version}", version),
        encoding="utf-8")
    (dst / "pnpm-lock.yaml").write_text(
        lock_template.replace("{scope}", "nastech-research").replace("{version}", version),
        encoding="utf-8")

    changed = _reconcile_pnpm_lock_final_sync(
        str(dst), str(upstream), BrandingRules())
    assert changed == ["pnpm-lock.yaml"]
    text = (dst / "pnpm-lock.yaml").read_text(encoding="utf-8")
    assert "sha512-AAAAAAAA" not in text
    assert expected in text
    # Idempotent on its own output.
    assert _reconcile_pnpm_lock_final_sync(
        str(dst), str(upstream), BrandingRules()) == []


def test_pnpm_lock_sync_judges_entries_by_the_override_effective_specifier(tmp_path):
    """An exact-name workspace override IS the recorded specifier.

    The branded manifest declares dompurify 3.5.0; the final workspace
    overrides it to the fork's 3.4.17.  pnpm records 3.4.17 in the lock,
    so a fork entry carrying 3.4.17 is already coherent and must be kept,
    while a branded 3.5.0 entry must be rewritten to the effective value
    (its package record for 3.4.17 already rides along in the merge).
    """
    import yaml

    desktop = tmp_path / "apps" / "desktop"
    desktop.mkdir(parents=True)
    (desktop / "package.json").write_text(json.dumps({
        "dependencies": {"dompurify": "3.5.0"},
    }))
    (tmp_path / "pnpm-workspace.yaml").write_text(
        "overrides:\n  dompurify: 3.4.17\n", encoding="utf-8")

    def lock_with(specifier, version, package_version):
        return (
            "lockfileVersion: '9.0'\n\n"
            "importers:\n"
            "  apps/desktop:\n"
            "    dependencies:\n"
            "      dompurify:\n"
            f"        specifier: {specifier}\n"
            f"        version: {version}\n"
            "\n"
            "packages:\n\n"
            f"  dompurify@{package_version}:\n"
            "    resolution: {integrity: sha512-x}\n"
            "\n"
            "snapshots:\n\n"
            f"  dompurify@{package_version}:\n"
        )

    ours = lock_with("3.5.0", "3.5.0", "3.5.0")

    kept = _sync_lockfile_importers_to_manifests(
        str(tmp_path), lock_with("3.4.17", "3.4.17", "3.4.17"), ours)
    assert kept is not None
    assert "specifier: 3.4.17" in kept
    assert yaml.safe_load(kept)["overrides"] == {"dompurify": "3.4.17"}

    rewritten_merged = lock_with("3.5.0", "3.5.0", "3.4.17")
    rewritten = _sync_lockfile_importers_to_manifests(
        str(tmp_path), rewritten_merged, ours)
    assert rewritten is not None
    doc = yaml.safe_load(rewritten)
    entry = doc["importers"]["apps/desktop"]["dependencies"]["dompurify"]
    assert entry == {"specifier": "3.4.17", "version": "3.4.17"}
    assert "dompurify@3.4.17" in doc["packages"]


def test_owned_plane_fork_superset_of_upstream_helper_wins(tmp_path):
    """The fork now carries upstream's helper plus its own local function.

    A stale ``fork_absent`` anchor for the helper must not fail the sync when
    the fork already synced that helper: the fork side is still the winner
    because it carries the extra local fix.
    """
    rules = BrandingRules()
    rel = "scripts/check_tool_discovery.py"
    ours = (
        "def main():\n    return None\n\n"
        "def module_registers_tools():\n    return None\n"
    )
    theirs = ours + "\n\ndef unreached_registrations():\n    return []\n"
    assert _resolve_owned_plane_whole_file(ours, theirs, rel, str(tmp_path), rules) == theirs


def test_owned_plane_payload_upstream_signed_artifact_fix_wins(tmp_path):
    """The fork synced the snapshot anchors but still lacks upstream's mirror fix."""
    rules = BrandingRules()
    rel = "scripts/bundles/payload.py"
    ours = (
        "INERT_SNAPSHOT_DIRS = ()\n"
        'SNAPSHOT_RUNTIME_TREES = ("scripts/whatsapp-bridge",)\n'
        '["git", "-c", "core.autocrlf=false"]\n'
        "def snapshot():\n"
        "    from pm.artifact_mirror import resolve_artifacts\n"
        "    return resolve_artifacts()\n"
    )
    theirs = (
        "INERT_SNAPSHOT_DIRS = ()\n"
        'SNAPSHOT_RUNTIME_TREES = ("scripts/whatsapp-bridge",)\n'
        '["git", "-c", "core.autocrlf=false"]\n'
        "def snapshot():\n"
        "    return lock.artifacts()\n"
    )
    assert _resolve_owned_plane_whole_file(ours, theirs, rel, str(tmp_path), rules) == ours


def test_fork_preferred_windows_commit_outcome_repairs_hybrid_symbols():
    """A fork-preferred hunk merge can keep upstream after_start body but drop
    the matching signature/import when the fork side wins other hunks. Repair
    the hybrid so the ratchet does not see a fork-authored F821.
    """
    rel = "tests/scripts/desktop_update/test_desktop_update_windows_commit_outcome.py"
    broken = (
        "import os\n"
        "import subprocess\n"
        "from pathlib import Path\n"
        "\n"
        "def _handoff(tmp_path: Path, *args: str, verify: str = 'pass\\n', timeout: int = 300, prepare=None, **env: str):\n"
        "    if after_start is not None:\n"
        "        after_start(home, proc)\n"
        "    return None\n"
        "\n"
        "def test_r6():\n"
        "    proc = subprocess.Popen([sys.executable, '-c', _TIMED_CHECKOUT_HOLDER])\n"
    )
    fixed = updates._repair_fork_preferred_windows_commit_outcome(broken, rel)
    assert "after_start=None" in fixed
    assert "\nimport sys\n" in fixed
    assert fixed.count("\nimport sys\n") == 1
    assert updates._repair_fork_preferred_windows_commit_outcome(broken, "tests/other.py") == broken
    clean = broken.replace("prepare=None, **env: str)", "prepare=None, after_start=None, **env: str)", 1).replace(
        "import subprocess\n", "import subprocess\nimport sys\n", 1)
    assert updates._repair_fork_preferred_windows_commit_outcome(clean, rel) == clean


def test_owned_plane_bundle_smoke_upstream_single_job_test_wins(tmp_path):
    """The fork synced the handoff helper but still carries the old smoke shape."""
    rules = BrandingRules()
    rel = "tests/ci/test_desktop_bundle_smoke.py"
    ours = (
        "from tests.ci.desktop_release_roles import workflow_jobs\n"
        "def handoff_env():\n    return {}\n\n"
        "def transport_env():\n    return {}\n\n"
        "def test_smoke():\n"
        "    assert 'validate-target'\n"
    )
    theirs = (
        "def handoff_env():\n    return {}\n\n"
        "def transport_env():\n    return {}\n\n"
        "def test_smoke():\n"
        "    assert 'validate'\n"
    )
    assert _resolve_owned_plane_whole_file(ours, theirs, rel, str(tmp_path), rules) == ours
