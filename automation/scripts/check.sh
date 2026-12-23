#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../.."
export PYTHONPATH="$PWD/automation/src:$PWD/lab"
python -m unittest discover -s tests/offline
python -m unittest discover -s automation/tests
python -m unittest discover -s lab
python design/tools/check_campus.py
python design/tools/capacity_planner.py --check
python configurations/generators/gen_dc_underlay.py --check
python configurations/generators/gen_wan_dc.py --check
python configurations/generators/generate_policies.py --check
python lab/validate_services.py
python -m tvi_automation.auto_provision --offline --all
python -m tvi_automation.acceptance
