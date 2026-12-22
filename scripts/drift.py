#!/usr/bin/env python3
"""Keep the listed entries current: which entries should the review run read again?

state/verified.json holds, per entry id, the date a review run last compared the entry with its project
("" = never) and a snapshot of what the project looked like then (README blob id, description,
pak.json description, archived, unreachable, source or not). state/DRIFT.md lists

1. entries whose project changed since that snapshot (README rewritten, new description, archived, gone, no
   source any more, ...), so name, note, category, runs_on and devices may no longer match, and
2. a rotating batch of the entries checked longest ago, so every entry is read again within a few weeks, even when
   its project never says that it changed (url-only entries from itch.io or Gumroad included).

The review run reads each listed entry's project again (docs/UPDATING.md, "Keep the listed entries current"), fixes
the entry, and records it:

  python3 scripts/drift.py                    # refresh state/DRIFT.md (the workflow runs this)
  python3 scripts/drift.py --done ID [ID ...] # entries compared and fixed today: new snapshot, date = today
  python3 scripts/drift.py --batch 40         # size of the rotating batch (default 30)

New entries get a snapshot on the first run, dated by their `added:` date (they were read when added).
"""
from __future__ import annotations

import argparse

from common import STATE, TODAY, load_json, projects, write_json, write_text

META = STATE / "meta.json"
VERIFIED = STATE / "verified.json"
MUSIC = ("music-make", "music-play")
# a new tag or pak.json version alone is not listed (state/CHANGES.md has releases); what describes the project is
FIELDS = ("readme", "description", "pak_description", "archived", "unreachable", "source")
LABEL = {"readme": "README changed", "description": "repo description", "pak_description": "pak.json description", "archived": "archived",
         "unreachable": "unreachable", "source": "holds source code"}


def snapshot(p, m):
    if not p.get("repo"):
        return {"url": p.get("url")}
    pak = m.get("pak") or {}
    return {"repo": p["repo"], "readme": m.get("readme_blob"), "description": m.get("description"),
            "pak_description": pak.get("description"), "archived": bool(m.get("archived")),
            "unreachable": bool(m.get("unreachable")), "source": (m.get("code_files") or 0) > 0 if m else None}


def differences(old, new):
    """What moved between two snapshots. A field that one side does not know (None) is not a change, except that a
    README appearing or disappearing is."""
    if old.get("repo") != new.get("repo") or old.get("url") != new.get("url"):
        return []  # the entry itself was moved by hand: compare from the next snapshot on
    out = []
    for f in FIELDS:
        a, b = old.get(f), new.get(f)
        if a == b or a is None or b is None:
            continue
        if f == "readme":
            out.append(LABEL[f] if a and b else ("README added" if b else "README removed"))
        elif isinstance(b, bool):
            out.append(f"{LABEL[f]}: {'yes' if b else 'no'}")
        else:
            out.append(f"{LABEL[f]}: {str(a)[:60]!r} -> {str(b)[:60]!r}")
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--done", nargs="+", metavar="ID")
    ap.add_argument("--batch", type=int, default=30)
    a = ap.parse_args()
    meta = load_json(META, {})
    ps = projects()
    byid = {p["id"]: p for p in ps}
    ver = {k: v for k, v in load_json(VERIFIED, {}).items() if k in byid}  # forget entries no longer listed
    for p in ps:  # first sight: snapshot now, dated by `added`
        if p["id"] not in ver:
            ver[p["id"]] = {"date": str(p.get("added") or ""), "snap": snapshot(p, meta.get(p.get("repo"), {}))}
    if a.done:
        unknown = [i for i in a.done if i not in byid]
        if unknown:
            raise SystemExit(f"not in data/projects.yml: {' '.join(unknown)}")
        for i in a.done:
            ver[i] = {"date": TODAY.isoformat(), "snap": snapshot(byid[i], meta.get(byid[i].get("repo"), {}))}
    # a snapshot made before a field was known (e.g. readme_blob) learns it without a report
    for i, v in ver.items():
        cur = snapshot(byid[i], meta.get(byid[i].get("repo"), {}))
        for f in FIELDS:
            if v["snap"].get(f) is None and cur.get(f) is not None:
                v["snap"][f] = cur[f]
    write_json(VERIFIED, dict(sorted(ver.items())))

    changed = []
    for p in ps:
        d = differences(ver[p["id"]]["snap"], snapshot(p, meta.get(p.get("repo"), {})))
        if d:
            changed.append((p, d))
    changed.sort(key=lambda x: (x[0]["category"] not in MUSIC, x[0]["id"]))
    seen = {p["id"] for p, _ in changed}
    due = sorted((p for p in ps if p["id"] not in seen),
                 key=lambda p: (ver[p["id"]]["date"], p["category"] not in MUSIC, p["id"]))[:a.batch]
    never = sum(1 for v in ver.values() if not v["date"])
    oldest = min((v["date"] for v in ver.values() if v["date"]), default="-")

    link = lambda p: p.get("repo") or p.get("url") or ""
    lines = ["# Listed entries to read again", "",
             f"Generated by scripts/drift.py on {TODAY}. Read docs/UPDATING.md (\"Keep the listed entries current\"), "
             "fix each entry, then run `python3 scripts/drift.py --done <ids>`.", "",
             f"{len(ps)} entries; {never} never compared since they were listed, oldest comparison {oldest}.", "",
             f"## Changed since the last comparison ({len(changed)})", ""]
    lines += [f"- **{p['id']}** ({p['category']}): {'; '.join(d)} <{link(p)}>" for p, d in changed] or ["Nothing."]
    lines += ["", f"## Due for a routine check ({len(due)})", "",
              "Compared longest ago (music apps first). Also check url-only entries: is the download page still "
              "there, and does it still say what the note says?", ""]
    lines += [f"- **{p['id']}** ({p['category']}, last {ver[p['id']]['date'] or 'never'}) <{link(p)}>" for p in due]
    write_text(STATE / "DRIFT.md", "\n".join(lines) + "\n")
    print(f"drift: {len(changed)} changed, {len(due)} due; {never} never compared")


if __name__ == "__main__":
    main()
