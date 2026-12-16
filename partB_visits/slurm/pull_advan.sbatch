#!/bin/bash
# Pull Advan Weekly Patterns Plus from Dewey, filter to CT+NY fitness POIs, build the panel.
# Submit from ~/pf_gym on the login node:
#   (API key is read from ~/.dewey_key, chmod 600; never write it into this file)
#   sbatch --export=ALL,PROJECT=prj_XXXX slurm/pull_advan.sbatch
# MODE=filtered (default): the Dewey project is already filtered to CT/NY + fitness NAICS -> one download.
# MODE=national: unfiltered national project -> download, stage and delete raw one month at a time.
#SBATCH --job-name=advan_pull
#SBATCH --partition=mbacourse
#SBATCH --cpus-per-task=4
#SBATCH --mem=24G
#SBATCH --time=04:00:00
#SBATCH --output=_out/logs/%x_%j.log
set -euo pipefail
cd "${SLURM_SUBMIT_DIR:-$HOME/pf_gym}"
export DEWEY_API_KEY=${DEWEY_API_KEY:-$(cat ~/.dewey_key)}
: "${PROJECT:?set PROJECT=prj_...}"
START=${START:-2023-01-01}
END=${END:-$(date +%Y-%m-%d)}
MODE=${MODE:-filtered}
# First python that can import duckdb: compute nodes' /usr/bin/python3 (3.9, duckdb 1.4.5 in ~/.local);
# the login node's python3 is 3.11 without duckdb, so fall back to the course venv there.
PY=
for c in /usr/bin/python3 $HOME/venv/bin/python; do
  if "$c" -c 'import duckdb' 2>/dev/null; then PY=$c; break; fi
done
: "${PY:?no python with duckdb found}"
echo "$(date '+%F %T') host=$(hostname) PY=$PY MODE=$MODE START=$START END=$END"

if [ "$MODE" = national ]; then
  m=$START
  while [[ "$m" < "$END" ]]; do
    last=$(date -d "$m +1 month -1 day" +%Y-%m-%d)
    if [ ! -e "data/stage/_done_$m" ]; then   # resumable: rerun the job if it hits the 4 h limit
      $PY src/b1_dewey_download.py "$PROJECT" --after "$m" --before "$last" --workers 8 --out data/raw/advan
      $PY src/b2_stage_advan.py data/raw/advan data/stage --delete-raw
      touch "data/stage/_done_$m"
    fi
    m=$(date -d "$m +1 month" +%Y-%m-%d)
  done
else
  $PY src/b1_dewey_download.py "$PROJECT" --after "$START" --workers 8 --out data/raw/advan
  $PY src/b2_stage_advan.py data/raw/advan data/stage
fi
$PY src/b3_build_visits.py data/stage data/clean --start "$START"
