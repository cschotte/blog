# Blog of Clemens Schotte

This is the source code for my personal blog hosted at [clemens.ms](https://clemens.ms). The blog is built with [Hugo](https://gohugo.io/) using a small custom theme (no third-party theme dependency) and hosted on Azure Blob Storage behind Azure Front Door. GitHub Actions builds and deploys the site when commits are pushed to `main`.

## Tech Stack

- **Static Site Generator**: [Hugo](https://gohugo.io/) (extended)
- **Theme**: custom, built in `layouts/` and `assets/` — no third-party theme
- **Hosting**: Azure Blob Storage behind Azure Front Door
- **Deployment**: GitHub Actions with Azure OpenID Connect authentication
- **Domain**: Custom domain [clemens.ms](https://clemens.ms)

## Project Structure

```
├── content/                 # Blog content and pages
│   ├── posts/               # Blog posts (page bundles: index.md + images)
│   ├── about.md, resume.md, privacy-policy.md, terms-of-use.md
├── layouts/                 # Custom Hugo templates (the theme)
│   ├── _default/            # baseof, single, list, term, taxonomy, markdown output
│   ├── partials/             # head, header, footer, article-card, article-meta, seo, json-ld, comments
│   ├── index.*              # homepage, Atom, JSON catalogs and Markdown guides
│   └── robots.txt, sitemap.xml, 404.html
├── assets/
│   ├── css/main.css         # entire stylesheet (no framework, no build step)
│   └── js/theme.js          # theme toggle, code copy button, native share
├── static/                  # favicons, images, fonts (self-hosted Roboto), self-hosted KaTeX
├── hugo.toml                # Hugo configuration
└── README.md                # This file
```

## Search, identity and feeds

Hugo builds the site without a separate indexing service. The HTML, bylines,
canonical links, social cards, sitemap, RSS and Atom feeds work without client
JavaScript. Each article points to the same personal author and publisher,
`https://clemens.ms/#clemens-schotte`. About and Resume are profile pages. The
homepage and archives list writing. Employers are organizations connected to
the person, never the publishers of the site.

### Editing

- Keep the short biography and expertise in [About](content/about.md). Keep
  account URLs, email and portrait in [hugo.toml](hugo.toml).
- [Resume](content/resume.md) supplies the job history. Use a heading such as
  `### Employer · Job title`, a blank line, `Month YYYY – present` or
  `Month YYYY – Month YYYY`, a blank line and a paragraph describing the role.
  [The profile partial](layouts/partials/profile.html) uses the first paragraph
  for each role and expects exactly one current role. Keep `earlierEmployers`
  in sync with employers mentioned only in the short earlier roles list.
  When changing jobs, update the visible introductions and descriptions on both
  pages and set an accurate `lastmod`. Review the generated profile in the build.
- Write a specific post description and choose tags and categories. Set
  `technical: true` for tutorials and technical guides that also qualify as
  [TechArticle](https://schema.org/TechArticle). Set `selected: true` to feature
  an article in the guide. Shared tags drive the related links, including
  links from older posts to newer work.
- Use `date` for publication and `lastmod` for substantive changes. With no
  explicit update, Hugo falls back to the content date. Build time and checkout
  timestamps are unsuitable modification dates.
- Use `draft: true` for unpublished material. A renderable page marked
  `private: true` fails the build. Keep confidential files out of the repository,
  page bundles and `static/`. Production uses Hugo's normal publication filters.
  Never upload a draft preview or reuse its output directory.

### Outputs

| Path | Contents |
| --- | --- |
| `/sitemap.xml` | Canonical HTML pages. Pagination is linked from the archives. |
| `/index.xml`, `/atom.xml` | RSS with full posts and Atom with summaries and canonical links. |
| `/index.json` | Existing Azure AI Search record array, with plain text and stable document IDs. |
| `/person.json`, `/ai-index.json` | Shared author, roles, profile links and expertise. Version 2 of the site index adds every published article, dates, topics, source and related URLs. |
| `/topics.json` | Hugo tag and category pages with their published members. |
| `/projects.json` | Curated project facts, screenshots and repository links in `static/`. Check these when project details change. |
| `/llms.txt` | Short guide with selected articles and recent additions. |
| `/llms-full.txt` | About, Resume and each published post once, using the same Markdown as each page’s `index.md`. |

The JSON catalogs are site-specific. Consumers of the former static catalogs
should read `author.current`, `author.previous` and `author.bio` from the
versioned index. [llms.txt](https://llmstxt.org/) is a proposal and the full
export is a convenience for retrieval tools. Neither is required by
[Google Search](https://developers.google.com/search/docs/fundamentals/ai-optimization-guide).
The established discovery paths are crawlable HTML, links, feeds, sitemaps
and structured data. See Google’s guidance for
[articles](https://developers.google.com/search/docs/appearance/structured-data/article),
[profiles](https://developers.google.com/search/docs/appearance/structured-data/profile-page)
and [pagination](https://developers.google.com/search/docs/specialty/ecommerce/pagination-and-incremental-page-loading).

### Crawler access

[robots.txt](layouts/robots.txt) retains public access for all user agents
and the existing `search=yes, ai-input=yes, ai-train=yes` preferences.
[Content Signals](https://contentsignals.org/) are voluntary extensions to
[robots.txt](https://www.rfc-editor.org/rfc/rfc9309.html). Training remains
allowed. Obtain the owner's explicit approval before changing that choice.

| Provider | Search and indexing | User requests | Training or other controls |
| --- | --- | --- | --- |
| [Google](https://developers.google.com/search/docs/appearance/ai-features) | Googlebot, including AI features of Search | Varies by service | [Google-Extended](https://developers.google.com/crawling/docs/google-extended) is a product token covering training and certain grounding uses outside Search. |
| [Microsoft](https://www.bing.com/webmasters/help/webmaster-guidelines-30fba23a) | Bingbot for Bing and Copilot search | Varies by service | [Microsoft AI preferences](https://www.bing.com/webmasters/help/new-ai-preferences-2t1cc16d) distinguish training and grounding from crawl access. |
| [OpenAI](https://developers.openai.com/api/docs/bots) | OAI-SearchBot | ChatGPT-User | GPTBot for potential training |
| [Anthropic](https://support.claude.com/en/articles/8896518-does-anthropic-crawl-data-from-the-web-and-how-can-site-owners-block-the-crawler) | Claude-SearchBot | Claude-User | ClaudeBot for potential training |
| [Perplexity](https://docs.perplexity.ai/guides/bots) | PerplexityBot | Perplexity-User | Neither agent is a foundation model training crawler. |

User-triggered retrieval may follow different rules from scheduled crawling.
A local policy check cannot test edge firewall behavior, indexing or citations.

## Search titles

Set `seoTitle` in an article's YAML front matter to give it a shorter search and
social title while keeping its full `title` for the visible heading. The template
appends ` — Clemens Schotte`, so keep `seoTitle` to 52 characters or fewer to make
the complete title shorter than 70 characters. Omit it when the regular title
already fits. Write a unique, relevant title rather than cutting it off midphrase.

## Meta descriptions

Write a specific `description` in a page's YAML front matter, aiming for 150–160
characters that summarize its content. Tag and category descriptions live in
their `content/tags/<tag>/_index.md` and `content/categories/<category>/_index.md`
files. Add an `_index.md` when introducing a new tag. The homepage description is
configured in `hugo.toml`; the posts archive uses `content/posts/_index.md`.

The SEO template uses these descriptions for search, Open Graph, and Twitter
metadata. Pages without an explicit description fall back to their article
summary or the site description.

Build and check the rendered HTML before publishing:

```sh
out=$(mktemp -d)
hugo --minify --environment production --destination "$out"
python3 scripts/check_meta_descriptions.py "$out"
python3 scripts/check_discovery.py "$out"
```

The discovery check uses Hugo and Python 3.9+ with the standard library. It compares
published pages with the generated indexes, checks internal links and author
references, parses JSON-LD and XML, and checks crawler access.

The description check fails for missing, duplicate, or short description tags and mismatched
social descriptions. It skips redirects and pages marked `noindex`. Descriptions
over 160 characters are reported as informational: the target is an editorial
guideline, and existing article summaries may be longer.

After publishing, use Bing Webmaster Tools' URL Inspection and Site Scan to verify the live metadata and
monitor the warning after Bing recrawls the affected pages.

## Image alt text

Article thumbnails and featured images use the article title as their default alt
text. Set `featuredImageAlt` in a post's YAML front matter when a more specific
image description is useful; it applies to both cards and the article page:

```yaml
featuredImageAlt: "Solar panels on the roof of my house"
```

For images in article content, describe the image inside the Markdown brackets:
`![Description of the image](photo.jpg)`.

## Deployment

[Build and deploy blog](.github/workflows/deploy.yml) runs automatically on every
push to `main`. Local commits deploy once pushed to GitHub. Pull requests targeting
`main` run the build and metadata checks without deploying. You can also select
**Run workflow** on `main` in the repository's Actions tab.

The workflow installs a pinned Hugo Extended release, verifies its download
checksum, builds the production site, and runs both checks. A
successful build is saved as a GitHub artifact for 14 days. The deployment job
uploads assets before HTML to the `clemens` storage account's `$web` container,
then purges the `clemens` endpoint in the `navatron` Front Door profile. It waits
for the live homepage, profile pages, indexes, sitemap, robots file, guides
and feeds to match the build byte for byte before reporting success.

Deployments run one at a time and an active upload is allowed to finish. Queued
builds superseded by a newer `main` commit skip deployment. Uploads overwrite
matching blob paths and retain existing files absent from the new build. To
withdraw an article, review its HTML, Markdown, resources, obsolete topic
archives, RSS feeds and pagination aliases manually. Remove retired blobs or
publish appropriate redirects, then purge Front Door and verify live responses.
Marking a post as a draft only excludes it from future builds. Files
have a five-minute browser cache lifetime; the Front Door purge refreshes edge
caches after deployment.

### Azure authentication

The user-assigned managed identity `github-clemens-blog` in resource group
`Clemens` trusts GitHub's OIDC issuer with this exact subject:

```text
repo:cschotte/blog:ref:refs/heads/main
```

The audience is `api://AzureADTokenExchange`. The identity has **Storage Blob Data
Contributor** on the `$web` container and the custom **Clemens Blog Front Door
Cache Purger** role on the blog's Front Door endpoint. The custom role definition
is tracked in [.github/azure-front-door-purge-role.json](.github/azure-front-door-purge-role.json).
The purge runs asynchronously so the identity needs only endpoint read and purge
permissions. Authentication uses short-lived tokens, with no stored client secret
or storage account key.

These repository Actions variables are configured under **Settings → Secrets and
variables → Actions → Variables**:

| Variable | Value |
| --- | --- |
| `AZURE_CLIENT_ID` | `1cada2a3-84a5-4f5d-b69b-76f49e29b675` |
| `AZURE_TENANT_ID` | `9be79373-29bb-4b8a-a999-495ad397f5ae` |
| `AZURE_SUBSCRIPTION_ID` | `e42fceff-ea17-403e-96cd-3337df3043b1` |
| `AZURE_STORAGE_ACCOUNT` | `clemens` |
| `AZURE_FRONT_DOOR_RESOURCE_GROUP` | `NavaTron` |
| `AZURE_FRONT_DOOR_PROFILE` | `navatron` |
| `AZURE_FRONT_DOOR_ENDPOINT` | `clemens` |

### Verification and recovery

Check the workflow run in GitHub Actions for build, upload, and live verification
results. A failed metadata check prevents publication. If an upload or cache purge
fails, fix the cause and rerun the failed deployment job for the current `main`
commit. If a content change needs to be rolled back, revert it and push the revert
to `main`; that creates a new deployment using the restored content.

## Contact

- **Author**: Clemens Schotte
- **Website**: [clemens.ms](https://clemens.ms)
- **LinkedIn**: [linkedin.com/in/cschotte](https://www.linkedin.com/in/cschotte/)
