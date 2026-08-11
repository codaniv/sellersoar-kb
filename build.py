#!/usr/bin/env python3
"""
SellerSoar client knowledgebase — static site builder.

    python3 build.py            build into public/
    python3 build.py --serve    build, then serve public/ on http://localhost:8000

No dependencies. Reads content/*.md, writes public/. Commit public/ — Render
serves it as a static site with no build command.
"""

import html
import json
import os
import re
import shutil
import sys
import hashlib

ROOT = os.path.dirname(os.path.abspath(__file__))
CONTENT = os.path.join(ROOT, "content")
ASSETS = os.path.join(ROOT, "assets")
TEMPLATES = os.path.join(ROOT, "templates")
OUT = os.path.join(ROOT, "public")

GATE_SALT = "sellersoar-kb-v1"


# --------------------------------------------------------------------------
# frontmatter
# --------------------------------------------------------------------------

def parse_front_matter(text):
    """Minimal `key: value` YAML front matter. No nesting, no lists."""
    if not text.startswith("---"):
        raise ValueError("file has no front matter")
    end = text.index("\n---", 3)
    raw = text[3:end].strip("\n")
    body = text[end + 4:].lstrip("\n")
    meta = {}
    for line in raw.split("\n"):
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        key, _, value = line.partition(":")
        value = value.strip()
        if len(value) > 1 and value[0] == value[-1] and value[0] in "\"'":
            value = value[1:-1]
        meta[key.strip()] = value
    return meta, body


# --------------------------------------------------------------------------
# markdown subset
# --------------------------------------------------------------------------

INLINE_CODE = re.compile(r"`([^`]+)`")
BOLD = re.compile(r"\*\*([^*]+)\*\*")
EM = re.compile(r"(?<!\*)\*([^*\n]+)\*(?!\*)")
LINK = re.compile(r"\[([^\]]+)\]\(([^)]+)\)")


def inline(text):
    out = html.escape(text, quote=False)
    out = INLINE_CODE.sub(lambda m: "<code>%s</code>" % m.group(1), out)
    out = BOLD.sub(lambda m: "<strong>%s</strong>" % m.group(1), out)
    out = EM.sub(lambda m: "<em>%s</em>" % m.group(1), out)
    out = LINK.sub(lambda m: '<a href="%s">%s</a>' % (m.group(2), m.group(1)), out)
    return out


CALLOUT_KINDS = {"note": "", "warn": "callout-warn", "todo": "callout-todo"}


def render(body):
    lines = body.split("\n")
    out = []
    i = 0
    n = len(lines)

    while i < n:
        line = lines[i]
        stripped = line.strip()

        if not stripped:
            i += 1
            continue

        # fenced block: ::: kind Title
        if stripped.startswith(":::"):
            head = stripped[3:].strip()
            kind, _, title = head.partition(" ")
            inner = []
            i += 1
            while i < n and lines[i].strip() != ":::":
                inner.append(lines[i])
                i += 1
            i += 1  # closing :::
            out.append(render_fence(kind.lower(), title.strip(), inner))
            continue

        if stripped == "---":
            out.append("<hr>")
            i += 1
            continue

        if stripped.startswith("### "):
            out.append("<h3>%s</h3>" % inline(stripped[4:]))
            i += 1
            continue

        if stripped.startswith("## "):
            out.append("<h2>%s</h2>" % inline(stripped[3:]))
            i += 1
            continue

        # table
        if stripped.startswith("|"):
            rows = []
            while i < n and lines[i].strip().startswith("|"):
                rows.append(lines[i].strip())
                i += 1
            out.append(render_table(rows))
            continue

        # ordered list
        if re.match(r"^\d+\.\s", stripped):
            items = []
            while i < n and re.match(r"^\d+\.\s", lines[i].strip()):
                items.append(re.sub(r"^\d+\.\s", "", lines[i].strip()))
                i += 1
            out.append("<ol>%s</ol>" % "".join("<li>%s</li>" % inline(x) for x in items))
            continue

        # bullet list
        if stripped.startswith("- "):
            items = []
            while i < n and lines[i].strip().startswith("- "):
                items.append(lines[i].strip()[2:])
                i += 1
            out.append("<ul>%s</ul>" % "".join("<li>%s</li>" % inline(x) for x in items))
            continue

        # paragraph
        para = []
        while i < n and lines[i].strip() and not is_block_start(lines[i].strip()):
            para.append(lines[i].strip())
            i += 1
        out.append("<p>%s</p>" % inline(" ".join(para)))

    return "\n".join(out)


def is_block_start(s):
    return (
        s.startswith(("## ", "### ", ":::", "|", "- "))
        or s == "---"
        or bool(re.match(r"^\d+\.\s", s))
    )


def render_fence(kind, title, inner):
    if kind == "shot":
        img = None
        rest = []
        for line in inner:
            if line.strip().startswith("img:"):
                img = line.strip()[4:].strip()
            else:
                rest.append(line)
        caption = title or " ".join(x.strip() for x in rest if x.strip())
        if img:
            inner_html = '<img src="%s" alt="%s">' % (html.escape(img), html.escape(caption))
        else:
            inner_html = "<div>%s</div>" % inline(caption)
        return (
            '<figure class="shot"><div class="shot-label">Screenshot</div>%s</figure>'
            % inner_html
        )

    cls = CALLOUT_KINDS.get(kind, "")
    title_html = (
        '<div class="callout-title">%s</div>' % inline(title) if title else ""
    )
    return '<aside class="callout %s">%s%s</aside>' % (cls, title_html, render("\n".join(inner)))


def render_table(rows):
    cells = [[c.strip() for c in r.strip("|").split("|")] for r in rows]
    if len(cells) >= 2 and set("".join(cells[1]).replace("|", "")) <= set("-: "):
        header, body_rows = cells[0], cells[2:]
    else:
        header, body_rows = None, cells
    parts = ['<div class="table-wrap"><table>']
    if header:
        parts.append(
            "<thead><tr>%s</tr></thead>"
            % "".join("<th>%s</th>" % inline(c) for c in header)
        )
    parts.append("<tbody>")
    for row in body_rows:
        parts.append("<tr>%s</tr>" % "".join("<td>%s</td>" % inline(c) for c in row))
    parts.append("</tbody></table></div>")
    return "".join(parts)


# --------------------------------------------------------------------------
# page assembly
# --------------------------------------------------------------------------

def pill(text, cls=""):
    return '<span class="pill %s">%s</span>' % (cls, html.escape(text))


def build_doc(meta, body_md):
    meta_pills = []
    if meta.get("time"):
        meta_pills.append(pill("Takes " + meta["time"]))
    if meta.get("audience"):
        who = meta["audience"]
        cls = "pill-you" if who.lower().startswith("you") else "pill-us"
        meta_pills.append(pill(who, cls))
    if meta.get("verified"):
        meta_pills.append(pill("Checked against Seller Central " + meta["verified"]))
    if meta.get("version"):
        meta_pills.append(pill("v" + meta["version"]))

    return """<main class="doc">
  <div class="crumb"><a href="../index.html">Knowledgebase</a> · %s</div>
  <div class="doc-kicker">%s · SOP %s</div>
  <h1>%s</h1>
  <p class="doc-lede">%s</p>
  <div class="doc-meta">%s</div>
  %s
</main>""" % (
        html.escape(meta.get("category", "")),
        html.escape(meta.get("category", "")),  # CSS uppercases this
        html.escape(meta.get("number", "")),
        html.escape(meta.get("title", "")),
        inline(meta.get("summary", "")),
        "".join(meta_pills),
        render(body_md),
    )


def build_index(docs, config):
    order = config.get("categories", [])
    seen = {d["meta"].get("category", "Uncategorised") for d in docs}
    cats = [c for c in order if c in seen] + sorted(seen - set(order))

    blocks = []
    for cat in cats:
        cards = []
        for d in docs:
            m = d["meta"]
            if m.get("category") != cat:
                continue
            pills = []
            if m.get("time"):
                pills.append(pill(m["time"]))
            if m.get("audience"):
                who = m["audience"]
                cls = "pill-you" if who.lower().startswith("you") else "pill-us"
                pills.append(pill(who, cls))
            cards.append(
                '<a class="card" href="sop/%s.html">'
                '<div class="card-num">SOP %s</div>'
                "<h3>%s</h3><p>%s</p>"
                '<div class="card-meta">%s</div></a>'
                % (
                    d["slug"],
                    html.escape(m.get("number", "")),
                    html.escape(m.get("title", "")),
                    inline(m.get("summary", "")),
                    "".join(pills),
                )
            )
        blocks.append(
            '<section class="cat"><h2>%s</h2><div class="cards">%s</div></section>'
            % (html.escape(cat), "".join(cards))
        )

    for cat in order:
        if cat not in seen:
            blocks.append(
                '<section class="cat"><h2>%s</h2>'
                '<div class="empty">Nothing here yet — guides land as we build them.</div>'
                "</section>" % html.escape(cat)
            )

    return """<main>
  <div class="index-head">
    <h1>%s</h1>
    <p>%s</p>
  </div>
  %s
</main>""" % (
        html.escape(config.get("heading", "Client Knowledgebase")),
        inline(config.get("intro", "")),
        "".join(blocks),
    )


# --------------------------------------------------------------------------
# main
# --------------------------------------------------------------------------

def main():
    with open(os.path.join(ROOT, "kb.config.json")) as f:
        config = json.load(f)

    password = config.get("password", "")
    gate_hash = (
        hashlib.sha256((GATE_SALT + password).encode()).hexdigest() if password else ""
    )

    with open(os.path.join(TEMPLATES, "base.html")) as f:
        base = f.read()

    docs = []
    for name in sorted(os.listdir(CONTENT)):
        if not name.endswith(".md"):
            continue
        with open(os.path.join(CONTENT, name)) as f:
            meta, body_md = parse_front_matter(f.read())
        docs.append({"slug": name[:-3], "meta": meta, "body": body_md})
    docs.sort(key=lambda d: d["meta"].get("number", "99"))

    if os.path.isdir(OUT):
        shutil.rmtree(OUT)
    os.makedirs(os.path.join(OUT, "sop"))
    shutil.copytree(ASSETS, os.path.join(OUT, "assets"))

    def page(title, body, root):
        return (
            base.replace("{{title}}", html.escape(title))
            .replace("{{body}}", body)
            .replace("{{root}}", root)
            .replace("{{gate_hash}}", gate_hash)
            .replace("{{gate_salt}}", GATE_SALT)
        )

    with open(os.path.join(OUT, "index.html"), "w") as f:
        f.write(page(config.get("heading", "Knowledgebase"), build_index(docs, config), ""))

    for d in docs:
        with open(os.path.join(OUT, "sop", d["slug"] + ".html"), "w") as f:
            f.write(page(d["meta"].get("title", ""), build_doc(d["meta"], d["body"]), "../"))

    with open(os.path.join(OUT, "robots.txt"), "w") as f:
        f.write("User-agent: *\nDisallow: /\n")

    print("Built %d guide(s) into public/" % len(docs))
    if not gate_hash:
        print("WARNING: no password set in kb.config.json — the site is ungated.")
    for d in docs:
        if "::: todo" in d["body"]:
            print("  TODO left in %s.md — resolve before publishing" % d["slug"])

    if "--serve" in sys.argv:
        import http.server, socketserver, functools
        handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=OUT)
        print("Serving http://localhost:8000 — Ctrl-C to stop")
        socketserver.TCPServer(("", 8000), handler).serve_forever()


if __name__ == "__main__":
    main()
