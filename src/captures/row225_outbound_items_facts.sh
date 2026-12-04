#!/usr/bin/env bash
# Rows 225 and 227: the host facts the narrative of 2026-12-03 states, zero tokens, read-only.
# Run on the test VM from the planning checkout. Prints names and counts only; no account value is read or printed.
set -u
here="$( cd "$( dirname "$0" )/../.." && pwd )"
lupin="${1:-/mnt/lupin-data/lupin}"
build="$here/src/uhw_kernel/BUILD.md"

count_items() {   # numbered items under "### Owed to planning" of the entry whose heading begins with $1
  awk -v head="## $1" '
    index( $0, head ) == 1 { entry = 1; next }
    entry && /^## /        { exit }
    entry && /^### Owed to planning/ { owed = 1; next }
    entry && owed && /^### / { exit }
    entry && owed && /^[0-9]+\. / { n++ }
    END { print n + 0 }' "$build"
}

echo "builder_items_entry_2026-12-02_20:40          $( count_items '2026-12-02 20:40' )"
echo "builder_items_entry_2026-12-02_23:40          $( count_items '2026-12-02 23:40' )"
echo "test_account_variable_names_exported          $( grep -o '^[[:space:]]*export LUPIN_TEST[A-Z_]*' ~/.bashrc | sed 's/.*export //' | sort -u | tr '\n' ' ' )"
echo "test_account_variable_names_commented_out     $( grep -o '^[[:space:]]*#.*export LUPIN_TEST[A-Z_]*' ~/.bashrc | sed 's/.*export //' | sort -u | tr '\n' ' ' )"
echo "lupin_listener_reads_variable                 $( grep -c 'LUPIN_TEST_INTERACTIVE_MOCK_JOBS_EMAIL' "$lupin/src/cosa/agents/utils/proxy_agents/base_config.py" ) mentions of the mock-jobs pair, $( grep -c '"LUPIN_TEST_EMAIL"' "$lupin/src/cosa/agents/utils/proxy_agents/base_config.py" ) of LUPIN_TEST_EMAIL"
echo "deployed_tree_head                            $( git -C "$lupin" rev-parse --short=10 HEAD )"
echo "deployed_tree_worktrees_registered            $( ls "$lupin/.git/worktrees" 2>/dev/null | wc -l )"
echo "deployed_tree_worktrees_of_the_kernel         $( git -C "$lupin" worktree list --porcelain | grep -c '^worktree .*/\.lupin/kernel/worktrees/' )"
echo "deployed_tree_worktrees_locked                $( git -C "$lupin" worktree list --porcelain | grep -c '^locked' )"
echo "deployed_tree_worktrees_prunable              $( git -C "$lupin" worktree list --porcelain | grep -c '^prunable' )"
echo "viewer_io_scope_root_line                     $( grep -n 'os.path.join( cu.get_project_root(), "io" )' "$lupin/src/cosa/rest/routers/docs_files.py" | cut -d: -f1 | tr '\n' ' ' )"
echo "documents_splainer_line                       $( grep -n '^kernel voice out documents' "$lupin/src/conf/lupin-app-splainer.ini" | cut -d: -f1 )"
echo "documents_splainer_says_auto_uploads          $( grep -c '^kernel voice out documents.*uploads when they are not' "$lupin/src/conf/lupin-app-splainer.ini" )"
echo "documents_value_in_lupin_file                 $( grep '^kernel voice out documents' "$lupin/src/conf/lupin-app.ini" | sed 's/.*= *//' )"
echo "lupin_abbreviations_masked_by_substring       $( grep -c 'text = text.replace( abbreviation, abbreviation.replace( "\.", _MASK ) )' "$lupin/src/cosa/agents/dm_tutor/sentences.py" )"
echo "settings_list_holds_post_timeout              $( python3 "$here/src/captures/t15_kernel_settings_for_lupin_files.py" --lupin "$lupin" --block 'Lupin: Testing' 2>/dev/null | grep -c 'kernel lupin post timeout seconds' )"
echo "settings_check                                $( python3 "$here/src/captures/t15_kernel_settings_for_lupin_files.py" --check --lupin "$lupin" --block 'Lupin: Testing' 2>/dev/null | tail -1 )"
echo "kernel_posted_results_line                    $( grep -n '^POSTED_RESULTS' "$here/src/uhw_kernel/session.py" | cut -c1-60 )"
echo "turn_end_reference_tests_in_the_spec          $( sed -n '280,340p' "$here/src/rnd/v0.0.1/specs/2026.11.10-t15-turn-end-policy-spec.md" | grep -c '^def test_' )"
