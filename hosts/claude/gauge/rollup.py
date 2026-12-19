"""Roll joined spend records up by any dimensions, per host, in the host's own unit."""

from __future__ import annotations

from collections import defaultdict

HOSTS = ("claude", "copilot", "codex")
HOST_NAMES = {"claude": "Claude Code", "copilot": "Copilot CLI", "codex": "Codex"}
DIMS = ("project", "activity", "release", "spec", "slice", "host", "model", "agent",
        "skill", "session", "month")
DEFAULT_BY = ("project", "activity")
UNATTRIBUTED = "unattributed"


def value(rec: dict, dim: str) -> str:
    raw = (rec.get("at") or "")[:7] or None if dim == "month" else rec.get(dim)
    if dim == "agent" and raw is None and rec.get("priced") != "remainder":
        return "main"  # cost.py: null agent is the main agent, except on a remainder
    return raw if isinstance(raw, str) and raw else UNATTRIBUTED


def _shares(recs: list, key: str, total: float) -> dict:
    sums = defaultdict(float)
    for r in recs:
        sums[r.get(key) or "none"] += r["amount"]
    return {k: round(v / total, 4) for k, v in sorted(sums.items(), key=lambda kv: -kv[1])}


class MixedUnits(ValueError):
    """One host's records in two units: never summed."""


def rollup(records: list, not_yet_priced: dict, by=DEFAULT_BY, warnings=(),
           hosts_shown=HOSTS) -> dict:
    """{"v": 1, "by": [...], "hosts": {host: section}, "warnings": [...]}."""
    hosts = {}
    for host in hosts_shown:
        recs = [r for r in records if r["host"] == host]
        pending = len(set(not_yet_priced.get(host) or []))
        units = sorted({r["unit"] for r in recs})
        if not recs:
            hosts[host] = {"unit": None, "total": None, "sessions": 0, "groups": [],
                           "item_sources": {}, "activity_sources": {},
                           "not_yet_priced": pending}
            continue
        if len(units) > 1:  # never sum across units
            raise MixedUnits(f"gauge spend: {host} records mix units {units}; not summed")
        total = sum(r["amount"] for r in recs)
        groups = defaultdict(lambda: {"amount": 0.0, "calls": 0, "sessions": set()})
        for r in recs:
            g = groups[tuple(value(r, d) for d in by)]
            g["amount"] += r["amount"]
            g["calls"] += 1
            g["sessions"].add(r["session"])
        rows = [{"key": dict(zip(by, key)), "amount": round(g["amount"], 10),
                 "share": round(g["amount"] / total, 4) if total else None,
                 "calls": g["calls"], "sessions": len(g["sessions"])}
                for key, g in groups.items()]
        rows.sort(key=lambda row: (-row["amount"], list(row["key"].values())))
        hosts[host] = {"unit": units[0], "total": round(total, 10),
                       "sessions": len({r["session"] for r in recs}), "groups": rows,
                       "item_sources": _shares(recs, "item_source", total) if total else {},
                       "activity_sources": _shares(recs, "activity_source", total)
                       if total else {},
                       "not_yet_priced": pending}
    return {"v": 1, "by": list(by), "hosts": hosts, "warnings": list(warnings)}


def amount(x, unit) -> str:
    if unit == "usd":
        return f"${x:,.2f}"
    if unit == "credits":
        return f"{x:,.1f} credits"
    return f"{x:,.0f} tokens"


def _pct(share) -> str:
    return "—" if share is None else f"{share * 100:.1f}%"


def _evidence(shares: dict) -> str:
    return ", ".join(f"{k} {_pct(v)}" for k, v in shares.items())


def markdown(report: dict) -> str:
    by = report["by"]
    out = []
    for host, s in report["hosts"].items():
        name = HOST_NAMES[host]
        pending = (f"; {s['not_yet_priced']} session(s) not yet priced"
                   if s["not_yet_priced"] else "")
        if s["total"] is None:
            out += [f"## {name}", "", f"no spend found{pending}", ""]
            continue
        out += [f"## {name}: {amount(s['total'], s['unit'])} "
                f"({s['sessions']} session(s){pending})", "",
                "| " + " | ".join(by) + " | amount | share | calls | sessions |",
                "|" + "---|" * (len(by) + 4)]
        for row in s["groups"]:
            cells = [row["key"][d].replace("|", "\\|") for d in by]
            cells += [amount(row["amount"], s["unit"]), _pct(row["share"]), str(row["calls"]),
                      str(row["sessions"])]
            out.append("| " + " | ".join(cells) + " |")
        out.append("")
        if s["item_sources"]:
            out += [f"Spec/slice evidence: {_evidence(s['item_sources'])}.",
                    f"Activity evidence: {_evidence(s['activity_sources'])}.", ""]
    if report["warnings"]:
        out += ["## Warnings", ""] + [f"- {w}" for w in report["warnings"]] + [""]
    return "\n".join(out).rstrip("\n") + "\n"
