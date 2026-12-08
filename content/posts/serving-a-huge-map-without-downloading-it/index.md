---
title: "Serving a Huge Map Without Downloading It"
seoTitle: "Serving a Huge Map with PMTiles and MapLibre"
description: "Read a world map a few bytes at a time with PMTiles and MapLibre. Check range requests, ship cache-friendly updates, and measure when the map is useful."
author: "Clemens Schotte"
slug: "serving-a-huge-map-without-downloading-it"
date: "2026-12-08T08:00:00Z"
lastmod: "2026-12-08T08:00:00Z"
tags: ["PMTiles", "MapLibre", "CDN"]
categories: ["Maps"]
featuredImage: "featured-image.jpg"
featuredImageAlt: "A highlighted byte range lifted from an illustrated tiled coastline."
draft: false
---

A map of the world sounds like a reasonable thing to put on a website. A world map in one enormous file sounds like a reasonable way to get an angry phone call from whoever pays the bandwidth bill.

The trick is that putting a file on a server and downloading it to a browser are two different things. If I open a map of Amsterdam, I don't need the roads in Auckland. What I do need is a way for the browser to find the Amsterdam bytes without reading everything that came before them.

That's the part of PMTiles I find interesting. Not that the whole map can be one file, but that the browser can treat that file a little like a database without running a database server to read it.

The [ski map I wrote about in the previous post](/the-hotel-is-300-metres-from-the-lift/) is one reason to care about the delivery side. No one can use the pedestrian layer if they are still looking at a blank canvas.

## Start with a map that already works

[MapLibre's world demo](https://demotiles.maplibre.org/pmtiles/vector/) is a good starting point. Open it with the Network tab visible. Filter for `world.pmtiles`, then pan or zoom into an area you haven't visited. A new request can have exactly the same URL as an earlier one. Look at the request headers, not just the filename. The `Range` header tells you which part of the archive the browser wants.

[The PMTiles archive](https://docs.protomaps.com/pmtiles/) has a header and directories that point to where tiles live. To get a tile, the reader follows that index and asks the server for the relevant portion of the file. MapLibre GL JS can use the [`pmtiles` protocol handler](https://docs.protomaps.com/pmtiles/maplibre) to do that work. The style still decides what gets drawn. The archive is a delivery format, not a way to make ugly labels pretty. Unfortunately.

Here's the smallest check I know for whether a host can serve the bytes this setup needs. It uses the archive from the public demo, so you don't have to upload anything first:

```sh
archive=https://demotiles.maplibre.org/pmtiles/vector/world.pmtiles
curl -fsS --max-time 15 --max-filesize 16384 \
  --range 0-16383 --dump-header - --output /dev/null \
  --write-out '\nstatus=%{http_code}, downloaded=%{size_download} bytes\n' \
  "$archive"
```

The response to look for is `206 Partial Content`, `Content-Range: bytes 0-16383/<archive size>`, and 16,384 bytes downloaded. Change the range to `16384-32767` and check that the returned offsets change too. Run the same command against the hostname the browser really uses, not just the storage origin. A plain `HEAD` can tell you the object exists; it won't tell you that the edge served the right slice. If the archive is on another origin, check the [CORS configuration](https://docs.protomaps.com/pmtiles/cloud-storage) in a browser as well. Curl doesn't enforce the rules your browser does.

## Keep the map URL, change the file URL

Suppose the map data gets a weekly refresh. The tempting move is to upload a new `world.pmtiles` over the old one. I wouldn't do that. Imagine someone opens the map before the upload, then pans after it. An offset from the old directory might now land in a completely different place. A cache or reader can detect a changed version, but I would rather not make that my release strategy.

I'd give each build its own URL, such as `/tiles/world-2026-12-01.pmtiles`, and cache that file for a long time. The page can keep fetching the same `/map-release.json` URL. That small document points to a specific archive and should revalidate frequently. Load it once when you create the map so that an open tab stays on its chosen release. If a new build changes the tile schema, put the matching style in that same release too. There isn't much point in keeping the old tile bytes if you've handed the tab a style that expects new layer names.

The order matters: upload the archive, check a few ranges and a real map view through the CDN, then move the pointer. To roll back, move it back. Keep the previous files around for both rollback and open sessions. I like releases where the rollback is a small JSON change rather than an urgent attempt to upload the world again.

## Measure the map, not the file

A healthy `206` doesn't make a map fast. A cold browser can still spend time loading the renderer, discovering the index, fetching tiles, and getting fonts or sprites. A broad view with too many labels can spend longer drawing than downloading. And an empty canvas with a zoom button is technically a page load, but nobody was waiting for the zoom button.

I'd pick a single starting view and define "usable" before testing: the streets and place labels needed to orient yourself are visible. Record the time from navigation to that frame, the bytes transferred up to it, and how the first pan feels. Use the same viewport, device and network profile across runs. Compare fresh browser contexts with a repeat visit, and report browser and CDN cache state separately; switching off the browser cache doesn't magically make the CDN cold. Then look at the waterfall. Is the slow step the archive, the fonts, or the renderer doing more work than the view needs?

I'd start with a single regional archive and a static basemap. If several applications need the same hot tiles, or the first view pays for too many round trips, test [an edge tile endpoint](https://docs.protomaps.com/pmtiles/) against the direct range approach. If the map needs live availability, put it in a separate source; I wouldn't rebuild a basemap because somebody took the last room.

The question isn't how big a map I can put on a server. It's how little I have to send before someone's first useful view appears. The rest of the world can wait.
