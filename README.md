# sellersoar-kb — client knowledgebase

Client-facing SOPs. Markdown in `content/`, static HTML out to `public/`, served by Render.

**This is its own git repo, separate from Brain, and it is gitignored inside Brain** — same
arrangement as `sellersoar-cos`. Brain is local-only because it holds seller codes and client
credentials. This one gets pushed to GitHub so Render can deploy it, so nothing sensitive goes
in here. Ever.

## Add a guide

1. Drop a file in `content/`, named `NN-slug.md`.
2. Front matter, all of it required:

```
---
number: "02"
title: Granting Amazon Ads Access
category: Advertising
audience: You do this          # or "We do this"
owner: chinedum@sellersoar.com
time: 5 minutes
verified: 12 Aug 2026          # date the click-path was last checked against the live UI
version: "1.0"
summary: One sentence. Shows on the card and under the title.
---
```

3. `python3 build.py`

The menu regenerates itself from front matter. There is no menu file to maintain.
`category` must match one of the entries in `kb.config.json` or it lands in its own section at
the bottom. Categories listed in the config with no guides yet show a "nothing here yet" placeholder,
so the client can see what's coming.

## Markdown you can use

Standard: `##` / `###` headings, `-` bullets, `1.` numbered steps (rendered as green step chips),
`**bold**`, `` `code` ``, `[links](url)`, `---` rules, and pipe tables.

Plus three fenced blocks:

```
::: note Title of the callout
Body text, bullets, whatever.
:::

::: warn Careful
Amber callout for anything that bites.
:::

::: todo Chris — confirm before publishing
Red dashed callout. build.py prints a warning for every one of these.
Nothing ships with a todo still in it.
:::
```

And screenshot placeholders:

```
::: shot Caption describing what the client should be looking at
img: ../assets/img/sop-01-step1.png
:::
```

Leave out the `img:` line and you get a dashed placeholder box with the caption — deliberately
visible, so an unshot guide looks unfinished rather than looking done.

## Build and preview

```bash
python3 build.py
```

```bash
python3 build.py --serve
```

`--serve` puts it on http://localhost:8000. `build.py` wipes and rewrites `public/` each time.

## Deploy

`public/` is committed. Render serves it as a static site with **no build command** — that's why
this is Python and not Node, and why there are no dependencies. Deploying is:

```bash
python3 build.py && git add -A && git commit -m "kb: <what changed>" && git push
```

Render config is in `render.yaml`. Point it at a `kb.sellersoar.com` CNAME.

## The access code

Set it in `kb.config.json` (`"password"`), rebuild, redeploy. Only the SHA-256 hash reaches the
published HTML.

**Read this bit.** The gate is a client-side JavaScript check. It keeps the site out of Google
and off casual eyes. It is **not security** — the page content ships inside the HTML and anyone
who views source can read it. So:

- No credentials, seller codes, account IDs, client names or numbers in this site.
- Generic how-to only. Anything client-specific belongs in the COS, which has real auth.
- One shared code across all clients. Rotate it when someone leaves; rotating means editing the
  config, rebuilding, redeploying and emailing the new code out.
