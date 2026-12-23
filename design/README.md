# Design inputs

[gen_design.py](tools/gen_design.py) defines the site allocations and link endpoints. Run it before rebuilding the diagrams. The [access policy](policies/access-policy.csv) is maintained separately.

```bash
python design/tools/gen_design.py
python design/tools/gen_diagram.py
python design/tools/gen_physical.py
python design/tools/check_campus.py
python design/tools/capacity_planner.py
```

Review the resulting [link map](addressing/link-map.csv), [address allocations](addressing/ip-plan.csv), [capacity](capacity/capacity-2030.md) and [availability assumptions](capacity/backbone-availability.md). Regenerate dependent [templates](../configurations/README.md) after topology changes.
