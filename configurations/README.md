# Configuration sources

| Directory | Purpose |
| --- | --- |
| [devices](devices/) | Twenty sanitized startup exports, including both ISP routers. Hanoi switches were captured on 21 December and the remaining devices on 23 December 2026. Descriptions and comments have been normalized. |
| [intended](intended/) | WAN and ISP templates derived from the link map |
| [policies](policies/) | Per-site preparation, attachment and rollback stages |
| [services](services/) | Linux server bundles for the HQ pair |
| [datacenter](datacenter/) | Separate vEOS fabric design and IOSv underlay lab |
| [l2-security](l2-security/) | Access switch controls and an isolated static binding example |

Run these from the project root to detect drift without rewriting files.

```bash
python configurations/generators/gen_wan_dc.py --check
python configurations/generators/gen_dc_underlay.py --check
python configurations/generators/generate_policies.py --check
```

Omitting `--check` regenerates the corresponding templates. Review the diff before deployment. The [secret renderer](generators/render_secrets.py) prompts for a private lab key and writes local copies under `rendered/`. The device exports remain separate from generator output.
