# Contributing to Awesome Intelligence

Thanks for helping expand this curated list of intelligence resources.
This page is the one source of truth for how contributions are accepted.

## TL;DR

1. Add your entry to [`intel.json`](intel.json), **not** `README.md`. The README
   is auto-generated from `intel.json` on merge — editing it by hand will be
   overwritten.
2. Open a pull request. CI validates your entry automatically.
3. A maintainer reviews, merges, and the README rebuild runs on `main`.

## What belongs here

An entry should be a **publicly reachable, broadly useful intelligence
resource** — an OSINT tool, a research platform, a threat feed, a data source,
or a reference site. Rules of thumb:

- The link must be live (HTTP 2xx or 3xx) and free of mandatory paywalls to
  see what the tool does.
- A one-line description that tells a reader **what the tool does**, not what
  it claims to be (no marketing copy, no superlatives).
- Prefer the canonical homepage or the specific tool URL over a blog post or
  press release.
- No duplicates. If the service already exists under another name, open an
  issue to suggest a rename instead of adding a second entry.

Entries that are rejected on sight: SEO landing pages, link farms, products
behind full signup walls, affiliate-only redirects, and anything that reads as
spam.

## Entry schema

Every object in `intel.json` has these keys:

| key           | required | type            | notes                                                                   |
| ------------- | -------- | --------------- | ----------------------------------------------------------------------- |
| `title`       | yes      | string          | Display name, unique across the list (case-insensitive).                |
| `link`        | yes      | string (URL)    | The canonical URL. Unique (ignoring trailing slash and casing).         |
| `description` | yes      | string          | One sentence. ≤ 300 characters. No trailing marketing phrases.          |
| `region`      | yes      | string          | `GLOBAL` by default; otherwise a plain geographic label (see below).    |
| `tags`        | yes      | string (CSV)    | Comma-separated tags from the vocabulary below (no spaces around `,`).  |
| `social`      | no       | array\<string\> | Optional social URLs (LinkedIn, X, GitHub, Mastodon, Facebook, etc.).   |

### Tag vocabulary

The canonical tags are:

`clearweb`, `identity`, `threat`, `conflict`, `asset`, `darkweb`,
`artificial-intelligence`, `research`, `natural`, `aerial`, `marine`,
`privacy`

You may propose a new tag by using it in your entry **and** mentioning it in
the PR description so the maintainers can decide whether to add it to the
canonical set. CI does not fail unknown tags, but the maintainers may rename
or drop them.

### Region vocabulary

Use `GLOBAL` unless the service is specific to a region or country. Known
values include `GLOBAL`, `U.S.A.`, `EUROPE`, `INDIA`, `MENA`, `AFRICA`,
`RUSSIA`, `ISRAEL`, `PAKISTAN`, `UKRAINE`, `CHINA`, `SOUTH ASIA`,
`FORMER SOVIET UNION`. Pick the closest match; propose a new one in the PR
description if nothing fits.

### Example

```json
{
  "title": "ExampleIntel",
  "link": "https://example.com/tool",
  "description": "Short, concrete sentence describing what this tool does.",
  "region": "GLOBAL",
  "tags": "clearweb,research",
  "social": [
    "https://x.com/exampleintel",
    "https://github.com/exampleintel"
  ]
}
```

## How to open a pull request

1. Fork the repo and create a branch (`git checkout -b add-mytool`).
2. **Only edit `intel.json`.** Append your entry — insertion point doesn't
   matter, the generator reorders.
3. (Optional, recommended) Run the validator locally before pushing:

   ```bash
   python3 scripts/validate.py
   ```

   This checks the schema, uniqueness, and that `README.md` is in sync with
   `intel.json`. The `--regenerate` flag rewrites `README.md` so you can
   preview locally.

4. **Do not edit `README.md`.** CI regenerates it after merge; hand-edits
   will fail validation and will be dropped.
5. Push your branch and open a PR. The CI workflow
   (`.github/workflows/validate.yml`) runs on every PR and reports failures
   inline.

## What CI checks

The validator (`scripts/validate.py`) enforces:

- `intel.json` is valid UTF-8 JSON and is a list of objects.
- Every entry has the required keys (`title`, `link`, `description`, `region`,
  `tags`) of the right type.
- `title` is unique (case-insensitive) across the list.
- `link` is a syntactically valid `http(s)://` URL and unique (ignoring
  trailing slash and casing).
- `description` is non-empty and ≤ 300 characters.
- `tags` is a CSV of non-empty tokens.
- Only entries you added in this PR have their links checked for HTTP
  reachability (so the full-list check doesn't flake on third-party
  downtime).
- `README.md` matches `python3 generate.py` output (so nobody hand-rolls the
  README and drifts).

If the reachability check fails but the site is up (temporary DNS failure,
rate limit), a maintainer can add the `skip-reachability` label to re-run.

## Removing or correcting an entry

- **Dead link?** Open a PR that removes the entry from `intel.json` with a
  one-line note in the PR description that includes the HTTP status or
  evidence.
- **URL changed?** Open a PR that updates `link` in place (keep the same
  position in the list).
- **Metadata change?** Same — edit the field in place.

## Governance

Maintainers (currently
[A.R.P. Syndicate](https://github.com/ARPSyndicate)) review each PR. We aim
for a response within 14 days. PRs with passing CI, a non-spammy description,
and a reachable link are usually merged as-is. PRs that touch many entries,
introduce a new tag, or rename an existing one are discussed first in the PR
thread.

Thanks again — contributions keep this list useful.
