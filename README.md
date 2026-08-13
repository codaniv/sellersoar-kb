# sellersoar-kb — client knowledgebase

Client-facing SOPs. Markdown in `content/`, static HTML out to `public/`, served by Render.

Live: **https://codaniv.github.io/sellersoar-kb/**

**This is its own git repo, separate from Brain, and it is gitignored inside Brain** — same
arrangement as `sellersoar-cos`. Brain is local-only because it holds seller codes and client
credentials. This one is a public repo so GitHub Pages can serve it, which is why the content
is encrypted and why nothing sensitive goes in here. Ever.

Build needs `cryptography` (already installed):

```bash
python3 -m pip install cryptography
```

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

`public/` is committed and served by GitHub Pages straight off `main`. There is no build step on
the server — that's why this is Python with no runtime dependencies. Deploying is:

```bash
python3 build.py && git add -A && git commit -m "kb: <what changed>" && git push
```

Live about a minute later. To move it to `kb.sellersoar.com`, add the custom domain in the repo's
Pages settings and point a CNAME at `codaniv.github.io`.

`render.yaml` is still in the repo if you'd rather host it on Render later — that needs the Render
dashboard, so it's a manual setup.

## The access code

Set it in `kb.config.json` (`"password"`), rebuild, push. Current code: **`soar-anchor-4417`**.

**How the gate actually works.** Every page body is AES-256-GCM encrypted at build time, with the
key derived from the access code via PBKDF2-SHA256 (200k iterations). Only ciphertext is
published. The browser derives the key from what the client types and decrypts in place. A URL
without the code is useless — same approach as `sellersoar-policy`.

The repo is public, so treat these as the boundaries anyway:

- The **file names** are not encrypted. `content/01-partner-portal-access.md` is visible to anyone
  browsing the repo, so guide titles leak even though their contents don't. Don't name a file
  after a client.
- Generic how-to only. Anything client-specific belongs in the COS, which has real auth and
  per-client access.
- One shared code across all clients. Rotating it means editing the config, rebuilding, pushing,
  and emailing the new code out — everyone's saved code stops working, which is the point.
