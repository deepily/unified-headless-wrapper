#!/usr/bin/env bash
# row428_pip_builder_clone_setup.sh — make, or check, the kernel builder's clone of
# planning-is-prompting (PiP) on the test VM (row 428 of "Outstanding actions"; the convention
# parity spec's amendment of 2026-12-21, row 420: the builder writes PiP's side of the port in a
# clone of its own, on a branch of its own; details 373 and 374 of batches/stage-6-details.md).
#
#   row428_pip_builder_clone_setup.sh <base branch>     make the clone, cut the port's branch, then check
#   row428_pip_builder_clone_setup.sh --check [<path>]  check an existing clone; exit 1 on any failure
#   row428_pip_builder_clone_setup.sh --self-test       both, on a bare repository in a temporary folder
#
# <base branch> is PiP's working branch as GitHub holds it on the day of the run. It is given by
# hand and has no default, because PiP's working branch is renamed with each version.
#
# Environment (all optional): PIP_CLONE_PATH, where the clone is made and checked (default
# /mnt/lupin-data/planning-is-prompting-kernel); PIP_REMOTE, the address cloned (default
# https://github.com/deepily/planning-is-prompting); PIP_PORT_DATE, the date in the branch's name
# (default today in the application's time zone, US East Coast, as YYYY.MM.DD).
#
# What "made" means, as ruled and as logged:
#   - a full clone of PiP's repository beside the deployed copy, which is never written
#   - one local branch, wip-kernel-<YYYY.MM.DD>-planning-is-prompting-port, cut from the base
#     branch as the remote holds it at that moment; the base branch itself is not kept as a local
#     branch, so no commit can be made on it here
#   - the base branch's name and commit recorded in the clone's own git configuration
#     (lupin.kernelPortBaseBranch, lupin.kernelPortBaseCommit), and printed for BUILD.md
#
# Zero tokens. Making refuses a path that already exists and deletes nothing. Nothing is pushed:
# the first push of the port's branch is the builder's, on Rick's word, and proves the credential.
# Nothing of the port's branch is merged into PiP's working branch without Rick's word.

set -u
default_path="/mnt/lupin-data/planning-is-prompting-kernel"
default_remote="https://github.com/deepily/planning-is-prompting"
deployed_copy="/mnt/lupin-data/planning-is-prompting"
pinned_checkout="$HOME/.lupin/planning-is-prompting"
branch_pattern='^wip-kernel-[0-9]{4}\.[0-9]{2}\.[0-9]{2}-planning-is-prompting-port$'
remote="${PIP_REMOTE:-$default_remote}"

get_port_branch_name() { echo "wip-kernel-${PIP_PORT_DATE:-$(TZ=America/New_York date +%Y.%m.%d)}-planning-is-prompting-port"; }

# One repository under its several addresses: the trailing ".git" and "/" dropped, the ssh form read as https.
normalize_address() { echo "$1" | sed -E 's#^git@github\.com:#https://github.com/#; s#\.git/?$##; s#/$##'; }

make_clone() {   # $1 = path, $2 = remote, $3 = base branch
  local base_commit port_branch
  [ -e "$1" ] && { echo "refused: $1 exists" >&2; return 2; }
  base_commit="$(git ls-remote --heads "$2" "refs/heads/$3" 2>/dev/null | cut -f1)"
  [ -n "$base_commit" ] || { echo "refused: $2 holds no branch named $3" >&2; return 2; }
  port_branch="$(get_port_branch_name)"
  echo "$port_branch" | grep -q -E "$branch_pattern" || { echo "refused: $port_branch is not a port branch's name" >&2; return 2; }
  git clone --quiet --branch "$3" "$2" "$1" || return 2
  git -C "$1" checkout --quiet --no-track -b "$port_branch" "$base_commit" || return 2
  git -C "$1" branch --quiet -D "$3" || return 2
  git -C "$1" config lupin.kernelPortBaseBranch "$3"
  git -C "$1" config lupin.kernelPortBaseCommit "$base_commit"
  echo "made: $1"
  echo "branch: $port_branch"
  echo "base: $3 at $base_commit   (for BUILD.md: the commit the port starts from)"
}

check_clone() {  # $1 = path, $2 = remote; prints one line per check
  local failed=0 base_branch base_commit
  line() { printf '%-44s %s\n' "$1" "$2"; [ "$2" = ok ] || failed=1; }
  verdict() { if "$@" >/dev/null 2>&1; then echo ok; else echo FAILS; fi; }
  line is_a_git_checkout "$(verdict git -C "$1" rev-parse --git-dir)"
  [ $failed = 0 ] || return 1
  base_branch="$(git -C "$1" config lupin.kernelPortBaseBranch)"
  base_commit="$(git -C "$1" config lupin.kernelPortBaseCommit)"
  line origin_is_the_repository_named "$(verdict test "$(normalize_address "$(git -C "$1" remote get-url origin)")" = "$(normalize_address "$2")")"
  line not_the_deployed_copy "$(verdict test "$(realpath "$1")" != "$(realpath -m "$deployed_copy")")"
  line not_the_kernels_pinned_checkout "$(verdict test "$(realpath "$1")" != "$(realpath -m "$pinned_checkout")")"
  line on_a_port_branch "$(git -C "$1" rev-parse --abbrev-ref HEAD | grep -q -E "$branch_pattern" && echo ok || echo FAILS)"
  line a_full_clone "$(verdict test "$(git -C "$1" rev-parse --is-shallow-repository)" = false)"
  line sparse_checkout_off "$(verdict test "$(git -C "$1" config core.sparseCheckout || echo false)" != true)"
  line base_branch_and_commit_recorded "$( [ -n "$base_branch" ] && echo "$base_commit" | grep -q -E '^[0-9a-f]{40}$' && echo ok || echo FAILS)"
  line port_branch_descends_from_base "$(verdict git -C "$1" merge-base --is-ancestor "${base_commit:-absent}" HEAD)"
  line working_branch_is_not_local "$( [ -n "$base_branch" ] && ! git -C "$1" show-ref --verify --quiet "refs/heads/$base_branch" && echo ok || echo FAILS)"
  line commit_identity_is_noreply "$(git -C "$1" config user.email | grep -q '@users\.noreply\.github\.com$' && echo ok || echo FAILS)"
  return $failed
}

self_test() {
  local tmp failures=0; tmp="$(mktemp -d)"; trap "rm -rf '$tmp'" EXIT
  expect() { if [ "$2" = "$3" ]; then echo "ok    $1"; else echo "FAIL  $1 (expected $2, got $3)"; failures=$((failures+1)); fi; }
  export GIT_CONFIG_GLOBAL="$tmp/gitconfig" HOME="$tmp/home"; mkdir -p "$HOME"
  git config --global user.name deepily; git config --global user.email "1+deepily@users.noreply.github.com"
  git config --global init.defaultBranch main
  local origin="$tmp/origin.git" seed="$tmp/seed" clone="$tmp/planning-is-prompting-kernel" base="wip-v9.9.9-2027.01.01-tracking" port
  git init --quiet --bare "$origin"; git clone --quiet "$origin" "$seed" 2>/dev/null
  echo one > "$seed/README.md"; git -C "$seed" add README.md; git -C "$seed" commit --quiet -m one; git -C "$seed" push --quiet origin HEAD:main
  git -C "$seed" checkout --quiet -b "$base"; echo two >> "$seed/README.md"; git -C "$seed" commit --quiet -am two; git -C "$seed" push --quiet origin "$base"
  local base_commit; base_commit="$(git -C "$seed" rev-parse HEAD)"
  port="$(get_port_branch_name)"

  make_clone "$clone" "$origin" no-such-branch 2>/dev/null; expect "a base branch the remote does not hold is refused" 2 $?
  expect "and nothing is left at the path" 1 "$( [ -e "$clone" ] && echo 0 || echo 1)"
  make_clone "$clone" "$origin" "$base" >/dev/null; expect "make succeeds" 0 $?
  check_clone "$clone" "$origin" >/dev/null; expect "a made clone passes the check" 0 $?
  expect "the port's branch is checked out" "$port" "$(git -C "$clone" rev-parse --abbrev-ref HEAD)"
  expect "it is cut at the base branch's commit" "$base_commit" "$(git -C "$clone" rev-parse HEAD)"
  expect "the base commit is recorded" "$base_commit" "$(git -C "$clone" config lupin.kernelPortBaseCommit)"
  expect "the port's branch is the only local branch" "$port" "$(git -C "$clone" for-each-ref --format='%(refname:short)' refs/heads)"
  expect "the port's branch tracks nothing, so a bare push cannot reach the working branch" "" "$(git -C "$clone" config "branch.$port.merge")"
  expect "the tree is clean" 0 "$(git -C "$clone" status --porcelain | wc -l)"
  make_clone "$clone" "$origin" "$base" 2>/dev/null; expect "making over an existing path is refused" 2 $?
  echo three >> "$clone/README.md"; git -C "$clone" commit --quiet -am three
  check_clone "$clone" "$origin" >/dev/null; expect "a commit on the port's branch still passes" 0 $?
  check_clone "$clone" "$tmp/another.git" >/dev/null; expect "another origin fails" 1 $?
  check_clone "$clone" "$origin/" >/dev/null; expect "the same origin with a trailing slash passes" 0 $?
  expect "the ssh form of an address reads as the https form" "$default_remote" "$(normalize_address git@github.com:deepily/planning-is-prompting.git)"
  git -C "$clone" branch --quiet "$base" "$base_commit"; check_clone "$clone" "$origin" >/dev/null; expect "a local working branch fails" 1 $?
  git -C "$clone" branch --quiet -D "$base"
  git -C "$clone" checkout --quiet -b some-other-branch; check_clone "$clone" "$origin" >/dev/null; expect "another branch checked out fails" 1 $?
  git -C "$clone" checkout --quiet "$port"; git -C "$clone" branch --quiet -D some-other-branch
  git -C "$clone" config lupin.kernelPortBaseCommit ""; check_clone "$clone" "$origin" >/dev/null; expect "a base commit not recorded fails" 1 $?
  git -C "$clone" config lupin.kernelPortBaseCommit "$base_commit"
  git -C "$clone" config user.email rick@example.com; check_clone "$clone" "$origin" >/dev/null; expect "a real email address fails" 1 $?
  git -C "$clone" config --unset user.email
  git -C "$clone" config core.sparseCheckout true; check_clone "$clone" "$origin" >/dev/null; expect "sparse checkout switched on fails" 1 $?
  git -C "$clone" config --unset core.sparseCheckout
  check_clone "$clone" "$origin" >/dev/null; expect "the clone passes again after the trials" 0 $?
  git clone --quiet --depth 1 --branch "$base" "file://$origin" "$tmp/shallow"; check_clone "$tmp/shallow" "$origin" >/dev/null; expect "a shallow clone made by hand fails" 1 $?
  check_clone "$tmp/absent" "$origin" >/dev/null; expect "a path that is no checkout fails" 1 $?
  PIP_PORT_DATE="tomorrow" make_clone "$tmp/misnamed" "$origin" "$base" 2>/dev/null; expect "a date that is no date is refused" 2 $?
  echo "self-test: $failures failed"; [ "$failures" = 0 ]
}

case "${1:-}" in
  --self-test) self_test ;;
  --check)     path="${2:-${PIP_CLONE_PATH:-$default_path}}"
               check_clone "$(cd "$path" 2>/dev/null && pwd || echo "$path")" "$remote" ;;
  ""|-*)       echo "usage: row428_pip_builder_clone_setup.sh <base branch> | --check [<path>] | --self-test" >&2; exit 2 ;;
  *)           path="${PIP_CLONE_PATH:-$default_path}"
               make_clone "$path" "$remote" "$1" || exit 2
               check_clone "$(cd "$path" && pwd)" "$remote" ;;
esac
