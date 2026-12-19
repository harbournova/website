# HarbourNova project website

Website update: **December 19, 2026**.

A responsive, pre-release project website for **https://harbournova.org/**,
hosted through the `harbournova/website` GitHub repository. The site is static
HTML and CSS. No build step, JavaScript, package installation, external fonts,
or analytics is needed.

The compiler is being developed for free distribution. The public
[HarbourNova repository](https://github.com/harbournova/harbournova) contains
design documents now and will host future HN downloads. No public compiler or
HN Web Framework release is available yet.

## Sky & Jade navigation

The header stays at the top as the page scrolls. The small sailboat sits
beside the HarbourNova name. On narrow screens the four section links move
to a second row. The header height also sets the scroll offset for section
links and keyboard navigation. Printing keeps the header in the page flow.

The header gradient in `assets/site.css` runs from sky blue (`#DAEEFF`)
through aqua (`#89DAE7`) to jade (`#37BE8B`). The homepage introduction
retains its original near-white background, navy heading, teal accents and
full sailboat artwork. The footer keeps the HN monogram.

The site checker validates the small sailboat alongside the original
artwork. The homepage links to all 23 public design documents in the order
used by the public repository. The first card compares Harbour Legacy with
HarbourNova. Jump links lead to the language, data and tools sections of the list.

The HN Central feed includes the ten new articles. The homepage and checker
use the renamed paths for Classes, JSON, Number, Temporal data types and
Tensors. The existing Classes and JSON stories keep their original IDs and
publication dates so readers retain their read status.

## Source baseline

Prepared from [harbournova/website](https://github.com/harbournova/website)
on `main` at `5fd935df9f0665af558dd5c572f6f9e9aced252d`.

## HN Central news

The public feed is `news/hn-central-v1.json`. GitHub Pages serves it at
`https://harbournova.org/news/hn-central-v1.json` after deployment. Only
HN Central reads the file. The homepage and its design cards remain static.
The starter items use the dates printed on the published articles.

### Publish an item

1. Copy one object in the `items` list. Give a new story a new, permanent
   `id`. Keep the ID for a spelling correction so the story stays read.
   Put the newest story first. Use plain English, a calendar date and a
   verified public link when one exists. Omit `url` for a text-only item.
2. Save as UTF-8 without a BOM. Run the two commands below from the repo
   root. On Linux use `python3` in place of `python`.
3. Review the diff. For a routine news update, commit the JSON file and
   `manifest.sha256` together through the existing publishing process.
   Once Pages deploys, check the public URL, then use **Get Latest News
   from HarbourNova.org** in a version of HN Central that supports it.

```sh
python tools/prepare_news.py
python tools/check_site.py --verify-manifest
```

The first command validates the file and updates only its checksum. The
second command checks the entire site without writing. Neither command
uploads anything. A failed feed validation leaves the manifest unchanged.

### Format

Use the existing `hn.central.news.v1` schema. Keep the file within 256 KiB
and 100 items. A well-formed empty list is allowed. Never put private
Beta content, account information, tokens or unpublished URLs in this file.

| Field | Rule |
| --- | --- |
| `id` | 1–64 lowercase ASCII letters, digits and hyphens, starting with a letter or digit. Unique per story. |
| `date` | Publication date as YYYY-MM-DD. |
| `kind` | `announcement`, `design`, `release`, `guide`, `video`, `example` or `community`. |
| `title` | Plain text, 1–120 characters. |
| `summary` | Plain text, 1–500 characters. Include the relevant version for a release. |
| `url` | Optional HTTPS reading or viewing link, up to 2,048 characters. |

Use a public HarbourNova.org page, a document or release page in
`harbournova/harbournova`, the HarbourNova users group or a direct
YouTube video link. Use a canonical link without tracking parameters.
The checker validates link syntax. Verify the destination and its public
visibility before publishing. An installed release's own notes stay with
the extension. Example downloads and software updates are independent.

## Maintaining the design-document list

The source list is the public
[HarbourNova design directory](https://github.com/harbournova/harbournova/tree/main/design).
When a document is added, renamed, or removed:

1. Update the reading cards in the `design` section of `index.html`. Use the
   document's exact public GitHub path and describe its topic without adding
   implementation-status claims.
2. Update `EXTERNAL_LINKS` in `tools/check_site.py` to match the linked documents.
3. Check the topic jump links and the article count in the homepage introduction.
   Update any HN Central story that links to a renamed document. Keep its ID.
4. Refresh the SHA-256 hashes in `manifest.sha256` for changed files, then run
   the checks below before committing.

Each document link opens in a new tab with `rel="noopener noreferrer"`.
The list reuses the existing responsive layout and requires no JavaScript or
additional assets.

## Check and preview

The optional checker requires Python 3.10 or newer and no additional packages.
From the website repository root on Windows:

```cmd
python tools\check_site.py --verify-manifest && git diff --check
```

On Linux or macOS:

```sh
python3 tools/check_site.py --verify-manifest && git diff --check
```

A successful check prints `HN_WEBSITE_CHECK_PASSED`. It checks all three pages,
local links and fragments, metadata, original artwork, the canonical domain,
the approved external destinations, and the delivery manifest. It makes no
network requests and writes no files.

The manifest covers the complete resulting site, including unchanged files;
it excludes itself and repository/editor metadata. Intentional local changes
or line-ending conversions can cause a hash mismatch. After later edits, use
the checker without `--verify-manifest` until preparing a new delivery manifest.

Open `index.html` in a browser for a basic preview. For a local HTTP preview:

```cmd
python -m http.server 8000 --bind 127.0.0.1
```

Then open `http://127.0.0.1:8000/`. Python is not required to host the site.
The checker does not test external service behavior, Google Group membership,
DNS, HTTPS, or the live GitHub Pages deployment.

## Site files and publishing

- `index.html`: project overview, development status, design-document list,
  community, and seven FAQs.
- `privacy.html`: site information and privacy explanation.
- `404.html`: missing-page response with root-absolute links.
- `assets/site.css`: responsive styling and keyboard focus.
- `assets/images/`: original HarbourNova SVG artwork.
- `favicon.ico`, `assets/favicon.svg`, `assets/apple-touch-icon.png`: site icons.
- `news/hn-central-v1.json` supplies public summaries to HN Central.
- `tools/prepare_news.py` validates a news edit and refreshes its manifest entry.
- `assets/social-preview.png`: social-sharing image.
- `CNAME`, `.nojekyll`, `robots.txt`, `sitemap.xml`: hosting and indexing files.

Continue using the existing GitHub Pages deployment configuration. The
canonical domain remains `harbournova.org`; no DNS or hosting change is part
of this update.

Files use UTF-8 with LF endings. Site links to Google Groups and the public HN
repository use `target="_blank"` with `rel="noopener noreferrer"`.
Internal navigation stays within the website.

When an actual HN release is published, update the pre-release statements and
add verified download links, release documentation, and applicable license
notices. Update the checker deliberately to support those real release
resources, regenerate the manifest, and validate the resulting site.

## Artwork and notices

The original HarbourNova SVG artwork is retained byte-for-byte. The website
uses HarbourNova™ branding. Software licenses and applicable notices will
accompany actual compiler and framework releases.

Copyright 2026 Eric Lendvai (WA-USA).
