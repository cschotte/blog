---
title: "Building a 3D ski map of Zermatt with MapLibre"
seoTitle: "A 3D ski map with MapLibre and an Overture Maps extension"
description: "Inside my Zermatt demo: terrain tiles, Swiss aerial imagery, selectable ski lifts, and a DuckDB query for adding Overture building footprints at village scale."
author: "Clemens Schotte"
slug: "the-hotel-is-300-metres-from-the-lift"
date: "2026-12-07T08:00:00Z"
lastmod: "2026-12-07T10:52:00Z"
tags: ["MapLibre", "Overture Maps", "DuckDB", "Cartography"]
categories: ["Maps"]
featuredImage: "featured-image.jpg"
featuredImageAlt: "Zermatt ski demo showing hotel results beside aerial imagery with coloured pistes and lift stations."
draft: false
---

Hotel Plateau Rosa was a good pin to test my Zermatt ski map with. The coordinates I put in the demo are 7.74192° E, 46.01388° N. My point for the Zermatt lift station is 7.74160° E, 46.01360° N. That puts them roughly 40 metres apart on a flat map. It's a surprisingly precise answer for two points that say nothing about which door you walk out of.

I wanted to see how much of the mountain I could explain in a browser. I built the demo in a single HTML file with MapLibre GL JS 5.6.1. The interesting decisions were what to draw as pixels, what to keep as features, and what to do when someone taps a two-pixel line on a phone.

## Giving an aerial photograph some height

The first screenshot shows an early version. Look at the exposed rock and the cuts across the slope. The photograph has plenty of detail, but try following a single ski run from this view.

![Early Zermatt demo with the hotel and attraction list beside an oblique aerial view of the rocky slopes.](zermatt-imagery.jpg)

*Early demo, cropped. Terrain from Mapterhorn and swissALTI3D, aerial imagery © swisstopo; satellite imagery from EOX Sentinel-2 cloudless, modified Copernicus Sentinel data.*

MapLibre reads two different kinds of tile to make that view. SWISSIMAGE orthophotos supply the surface colour. Mapterhorn's digital elevation model supplies the heights. The elevation tiles look like ordinary images to the browser. Setting the encoding to `terrarium` tells the renderer how to decode their colour channels into elevation. Here is the relevant part of my style:

```js
const elevation = {
  type: 'raster-dem',
  tiles: ['https://tiles.mapterhorn.com/{z}/{x}/{y}.webp'],
  tileSize: 512,
  maxzoom: 17,
  encoding: 'terrarium',
  attribution: 'Mapterhorn · swissALTI3D © swisstopo'
};

// In the MapLibre style:
// sources: { elevation, ... },
// terrain: { source: 'elevation', exaggeration: 1.12 }
```

The opening camera looks across the valley at a pitch of 73 degrees and a bearing of −125 degrees. I used a small amount of vertical exaggeration, 1.12, to make the ridges easier to read. That choice matters if you're tempted to judge a walk from the picture. Both the exaggeration and the camera angle change how steep it looks. The demo also has a flat Leaflet fallback if the 3D map cannot initialise.

## Why the pistes are pixels and the lifts are features

In a later version I put transparent OpenSnowMap piste tiles above the aerial layer. Compare the lower half of these two screenshots. You can now follow the coloured runs across the same dark hillside. I could also switch on swisstopo's winter cartography without rebuilding the terrain.

![Later Zermatt demo showing coloured piste lines crossing the imagery and dashed lifts connecting gold station dots.](zermatt-pistes.jpg)

*Later demo, cropped. Piste overlay © OpenSnowMap (CC BY-SA), © OpenStreetMap contributors. Terrain and imagery credits as above. The imagery shows the landscape at capture time, not today's snow cover.*

The trade-off with a raster overlay is easy to miss. A red piste is already painted into the tile. A click gives me a location on the map, but the pixel has no piste ID I can use to open a details panel. For the four lift connections I wanted selection, so I kept the geometry in JavaScript. Each lift has an ID and an ordered array of station keys. Mapping those keys to coordinates gives me a GeoJSON `LineString`.

![Schematic of the six station coordinates used for the Matterhorn Express line in the demo.](lift-geometry.png)

*The Matterhorn Express as the code sees it. Each bend is a station in my array. The segments are schematic connections.*

One geometry does three jobs. I draw a pale casing under the dashed line so it survives both bright snow and dark forest. A selection layer highlights the chosen lift by ID. Then I draw one more line over exactly the same coordinates:

```js
{
  id: 'lift-hit',
  type: 'line',
  source: 'lifts',
  paint: { 'line-width': 14, 'line-opacity': 0 }
}
```

The visible stroke is only 2.5 pixels wide. The invisible 14-pixel stroke is the click target. When somebody taps it, the handler reads the feature ID and selects the corresponding lift in the same interface used by the list. Widening that last line makes the lift easier to pick without painting a motorway across the mountain.

## Where I would add Overture Maps

The demo ships with six hand-picked hotels, three attractions and a small station dictionary. Overture is the next layer I would add. I'd start in the village with the **Buildings** theme. A footprint gives a hotel pin some physical context, especially when two properties share a block. I'd use **Places** to find candidate hotel records and **Transportation** to investigate nearby pedestrian connections. I'd keep the curated lift IDs and the specialist piste layer.

For a first pass, a small GeoJSON file is enough. Here is the DuckDB extract I would start with. Replace `<release>` with a published Overture release ID. Keeping that ID in the build makes it possible to reproduce the map after the next data update.

```sql
INSTALL spatial;
LOAD spatial;
INSTALL httpfs;
LOAD httpfs;
SET s3_region = 'us-west-2';

COPY (
  SELECT id, names.primary AS name, geometry
  FROM read_parquet(
    's3://overturemaps-us-west-2/release/<release>/theme=buildings/type=building/*'
  )
  WHERE bbox.xmin <= 7.765 AND bbox.xmax >= 7.730
    AND bbox.ymin <= 46.032 AND bbox.ymax >= 46.010
) TO 'zermatt-buildings.geojson' WITH (FORMAT GDAL, DRIVER 'GeoJSON');
```

Those four comparisons keep footprints whose bounding boxes overlap my village window, including buildings that straddle its edge. They leave the original geometry intact. I'd serve the export alongside the map, register it as a GeoJSON source, and insert a fill layer before the pistes:

```js
// Run after the map's load event.
map.addSource('village-buildings', {
  type: 'geojson',
  data: './zermatt-buildings.geojson'
});
map.addLayer({
  id: 'building-footprints',
  type: 'fill',
  source: 'village-buildings',
  minzoom: 15,
  paint: { 'fill-color': '#f5cb83', 'fill-opacity': 0.45 }
}, 'ski-runs');
```

At the opening zoom of 13.05, the buildings stay out of the mountain view. Zoom into the village and they appear beneath the ski overlays. For dozens of resorts I'd tile the footprints and serve versioned vector tiles. Hotel availability could then change independently of the geometry. For one village I'd keep the GeoJSON until the download size or rendering time gave me a reason to do more.

## Back to those 40 metres

The next thing I'd inspect is where the hotel point falls relative to its footprint. Then I'd look for the public entrance to the lift and a connected pedestrian path between the two doors. A nearby Overture road segment is a candidate for that investigation. To report a walking distance, I'd need a connected graph with pedestrian access, the correct entrances and evidence that the connection is usable in winter.

Until then I'd happily let someone tap the Matterhorn Express, see its stations and explore the slope in 3D. I'd leave the walking time off the hotel card. There's quite a difference between the precision of the coordinates I typed and the precision of the answer I can give.

### Sources and implementation references

- [MapLibre GL JS terrain example](https://maplibre.org/maplibre-gl-js/docs/examples/3d-terrain/) and [Mapterhorn data access](https://mapterhorn.com/data-access/)
- [swisstopo SWISSIMAGE](https://www.swisstopo.admin.ch/en/orthoimage-swissimage-10), [EOX Sentinel-2 cloudless](https://s2maps.eu/) and [OpenSnowMap](https://www.opensnowmap.org/)
- [Overture Buildings](https://docs.overturemaps.org/guides/buildings/), [DuckDB examples](https://docs.overturemaps.org/getting-data/duckdb/) and [Overture attribution guidance](https://docs.overturemaps.org/attribution/)
