"""Build the two catalogue pages of the site from the sources themselves.

    python site/build_catalog.py          (from the repository root)

Writes site/modules.html (every M2EX plugin module under script/, with its header comment) and site/catalog.html
(every Python tool under _session_tools/, with the first paragraph of its docstring).
Only files git tracks are listed, so the pages match the repository. The GitHub Pages workflow runs this on every
push; the two generated pages are not committed.
"""
import ast
import html
import os
import re
import subprocess
import sys
import urllib.parse
import warnings

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SITE = os.path.join(ROOT, "site")
REPO = "https://github.com/bambaryla-mods/m2ex-total-mod/blob/main/"

TOOL_FOLDERS = {
    "": "Top-level tools: data-file helpers (edu.py, mdb.py, animdb.py, ep_common.py), the generators that write "
        "the plugin's data modules (gen_*.py), checks (check_*.py) and one-off build steps.",
    "map": "Campaign map editing: the TGA layers, land bridges, new regions, map rescaling, rivers, coasts, "
           "validation (check_map.py) and the radar map.",
    "unit_models": ".mesh / .texture / battle_models.modeldb tools: readers and writers, previews, the gunman "
                   "builder, banners, flags, unit cards, sprite and mount fixes, the sound-pack patcher.",
    "stat_generator": "Tag-based unit stat generator on the vanilla scale. Run as `python -m stat_generator`; "
                      "the numbers live in tables/*.csv.",
    "tier_rebalance": "The earlier tier calibration model (shelved). stat_generator still imports its EDU reader.",
    "tests": "Unit tests for the tools. Run from _session_tools, e.g. `python -m unittest tests.test_stat_generator`.",
    "me_build": "Middle-earth roster and protectorate build: unit templates, imports from other mods, guns.",
    "tw_build": "Unit import from TESTWUP: survey, models, battles, recruit lines.",
    "terminology": "A whole-mod id migration: faction and religion ids renamed across every data file and script.",
    "regional_batch": "A batch of 14 new nations: rosters, swaps, recruit lines.",
    "dec03": "One day's unit batch: model swaps, rebuilt rosters.",
    "orders_build": "Knightly orders: unit builds and the plugin data they need.",
    "late_line": "The late-game gunpowder line: templates and the build state.",
    "unit_cards": "Unit card rendering from battle models.",
    "tag_pictures": "Contact sheets and renders for unit tagging.",
    "tsardoms": "A survey of the Tsardoms mod's units.",
    "old_stat_calculator_2017": "An older stat calculator (2017) kept for reference.",
    "parked": "Experiments put aside.",
}


def tracked(prefix):
    """Files git tracks under prefix (forward slashes); falls back to walking the folder."""
    try:
        out = subprocess.run(["git", "-C", ROOT, "ls-files", "-z", "--", prefix], capture_output=True, check=True)
        return sorted(p for p in out.stdout.decode("utf-8").split("\0") if p)
    except (OSError, subprocess.CalledProcessError):
        found = []
        for d, _, fs in os.walk(os.path.join(ROOT, prefix)):
            for f in fs:
                found.append(os.path.relpath(os.path.join(d, f), ROOT).replace(os.sep, "/"))
        return sorted(found)


def read(rel):
    with open(os.path.join(ROOT, rel), encoding="utf-8", errors="replace") as fh:
        return fh.read()


def link(rel):
    return REPO + urllib.parse.quote(rel)


def esc(s):
    return html.escape(s, quote=True)


def first_paragraph(text, limit=600):
    paras = [" ".join(l.strip() for l in p.splitlines()) for p in re.split(r"\n\s*\n", text.strip()) if p.strip()]
    if not paras:
        return ""
    para = paras[0]
    if len(para) < 140 and len(paras) > 1:  # a title line alone says little: add the next paragraph
        para += " " + paras[1]
    return para if len(para) <= limit else para[:limit].rsplit(" ", 1)[0] + " ..."


def nut_header(src):
    """The leading // comment block of a .nut file."""
    lines = []
    for line in src.splitlines():
        s = line.strip()
        if s.startswith("//"):
            lines.append(s[2:].strip())
        elif s == "" and not lines:
            continue
        else:
            break
    return "\n".join(lines)


def module_lists():
    main = read("script/main.nut")

    def names(const):
        m = re.search(const + r"\s*=\s*\[(.*?)\]", main, re.S)
        return set(re.findall(r'"ss63\.([A-Za-z0-9_]+)"', m.group(1))) if m else set()

    return names("CORE_MODULES"), names("UI_MODULES")


def page(title, body, active):
    nav = [("index.html", "Overview"), ("plugin.html", "Plugin guide"), ("modules.html", "Modules"),
           ("tools.html", "Tools guide"), ("catalog.html", "Tool catalogue")]
    items = "".join(
        f'<a href="{h}"{" class=\"on\"" if h == active else ""}>{esc(t)}</a>' for h, t in nav)
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)} - M2EX Total Mod scripts</title>
<link rel="stylesheet" href="style.css">
</head>
<body>
<header class="top"><div class="wrap"><a class="brand" href="index.html">M2EX Total Mod <span>scripts &amp; tools</span></a>
<nav>{items}</nav></div></header>
<main class="wrap wide">
{body}
</main>
<footer class="wrap">Generated from the repository by <code>site/build_catalog.py</code>.
<a href="https://github.com/bambaryla-mods/m2ex-total-mod">Source on GitHub</a></footer>
<script>
document.querySelectorAll('input.filter').forEach(function (box) {{
  var rows = document.querySelectorAll(box.dataset.rows);
  box.addEventListener('input', function () {{
    var q = box.value.toLowerCase().trim();
    rows.forEach(function (r) {{ r.hidden = q && r.textContent.toLowerCase().indexOf(q) < 0; }});
    document.querySelectorAll('section.group').forEach(function (g) {{
      g.hidden = q && !g.querySelector('tbody tr:not([hidden])');
    }});
  }});
}});
</script>
</body>
</html>
"""


def build_modules():
    core, ui = module_lists()
    rows = {"CORE": [], "UI": [], "DATA": [], "LIB": [], "DEV": []}
    for rel in tracked("script"):
        if not rel.endswith((".nut", ".lua")) or rel in ("script/main.nut", "script/manifest.nut"):
            continue
        src = read(rel)
        name = os.path.splitext(os.path.basename(rel))[0]
        if rel.endswith(".lua"):
            header = "\n".join(l.strip()[2:].strip() for l in src.splitlines()[:6] if l.strip().startswith("--"))
        else:
            header = nut_header(src)
        if rel.startswith("script/dev/"):
            kind = "DEV"
        elif name in core:
            kind = "CORE"
        elif name in ui:
            kind = "UI"
        elif "GENERATED" in header.upper()[:200] or name.endswith("_data"):
            kind = "DATA"
        else:
            kind = "LIB"
        rows[kind].append((rel, name, len(src.splitlines()), first_paragraph(header)))

    titles = {
        "CORE": ("Core modules", "Loaded at plugin start (CORE_MODULES in main.nut). They register event handlers and "
                                 "must not touch game state at the top level."),
        "UI": ("UI modules", "Loaded on the first campaign map (UI_MODULES in main.nut). Each returns a daRg layer as "
                             "<code>root</code>; main.nut stacks them in one overlay."),
        "DATA": ("Data modules", "Tables the other modules read. Most are generated by a Python tool named in the "
                                 "header: re-run the tool instead of editing the file."),
        "LIB": ("Shared helpers and libraries", "Required by other modules (util, ui_kit, spawn, letters, ...)."),
        "DEV": ("Dev and test hooks", "Not loaded in normal play. A hooks file is copied to script/ss63/dev_hooks.nut "
                                      "for one test run; the autoload_*.lua files load a save on launch."),
    }
    parts = ['<h1>Plugin modules</h1>',
             f'<p class="lead">Every file of the SS6.3 M2EX plugin, grouped by how <code>script/main.nut</code> '
             f'loads it, with the description from its header comment. '
             f'{sum(len(v) for v in rows.values())} files. How the pieces fit: <a href="plugin.html">Plugin guide</a>.</p>',
             '<input class="filter" type="search" placeholder="Filter by name or description" data-rows="tbody tr">']
    for kind in ("CORE", "UI", "LIB", "DATA", "DEV"):
        title, note = titles[kind]
        parts.append(f'<section class="group"><h2>{title} <span class="count">{len(rows[kind])}</span></h2><p>{note}</p>')
        parts.append('<table class="cat"><thead><tr><th>File</th><th>Lines</th><th>What it does</th></tr></thead><tbody>')
        for rel, name, n, desc in rows[kind]:
            parts.append(f'<tr><td><a href="{link(rel)}"><code>{esc(os.path.basename(rel))}</code></a></td>'
                         f'<td class="num">{n}</td><td>{esc(desc)}</td></tr>')
        parts.append("</tbody></table></section>")
    return page("Plugin modules", "\n".join(parts), "modules.html")


def py_doc(src):
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")  # old scripts have invalid escapes in regex strings
            doc = ast.get_docstring(ast.parse(src)) or ""
    except (SyntaxError, ValueError):
        doc = ""
    if not doc:
        # fall back to a leading # comment block
        lines = []
        for line in src.splitlines():
            s = line.strip()
            if s.startswith("#!") or s.startswith("# -*-"):
                continue
            if s.startswith("#"):
                lines.append(s[1:].strip())
            elif lines or s:
                break
        doc = "\n".join(lines)
    return first_paragraph(doc, 400)


def build_tools():
    groups = {}
    for rel in tracked("_session_tools"):
        if not rel.endswith(".py"):
            continue
        sub = rel[len("_session_tools/"):]
        folder = sub.split("/")[0] if "/" in sub else ""
        src = read(rel)
        flags = []
        if "--apply" in src:
            flags.append("--apply")
        if "--dry" in src:
            flags.append("--dry")
        if "--write" in src:
            flags.append("--write")
        groups.setdefault(folder, []).append((rel, sub, py_doc(src), flags))

    order = [""] + sorted(k for k in groups if k)
    total = sum(len(v) for v in groups.values())
    parts = ['<h1>Tool catalogue</h1>',
             f'<p class="lead">{total} Python files under <code>_session_tools/</code>, with the first paragraph of each '
             f'docstring. Flags show which scripts write only when asked (<code>--apply</code>, <code>--write</code>) '
             f'or offer an explicit <code>--dry</code>. Read the <a href="tools.html">Tools guide</a> before running '
             f'anything: paths are hard-coded and many tools edit game files.</p>',
             '<p class="jump">' + " ".join(
                 f'<a href="#t-{esc(k or "top")}">{esc(k or "top level")}</a>' for k in order) + '</p>',
             '<input class="filter" type="search" placeholder="Filter by name or description" data-rows="tbody tr">']
    for k in order:
        items = groups[k]
        label = "_session_tools/" + (k + "/" if k else "")
        note = TOOL_FOLDERS.get(k, "")
        parts.append(f'<section class="group" id="t-{esc(k or "top")}"><h2><code>{esc(label)}</code> '
                     f'<span class="count">{len(items)}</span></h2>' + (f"<p>{esc(note)}</p>" if note else ""))
        parts.append('<table class="cat"><thead><tr><th>Script</th><th>What it does</th><th>Flags</th></tr></thead><tbody>')
        for rel, sub, doc, flags in items:
            shown = sub[len(k) + 1:] if k else sub
            parts.append(f'<tr><td><a href="{link(rel)}"><code>{esc(shown)}</code></a></td>'
                         f'<td>{esc(doc) if doc else "<span class=muted>no docstring</span>"}</td>'
                         f'<td class="flags">{" ".join(f"<code>{esc(f)}</code>" for f in flags)}</td></tr>')
        parts.append("</tbody></table></section>")
    return page("Tool catalogue", "\n".join(parts), "catalog.html")


def main():
    for name, content in (("modules.html", build_modules()), ("catalog.html", build_tools())):
        with open(os.path.join(SITE, name), "w", encoding="utf-8", newline="\n") as fh:
            fh.write(content)
        print(f"wrote site/{name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
