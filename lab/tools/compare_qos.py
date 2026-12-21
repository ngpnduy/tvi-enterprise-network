"""Summarize three consecutive T10 receiver runs in A, FIFO, LLQ order."""
import argparse
import json
from pathlib import Path
from statistics import mean


def compare(lines):
    runs = {}
    for line in lines:
        if not line.lstrip().startswith("{"):
            continue
        row = json.loads(line)
        ports = runs.setdefault(row["run"], {})
        port = row["port"]
        if port in ports or not 0 <= row["received"] <= row["sent"] or row["sent"] <= 0:
            raise ValueError("Duplicate port or invalid packet counts")
        ports[port] = row
    if len(runs) != 3:
        raise ValueError("Expected exactly three distinct runs in A/B/C order")
    voice = {16384, 16385, 16386}
    result = {}
    for stage, (run, ports) in zip(("A", "B_FIFO", "C_LLQ"), runs.items()):
        expected = voice | {5004}
        if stage != "A":
            expected.add(5201)
        if set(ports) != expected:
            raise ValueError(f"Unexpected or missing flows for {stage}")
        groups = {"voice": voice, "video": {5004}}
        if 5201 in ports:
            groups["bulk"] = {5201}
        summary = {"run": run}
        for name, keys in groups.items():
            rows = [ports[p] for p in keys]
            sent = sum(r["sent"] for r in rows)
            received = sum(r["received"] for r in rows)
            metrics = {"sent": sent, "received": received,
                       "loss_pct": round(100 * (sent - received) / sent, 3)}
            for key in ("extra_delay_avg_ms", "extra_delay_p95_ms", "jitter_ms"):
                metrics["mean_flow_" + key] = (round(mean(r[key] for r in rows), 3)
                                                if all(r["received"] and r.get(key) is not None for r in rows) else None)
            metrics["sum_flow_payload_mbps"] = (round(sum(r["payload_mbps"] for r in rows), 6)
                                                   if all(r.get("payload_mbps") is not None for r in rows) else None)
            metrics["dscp_seen"] = sorted({v for r in rows for v in r.get("dscp_seen", [])})
            summary[name] = metrics
        result[stage] = summary
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("log", type=Path)
    args = parser.parse_args()
    try:
        print(json.dumps(compare(args.log.read_text().splitlines()), indent=2))
    except (ValueError, KeyError, TypeError, OSError) as exc:
        parser.error(str(exc))
