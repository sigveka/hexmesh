"""A validation case's sheet (task 0199): one page that says what the case
asks, under what conditions, against what, which gates it had to meet,
and whether it met them.

    python3 -m validation.tools.sheet [case …]       # every case by default

The sheet is written into the top of the case's ``README.md`` between
``<!-- sheet:start -->`` and ``<!-- sheet:end -->``; the hand-written
method stays below.  Its content is data, not prose in this module:

- ``case.json``: the question, the conditions, the category, the
  references, the gates, the status and the headline;
- the driver's ``recheck`` over ``results.json``: each gate's value and
  verdict;
- the case's figures (``figure.png``, the mesh pictures in ``img/``).

:func:`content` is that data as one dict, for the README, the docs site
and ``python3 -m validation show``; :func:`markdown` renders it.  Terms
link to ``validation/GLOSSARY.md`` with the entry's first sentence as the
link's title: hover text on GitHub and the docs site (Essens keeps a
link's title, ``docs/integrations/essens.md``).
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
GLOSSARY = ROOT / "validation" / "GLOSSARY.md"
START, END = "<!-- sheet:start -->", "<!-- sheet:end -->"


def _load(name: str, rel: str):
    spec = importlib.util.spec_from_file_location(name, ROOT / rel)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


where = _load("cases", "validation/tools/cases.py")
themes = _load("themes", "validation/tools/themes.py")


# --- the glossary ------------------------------------------------------------------

def slug(heading: str) -> str:
    """GitHub's anchor for *heading* (lower case, punctuation dropped,
    spaces to hyphens)."""
    s = re.sub(r"[^\w\- ]", "", heading.strip().lower())
    return s.replace(" ", "-")


def glossary() -> dict[str, tuple[str, str]]:
    """``{heading: (anchor, first sentence)}`` from ``GLOSSARY.md``."""
    out = {}
    for block in GLOSSARY.read_text(encoding="utf-8").split("\n## ")[1:]:
        heading, _, body = block.partition("\n")
        para = " ".join(body.strip().split("\n\n")[0].split())
        first = re.split(r"(?<=[.:])\s", para, maxsplit=1)[0].rstrip(":")
        first = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", first)   # links to plain words
        out[heading.strip()] = (slug(heading), first.replace("`", "").replace("*", ""))
    return out


def term(word: str, entry: str, gl: dict, base: str = "../GLOSSARY.md") -> str:
    """*word* linked to glossary *entry*, its first sentence as hover text."""
    anchor, first = gl[entry]
    return f'[{word}]({base}#{anchor} "{first.replace(chr(34), chr(39))}")'


# --- the content ---------------------------------------------------------------------

def _rows(case: str) -> list[dict] | None:
    rc = _load("recheck", "validation/tools/recheck.py")
    try:
        return rc.recheck(case)
    except FileNotFoundError:
        return None


def _mesh_picture(here: Path) -> str | None:
    """The first mesh picture the gallery drew: ``img/<label>.png`` beside
    its ``img/<label>_section.png``."""
    got = sorted(p.name for p in (here / "img").glob("*.png")
                 if (here / "img" / f"{p.stem}_section.png").exists())
    return f"img/{got[0]}" if got else None


#: a project record cited in a driver's gate text: kept in the driver, not
#: shown to a visitor (task 0245)
_RECORD = re.compile(r"\s*\((?:task|decision)s? \d{4}[^)]*\)")


def _plain(text):
    return _RECORD.sub("", text) if isinstance(text, str) else text


def _meta(case: str) -> dict:
    return json.loads((where.path(case, ROOT) / "case.json").read_text(encoding="utf-8"))


def run_time(t: dict | None) -> str:
    """A ``case.json`` time as the cases tables and the sheets show it:
    the time, * for an upper bound, its note in brackets (task 0255)."""
    if not t:
        return "not recorded"
    return t["time"] + ("*" if t.get("upper_bound") else "") + (
        f" ({t['note']})" if t.get("note") else "")


def quick(case: str) -> dict | None:
    """The level ``python3 -m validation run <case>`` picks (its quickest),
    and ``case.json``'s quick time (task 0255): ``same`` when that time is
    for this level (or names none), else ``for`` the level it was measured
    on; None when no level runs from the command."""
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    import validation.cli as cli
    info = cli.all_cases().get(case)
    q = cli._quickest(info) if info else None
    if q is None:
        return None
    t = _meta(case).get("run_time", {}).get("quick")
    shown = run_time(t).replace("`", "")          # shown in a bash comment
    return {"level": q["name"], "time": None if shown == "not recorded" else shown,
            "for": None if not t or t.get("level") in (None, q["name"]) else t["level"]}


def content(case: str) -> dict:
    """Everything the sheet shows, as data."""
    here = where.path(case, ROOT)
    meta = json.loads((here / "case.json").read_text(encoding="utf-8"))
    rows = _rows(case)
    gates = [] if rows is None else [
        {"quantity": r["quantity"], "limit": _plain(r["gate"]), "value": r["value"],
         "verdict": r["verdict"]} for r in rows if r["gate"]]
    passed = sum(g["verdict"] == "pass" for g in gates)
    return {
        "case": case, "title": meta["title"], "question": meta.get("question"),
        "conditions": meta.get("conditions", []), "category": meta.get("category"),
        "status": meta["status"], "headline": meta.get("headline"), "notes": meta.get("notes"),
        "references": meta.get("references", []), "quick": quick(case),
        "gates_stated": meta.get("gates", []),
        "gates": gates, "passed": passed, "missed": len(gates) - passed,
        "figure": "figure.png" if (here / "figure.png").exists() else None,
        "chart": "gates.svg" if (here / "gates.svg").exists() else None,
        "history": "history.svg" if (here / "history.svg").exists() else None,
        "mesh": _mesh_picture(here),
        "sketch": "img/sketch.svg" if (here / "img/sketch.svg").exists() else None,
        "flow": [q.relative_to(here).as_posix() for q in sorted((here / "img").glob("flow_*.png"))
                 if not q.stem.endswith("-dark")],                 # a twin isn't a picture
        "results": "RESULTS.md" if (here / "RESULTS.md").exists() else None,
        # a bundle and compare need a driver that gives the reference (task 0200)
        "bundle": (here / "problem.json").exists() and (here / "run.py").exists()
        and "\ndef reference(" in (here / "run.py").read_text(encoding="utf-8"),
    }


# --- the Markdown ------------------------------------------------------------------

def _cell(text) -> str:
    return "—" if text in (None, "") else str(text).replace("|", "\\|").replace("\n", " ")


_ACCENT = {"v": "\u030c", "'": "\u0301", '"': "\u0308", "`": "\u0300", "^": "\u0302",
           "~": "\u0303", "c": "\u0327"}


def _detex(text: str) -> str:
    """BibTeX's accents as Unicode, braces dropped (``{\\v{S}}tigler`` → Štigler)."""
    import unicodedata
    text = re.sub(r"\\([v'\"`^~c])\{?(\w)\}?", lambda m: m.group(2) + _ACCENT[m.group(1)], text)
    return unicodedata.normalize("NFC", text.replace("{", "").replace("}", ""))


def bibliography() -> dict[str, dict]:
    """``docs/references.bib``'s entries: ``{key: {author, year, doi, …}}``."""
    out = {}
    text = (ROOT / "docs" / "references.bib").read_text(encoding="utf-8")
    for m in re.finditer(r"@\w+\{([^,\s]+),(.*?)\n\}", text, re.S):
        out[m.group(1)] = {k.lower(): v for k, v in re.findall(
            r"^\s*(\w+)\s*=\s*\{(.*)\},?\s*$", m.group(2), re.M)}
    return out


def cite(key: str, bib: dict) -> str:
    """*key* as "Štigler, Klas & Šperka (2014)", linked to its DOI if any."""
    e = bib[key]
    names = [_detex(a.split(",")[0].strip()) for a in e.get("author", key).split(" and ")]
    who = names[0] if len(names) == 1 else (
        f"{', '.join(names[:-1])} & {names[-1]}" if len(names) <= 3 else f"{names[0]} et al.")
    text = f"{who} ({e.get('year', '?')})"
    return f"[{text}](https://doi.org/{e['doi']})" if e.get("doi") else text


def _reference(r: dict, bib: dict) -> str:
    src = re.sub(r"\s*\(digitised: [^)]*\)", "", r["source"])
    src = re.sub(r"`?\b([a-z]+(?:_[a-z]+)*_\d{4}[a-z]?)\b`?",
                 lambda m: cite(m.group(1), bib) if m.group(1) in bib else m.group(0), src)
    return src if r.get("role", "primary") == "primary" else f"{src} ({r['role']})"


def markdown(c: dict, gl: dict | None = None) -> str:
    gl = glossary() if gl is None else gl
    bib = bibliography()
    t = lambda w, e: term(w, e, gl)  # noqa: E731
    cat = c["category"]
    status = {"accepted": "passed its gates", "missed": "missed a gate",
              "in progress": "not judged yet"}.get(c["status"], c["status"])
    lines = [START, "", f"> **The question.** {c['question'] or '(not stated yet)'}", ""]
    facts = [["Verdict", f"**{c['status']}**: {status}"
              + (f"; {c['headline']}" if c["headline"] else "")]]
    if cat:
        facts.append(["Reference", t(cat, "V1–V4") + ": "
                      + "; ".join(_reference(r, bib) for r in c["references"])])
    if c["gates"]:
        facts.append([t("Gates", "Gate"), f"{len(c['gates'])} checked from the stored "
                      f"results: {c['passed']} pass, {c['missed']} "
                      + t("miss" if c["missed"] == 1 else "misses", "Miss")])
    lines += ["| | |", "|---|---|"] + [f"| {a} | {_cell(b)} |" for a, b in facts] + [""]
    if c["notes"]:                     # what the verdict alone doesn't say (task 0199, step 6)
        lines += [f"**Note.** {c['notes']}", ""]
    if c["sketch"]:
        lines += [f'<img src="{c["sketch"]}" width="100%" alt="The geometry, dimensioned">', ""]
    for f in c["flow"]:                # the flow first, before the charts (task 0245)
        level = f.split("flow_", 1)[1].removesuffix(".png")
        lines += [f'<img src="{f}" width="100%" alt="The flow on a plane through the '
                  f'geometry, level {level}">', ""]
    if c["conditions"]:
        lines += ["**Conditions**", "", "| where | what |", "|---|---|"]
        lines += [f"| {_cell(x['where'])} | {_cell(x['what'])} |" for x in c["conditions"]]
        lines += [""]
    if c["gates"]:
        lines += [f"**{t('Gates', 'Gate')}**, fixed before the first run, and the stored "
                  "results against them:", "",
                  "| quantity | limit | value | verdict |", "|---|---|---|---|"]
        lines += [f"| {_cell(g['quantity'])} | {_cell(g['limit'])} | {_cell(g['value'])} "
                  f"| {'pass' if g['verdict'] == 'pass' else '**miss**'} |"
                  for g in c["gates"]] + [""]
    elif c["gates_stated"]:
        lines += [f"**{t('Gates', 'Gate')}**, fixed before the first run:", "",
                  "| quantity | limit |", "|---|---|"]
        lines += [f"| {_cell(g['quantity'])} | {_cell(_plain(g['limit']))} |"
                  for g in c["gates_stated"]] + [""]
    if c["chart"]:
        lines += [f'<img src="{c["chart"]}" width="100%" alt="Each gate: the share of its '
                  'band the stored result uses">', ""]
    if c["history"]:
        lines += [f'<img src="{c["history"]}" width="100%" alt="The gated integral through '
                  'the time-accurate runs, the averaging window shaded">', ""]
    if c["figure"]:
        lines += [f'<img src="{c["figure"]}" width="100%" alt="{c["title"]}: the results '
                  'graph">', ""]
    if c["mesh"]:
        lines += [f'<img src="{c["mesh"]}" width="60%" alt="The mesh, its named groups '
                  'coloured">', ""]
    more = [f"[the words]({'../GLOSSARY.md'})"]
    if c["results"]:
        more.append(f"[every number]({c['results']})")
    if c["bundle"]:
        more.append(f"run it in your own solver: `python3 -m validation bundle {c['case']}`")
    lines += ["**Run it** from a clone of the repository, in its top folder: a `pip install` "
              "of hexmesh has no `validation` "
              "([the setup](../../README.md#validate-or-volunteer)).", ""]
    q = c["quick"]
    if q:
        when = ("" if not q["time"] else f": about {q['time']}" if not q["for"]
                else f"; quick, for {q['for']}: {q['time']}")
        lines += ["```bash",
                  f"python3 -m validation run {c['case']}"
                  f"   # its quickest level, {q['level']}{when}", "```", "",
                  f"On Windows: `py -m validation run {c['case']}`.  Every level: "
                  f"`python3 -m validation show {c['case']}`.", ""]
    else:
        lines += [f"No level runs from `python3 -m validation run` yet: the maintainers' "
                  f"driver runs them (below).  `python3 -m validation show {c['case']}` "
                  "lists them.", ""]
    lines += ["More: " + " · ".join(more) + ".", "",
              # a break: what follows is the maintainers' (task 0245)
              "## For maintainers: how this case runs", "",
              "The sheet above is the whole result.  Below: the method, the set-up, and "
              "how the case is run and checked.", "", END]
    # each picture with a dark twin is shown as a pair (task 0240)
    return themes.pair_markup("\n".join(lines), where.path(c["case"], ROOT) / "README.md")


# --- the scorecard (validation/README.md) -----------------------------------------

SCORE_START, SCORE_END = "<!-- scorecard:start -->", "<!-- scorecard:end -->"
_NUM = r"[-+−]?\d+(?:\.\d+)?(?:e[-+]?\d+)?"


def _nums(text: str) -> list[float]:
    return [float(x.replace("−", "-")) for x in re.findall(_NUM, text or "", re.I)]


def used(gate: str, value: str) -> float | None:
    """How much of a gate's band a value uses: 0 on the reference, 1 at
    the limit, above 1 outside it; None for a gate that isn't a number
    (a pass/fail check, "converging", "every level").

    - "within X % …": the value's percentage over X;
    - "within A of B": |value − B| / A;
    - "≤ X", "<= X", "< X", "|e| <= X": |value| / X (a percentage if the
      gate's X is one);
    - "≥ X", ">= X": X / value (the smallest value; a percentage if the
      gate's X is one);
    - "≈ C (± T)", "near C (± T)": the largest |value − C| / T."""
    g, v = (gate or "").replace("−", "-"), (value or "").replace("−", "-")
    m = re.match(rf"(?:≈|near)\s*({_NUM})\s*\(±\s*({_NUM})\)", g)
    if m:
        c, t = float(m.group(1)), float(m.group(2))
        vals = _nums(v)
        return max(abs(x - c) for x in vals) / t if vals else None
    m = re.match(rf"within\s+({_NUM})\s*%", g)
    if m:
        pct = re.findall(rf"({_NUM})\s*%", v)
        return abs(float(pct[-1])) / float(m.group(1)) if pct else None
    m = re.match(rf"within\s+({_NUM})\s+of\s+({_NUM})", g)
    if m:
        vals = _nums(v)
        return abs(vals[0] - float(m.group(2))) / float(m.group(1)) if vals else None
    m = re.match(rf"(?:\|e\|\s*)?(?:≤|<=|<)\s*({_NUM})\s*(%?)", g)
    if m:
        pct = m.group(2) == "%"
        vals = [float(x) for x in re.findall(rf"({_NUM})\s*%", v)] if pct else _nums(v)
        return max(abs(x) for x in vals) / float(m.group(1)) if vals else None
    m = re.match(rf"(?:≥|>=)\s*({_NUM})\s*(%?)", g)
    if m:
        pct = m.group(2) == "%"     # "≥ 80 % of the points": the value's share
        vals = [float(x) for x in re.findall(rf"({_NUM})\s*%", v)] if pct else _nums(v)
        return float(m.group(1)) / min(vals) if vals and min(vals) > 0 else None
    return None


def bar(u: float | None, width: int = 10) -> str:
    """*u* as a text bar: filled up to the share of the band used; a miss
    fills it and says by how much."""
    if u is None:
        return "—"
    n = min(width, round(u * width))
    return "▰" * n + "▱" * (width - n) + (f" {u:.0%}" if u <= 1 else f" {u:.1f}× the band")


def scorecard() -> str:
    """Every case and export check: verdict, gates met, the tightest gate
    as a bar (decision 0057 keeps the export checks apart)."""
    rc = _load("recheck", "validation/tools/recheck.py")
    gl = glossary()
    t = lambda w, e: term(w, e, gl, base="GLOSSARY.md")  # noqa: E731
    head = ["| Case | Reference | Verdict | Result | Gates met | Tightest gate (share of its "
            "band used) |", "|---|---|---|---|---|---|"]
    tables = {"validation": list(head), "export": [h.replace("| Reference ", "| Format ")
                                                   for h in head]}
    for case in rc.CASES:
        here = where.path(case, ROOT)
        meta = json.loads((here / "case.json").read_text(encoding="utf-8"))
        rows = [r for r in (_rows(case) or []) if r["gate"]]
        scored = [(used(r["gate"], r["value"]), r) for r in rows]
        scored = [(u, r) for u, r in scored if u is not None]
        tight = max(scored, key=lambda x: x[0]) if scored else None
        rel = where.rel(case, ROOT).removeprefix("validation/")
        kind = "export" if "exports" in rel else "validation"
        fmt = meta.get("format") or {}
        ref = (f"`{fmt.get('extension', '?')}`, {', '.join(fmt.get('elements', []))}"
               if kind == "export"
               else t(meta["category"], "V1–V4") if meta.get("category") else "—")
        met = sum(r["verdict"] == "pass" for r in rows)
        # the gate in words: case.json's label where the driver's name is an id (task 0245)
        name = (meta.get("gate_labels", {}).get(tight[1]["quantity"], tight[1]["quantity"])
                if tight else None)
        tables[kind].append(
            f"| [{case}]({rel}/README.md) | {ref} | {meta['status']} "
            f"| {_cell(meta.get('headline'))} | {met} of {len(rows)} "
            f"| {bar(tight[0]) + ': ' + _cell(name) if tight else '—'} |")
    return "\n".join([
        SCORE_START, "",
        # a lead line and a list, not one long paragraph (decision 0070, task 0225)
        f"Each case's verdict, what it found, how many of its {t('gates', 'Gate')} the "
        "stored results meet, and the gate closest to its limit.  A case passes only if "
        "it meets every gate, so \"5 of 6\" with **missed** is one miss.",
        "- The bar is the share of the band the result uses: a reference value is an "
        "empty bar, a full bar is at the limit.",
        "- Gates that aren't a number (converging, present, every level) have no bar.",
        "- Generated by `python3 -m validation.tools.sheet`.", "",
        *tables["validation"], "", f"{t('Export checks', 'Export check')}:", "",
        *tables["export"], "", SCORE_END])


# --- the cases tables (validation/README.md, task 0255) ----------------------------

CASES_START, CASES_END = "<!-- cases:start -->", "<!-- cases:end -->"
EXPORTS_START, EXPORTS_END = "<!-- exports:start -->", "<!-- exports:end -->"
_REFERENCE = {"V1": "exact", "V2": "simulation", "V3": "experiment", "V4": "correlation"}


def listed(root: Path = ROOT) -> list[str]:
    """Every case and export check with a ``case.json``, in the scorecard's
    order (recheck's ``CASES``), any other after them by name."""
    rc = _load("recheck", "validation/tools/recheck.py")
    found = [n for n, d in where.found(root).items() if (d / "case.json").exists()]
    return [c for c in rc.CASES if c in found] + sorted(set(found) - set(rc.CASES))


def cases_tables(root: Path = ROOT) -> tuple[str, str]:
    """The cases table and the export checks table, each between its
    markers: every column from ``case.json``."""
    val = ["| Case | Checks | Reference | OpenFOAM default | Quick | Everything |",
           "|---|---|---|---|---|---|"]
    exp = ["| Check | Format | Consumer | Quick | Everything |", "|---|---|---|---|---|"]
    for case in listed(root):
        here = where.path(case, root)
        meta = json.loads((here / "case.json").read_text(encoding="utf-8"))
        rel = here.relative_to(root / "validation").as_posix()
        rt = meta.get("run_time", {})
        times = f"{_cell(run_time(rt.get('quick')))} | {_cell(run_time(rt.get('everything')))}"
        tool = meta["tags"]["toolchain"]
        if meta.get("kind") == "export":
            fmt, who = meta["format"], meta["consumer"]
            docker = " in Docker" if tool["runner"] == "docker" else ""
            exp.append(f"| [{case}]({rel}/README.md) | `{fmt['extension']}`, "
                       f"{' and '.join(fmt['elements'])} | {who['name']} {who['version']}"
                       f"{docker} | {times} |")
        else:
            cat = meta["category"]
            foam = "native" if tool["runner"] == "native" else f"Docker {tool['openfoam']}"
            val.append(f"| [{case}]({rel}/README.md) | {_cell(meta.get('subject'))} "
                       f"| {_REFERENCE[cat]} ({cat}) | {foam} | {times} |")
    return ("\n".join([CASES_START, "", *val, "", CASES_END]),
            "\n".join([EXPORTS_START, "", *exp, "", EXPORTS_END]))


def _between(text: str, start: str, end: str, block: str) -> str:
    a, b = text.index(start), text.index(end) + len(end)
    return text[:a] + block + text[b:]


def write_scorecard() -> Path:
    """The scorecard and the two cases tables, into ``validation/README.md``."""
    readme = ROOT / "validation" / "README.md"
    text = readme.read_text(encoding="utf-8")
    card = scorecard()
    if SCORE_START in text:
        text = _between(text, SCORE_START, SCORE_END, card)
    else:
        a = text.index("\n## The cases")
        text = text[:a] + "\n## Scorecard\n\n" + card + "\n" + text[a:]
    val, exp = cases_tables()
    text = _between(_between(text, CASES_START, CASES_END, val), EXPORTS_START, EXPORTS_END, exp)
    readme.write_text(text, encoding="utf-8", newline="\n")
    return readme


def write(case: str, gl: dict | None = None) -> Path:
    """The sheet, written into the case's README after its title."""
    readme = where.path(case, ROOT) / "README.md"
    text = readme.read_text(encoding="utf-8")
    sheet = markdown(content(case), gl)
    if START in text:
        a, b = text.index(START), text.index(END) + len(END)
        text = text[:a] + sheet + text[b:]
    else:
        head, _, rest = text.partition("\n")
        text = f"{head}\n\n{sheet}\n{rest}"
    readme.write_text(text, encoding="utf-8", newline="\n")
    return readme


def cases() -> list[str]:
    """The validation cases, which have sheets (not the export checks)."""
    rc = _load("recheck", "validation/tools/recheck.py")
    return [c for c in rc.CASES if "exports" not in where.rel(c, ROOT)]


def main(argv=None) -> int:
    cases_ = cases()
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("cases", nargs="*", metavar="case", help=f"default: {', '.join(cases_)}")
    args = ap.parse_args(argv)
    gl = glossary()
    for case in args.cases or cases_:
        print(write(case, gl).relative_to(ROOT).as_posix())
    if not args.cases:
        print(write_scorecard().relative_to(ROOT).as_posix())
    return 0


if __name__ == "__main__":
    sys.exit(main())
