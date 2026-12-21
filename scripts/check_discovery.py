#!/usr/bin/env python3
"""Check a production build against Hugo's publication list and the canonical HTML."""

import csv
import io
import json
import re
import subprocess
import sys
import xml.etree.ElementTree as ET
from datetime import datetime
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urljoin, urlsplit
from urllib.robotparser import RobotFileParser

BASE = "https://clemens.ms/"
ATOM = "{http://www.w3.org/2005/Atom}"
NAME = "Clemens Schotte"
PERSON = BASE + "#clemens-schotte"


def check(ok, message):
    if not ok:
        raise ValueError(message)


def inventory(kind):
    output = subprocess.check_output(["hugo", "list", kind, "--environment", "production"], text=True)
    return {row["permalink"]: row for row in csv.DictReader(io.StringIO(output))
            if row["kind"] == "page"}


class Page(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.links = []
        self.ids = set()
        self.canonicals = []
        self.byline = []
        self.meta = {}
        self.h1 = 0
        self.redirect = False
        self.graphs = []
        self.in_graph = False
        self.feed(path.read_text(encoding="utf-8"))
        self.close()

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        if "id" in a:
            self.ids.add(a["id"])
        if tag == "h1":
            self.h1 += 1
        if tag == "script":
            self.in_graph = a.get("type") == "application/ld+json"
        if tag == "meta":
            self.redirect |= a.get("http-equiv", "").lower() == "refresh"
            self.meta[a.get("property", a.get("name"))] = a.get("content", "")
        if tag == "link" and a.get("rel") == "canonical":
            self.canonicals.append(a["href"])
        if tag == "a" and a.get("rel") == "author":
            self.byline.append(a["href"])
        if tag == "img":
            check(a.get("alt"), f"Missing image alt text for {a.get('src')}")
        self.links.extend(a[key] for key in ("href", "src") if a.get(key))
        if a.get("srcset"):
            self.links.extend(item.split()[0] for item in a["srcset"].split(","))

    def handle_data(self, data):
        if self.in_graph:
            self.graphs.append(json.loads(data))

    def handle_endtag(self, tag):
        if tag == "script":
            self.in_graph = False


def check_graph(url, page, profile, article):
    check(len(page.graphs) == 1, f"Expected one JSON-LD script on {url}")
    graph = page.graphs[0]
    check(graph["@context"] == "https://schema.org", url)
    nodes = {node["@id"]: node for node in graph["@graph"]}
    check(len(nodes) == len(graph["@graph"]), f"Duplicate entity ID on {url}")
    person = nodes[PERSON]
    check(person["name"] == page.meta["author"] == NAME and person["url"] == profile["url"]
          and person["jobTitle"] == profile["current"]["title"]
          and person["worksFor"]["name"] == profile["current"]["employer"]
          and person["description"] == profile["bio"] and person["sameAs"] == profile["sameAs"]
          and {org["name"] for org in person["alumniOf"]} == set(profile["formerEmployers"]),
          f"Conflicting author on {url}")
    for node in nodes.values():
        if node["@type"] != "Person":
            check(node["publisher"] == node["author"] == {"@id": PERSON}, f"Attribution on {url}")
    is_profile = url in (profile["url"], profile["resume"])
    web = nodes[url + ("#profile" if is_profile else "#webpage")]
    check(web["url"] == page.meta["og:url"] == url and web["description"] == page.meta["description"],
          f"Conflicting page metadata on {url}")
    if is_profile:
        check(web["@type"] == "ProfilePage" and web["mainEntity"]["@id"] == PERSON, url)
    if article:
        item = nodes[article["id"]]
        check("BlogPosting" in item["@type"] and item["headline"] == article["title"]
              and item["url"] == url and web["mainEntity"]["@id"] == item["@id"]
              and item["mainEntityOfPage"]["@id"] == web["@id"]
              and item["description"] == article["summary"] == web["description"]
              and item["datePublished"] == article["published"] == page.meta["article:published_time"]
              and item["dateModified"] == article["modified"] == page.meta["article:modified_time"]
              and item["keywords"] == article["tags"] and item["articleSection"] == article["categories"]
              and web.get("relatedLink", []) == article["related"]
              and page.byline == ["/about/"], f"Inconsistent article metadata on {url}")


def check_feeds(root, posts, published):
    for path in root.rglob("*.xml"):
        tree = ET.parse(path)
        if path.name != "index.xml":
            continue
        channel = tree.find("channel")
        check(channel.find(ATOM + "link").get("href") == BASE + path.relative_to(root).as_posix(), path)
        links = [item.findtext("link") for item in channel.findall("item")]
        check(len(links) == len(set(links)) and set(links) <= published.keys(), path)
        if path.parent in (root, root / "posts"):
            check(set(links) == posts, f"Incomplete RSS feed at {path}")
        for item in channel.findall("item"):
            check(item.findtext("author").endswith(f"({NAME})") and item.findtext("link") == item.findtext("guid"), path)
        check(BASE + "/" not in path.read_text(), f"Double slash in {path}")
    atom = ET.parse(root / "atom.xml")
    entries = atom.findall(ATOM + "entry")
    check(atom.findtext(ATOM + "author/" + ATOM + "name") == NAME, "Atom author")
    check(len(entries) == len(posts) and {e.findtext(ATOM + "id") for e in entries} == posts, "Atom coverage")
    for e in entries:
        check(e.find(ATOM + "link").get("href") == e.findtext(ATOM + "id"), "Atom entry link")
        datetime.fromisoformat(e.findtext(ATOM + "updated").replace("Z", "+00:00"))


def main(root):
    published = inventory("published")
    drafts = inventory("drafts")
    posts = {url for url, row in published.items() if row["section"] == "posts"}
    files = {f.relative_to(root).as_posix() for f in root.rglob("*") if f.is_file()}
    for path in [*root.rglob("*.json"), root / "site.webmanifest", root / ".well-known/webfinger"]:
        json.loads(path.read_text())
    profile = json.loads((root / "person.json").read_text())
    index = json.loads((root / "ai-index.json").read_text())
    articles = {a["url"]: a for a in index["articles"]}
    check(index["schemaVersion"] == 2 and profile == index["author"] and profile["id"] == PERSON, "Author index")
    check(posts == articles.keys() and len(posts) == len(index["articles"]), "Article coverage")
    records = json.loads((root / "index.json").read_text())
    check({r["url"] for r in records} == published.keys() and len(records) == len(published), "Search index coverage")
    check(all(not r["draft"] for r in records), "Draft in search index")
    guide = (root / "llms.txt").read_text()
    full = (root / "llms-full.txt").read_text()
    check(profile["bio"] in guide and profile["current"]["employer"] in profile["bio"], "Stale profile")
    check(profile["current"]["end"] == "present" and profile["current"]["employer"] not in profile["formerEmployers"], "Role conflict")
    for url in posts | {profile["url"], profile["resume"]}:
        md = (root / url[len(BASE):] / "index.md").read_text().strip()
        check(full.count(md) == 1 and f"[{NAME}]({url})" in md, f"Missing or duplicate Markdown for {url}")
    for url, a in articles.items():
        check(a["title"] == published[url]["title"] and a["author"] == PERSON
              and set(a["related"]) <= posts - {url} and a["markdown"] == url + "index.md", url)
        check(datetime.fromisoformat(a["modified"].replace("Z", "+00:00")) >=
              datetime.fromisoformat(a["published"].replace("Z", "+00:00")), url)
    topics = json.loads((root / "topics.json").read_text())["topics"]
    for topic in topics:
        members = {r["url"] for r in records if topic["name"].casefold() in
                   {term.casefold() for term in r[topic["taxonomy"]]}}
        check(members == set(topic["links"]), f"Topic membership for {topic['url']}")
    for url, draft in drafts.items():
        check(not any(f.startswith(url[len(BASE):]) for f in files)
              and url not in full + guide and draft["title"] not in full, f"Draft leaked at {url}")
    pages = {}
    links = set()
    for path in sorted(root.rglob("*.html")):
        page = Page(path)
        url = BASE + path.relative_to(root).as_posix().removesuffix("index.html")
        if page.redirect:
            check(len(page.canonicals) == 1, url)
            links.add((url, page.canonicals[0]))
            continue
        if path.name == "404.html":
            check("noindex" in page.meta["robots"], url)
            continue
        check(page.canonicals == [url] and page.h1 == 1 and "noindex" not in page.meta.get("robots", ""), url)
        check_graph(url, page, profile, articles.get(url))
        pages[url] = page
        links.update((url, link) for link in page.links + [page.meta["og:image"], page.meta["twitter:image"]])
    for name in ("ai-index.json", "projects.json", "topics.json", "person.json", "llms.txt", "llms-full.txt"):
        links.update((name, link) for link in re.findall(r'https://clemens\.ms/[^"\s)<>`]*', (root / name).read_text()))
    errors = set()
    for source, link in links:
        dest = urlsplit(urljoin(source, link))
        if dest.hostname not in ("clemens.ms", "www.clemens.ms"):
            continue
        target = unquote(dest.path[1:])
        if target.endswith("/") or not target:
            target += "index.html"
        canonical = BASE + dest.path[1:]
        if target not in files or (target.endswith(".html") and canonical not in pages):
            errors.add(f"{source} -> {link}")
        if dest.fragment and canonical in pages and unquote(dest.fragment) not in pages[canonical].ids:
            errors.add(f"{source} -> {link} (fragment)")
    check(not errors, "Broken or noncanonical links\n" + "\n".join(sorted(errors)[:40]))
    for field in ("description", "og:title"):
        values = [page.meta[field] for page in pages.values()]
        check(len(values) == len(set(values)), f"Duplicate {field} across pages")
    locations = ET.parse(root / "sitemap.xml").findall("{*}url/{*}loc")
    urls = {e.text for e in locations}
    check(len(locations) == len(urls) and published.keys() <= urls <= pages.keys(), "Sitemap coverage")
    check_feeds(root, posts, published)
    rules = (root / "robots.txt").read_text()
    robots = RobotFileParser()
    robots.parse(rules.splitlines())
    check(robots.site_maps() == [BASE + "sitemap.xml"] and
          "Content-Signal: search=yes, ai-input=yes, ai-train=yes" in rules, "Review crawler policy")
    for agent in ("Googlebot", "bingbot", "OAI-SearchBot", "ChatGPT-User", "GPTBot", "Claude-SearchBot",
                  "Claude-User", "ClaudeBot", "PerplexityBot", "Perplexity-User"):
        check(all(robots.can_fetch(agent, url) for url in urls | set(index["ai_press_kit"].values())), agent)
    print(f"Verified {len(posts)} articles, {len(pages)} HTML pages, {len(urls)} sitemap URLs, "
          f"{len(drafts)} excluded drafts, indexes, internal links, feeds and robots.txt.")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
