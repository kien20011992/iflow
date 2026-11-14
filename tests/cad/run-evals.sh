#!/usr/bin/env bash
# tests/cad/run-evals.sh [claude plugin eval flags] — the paid checks for the cad
# plugin. Runs the behaviour cases in plugins/cad/evals/ against this working
# tree's plugins/cad, then builds review.html beside the run's report.html. Every argument is passed on:
#   tests/cad/run-evals.sh --runs 1                  one run per case
#   tests/cad/run-evals.sh --runs 1 --case cad-brief one case
# Exits with the eval's own status (1 when a case scored below the threshold).
set -u
root="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$root" || exit 2

# --trust-plugin: the plugin is this repo's own; do not pass it again.
# --scaffold: five cases build a fixture project. --allow-tools: the cases
# write the project file. --keep-temp: review.py reads each run's trace from there.
claude plugin eval plugins/cad --trust-plugin --scaffold --allow-tools Write Edit \
  --ablation none --no-publish --keep-temp "$@"
status=$?

latest=$(ls -d plugins/cad/evals/results/*/ 2> /dev/null | tail -1)
if [ -n "$latest" ] && [ -f "${latest}aggregate-result.json" ]; then
  python3 tests/cad/review.py "${latest}aggregate-result.json"
else
  echo "no result to review under plugins/cad/evals/results/" >&2
fi
exit $status
