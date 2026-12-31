#!/usr/bin/env bash
# Run the test VM tier and keep its log under io/tmp (row 283 of planning's Outstanding actions).
#
# The log's first line says what the run is a run of: the commit and whether the tree was clean,
# written before pytest's own output. pytest's -rsx prints the reason of every skip and every
# expected failure. The reconnect test, which restarts the server on port 8000, is left out
# unless --with-reconnect is given; any other argument goes to pytest as it is.
#
# Usage: src/uhw_kernel/run-testvm-regression.sh [--with-reconnect] [pytest arguments...]
set -u

package_dir="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
repository="$( git -C "$package_dir" rev-parse --show-toplevel )"
commit="$( git -C "$repository" rev-parse --short HEAD )"
changed_paths="$( git -C "$repository" status --porcelain | wc -l )"

deselect=( --deselect tests/test_reconnect_testvm.py )
if [ "${1:-}" = "--with-reconnect" ]; then deselect=(); shift; fi

if [ "$changed_paths" -eq 0 ]; then tree="clean"; else tree="dirty, $changed_paths changed paths"; fi
log="$repository/io/tmp/maria-testvm-regression-$commit.log"
mkdir -p "$( dirname "$log" )"

# pytest's folders go under the home: the box's next rule will refuse a worktree under /tmp.
mkdir -p -m 700 "$HOME/.uhw-test-tmp"
export PYTEST_DEBUG_TEMPROOT="$HOME/.uhw-test-tmp"

{
    echo "Test VM run of commit $commit, tree $tree, started $( date '+%Y-%m-%d %H:%M %Z' )"
    cd "$package_dir" && env -u PYTHONPATH "$repository/.venv/bin/python" -m pytest tests/ -m testvm -v -rsx -p no:cacheprovider "${deselect[@]}" "$@"
} > "$log" 2>&1
status=$?

echo "log: $log"
head -1 "$log"
tail -1 "$log"
exit $status
