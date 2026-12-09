---
title: "A Shared Platform Is a Product, Not an Org Chart"
seoTitle: "A Shared Platform Is a Product, Not an Org Chart"
description: "Three maps can agree on where a ferry terminal is and still send pedestrians to the wrong door. Here is where I would start with a shared maps platform."
author: "Clemens Schotte"
slug: "a-shared-platform-is-a-product-not-an-org-chart"
date: "2026-12-09T08:00:00Z"
lastmod: "2026-12-09T08:00:00Z"
tags: ["Product Management", "Platform Strategy", "Geospatial"]
categories: ["Business"]
featuredImage: "featured-image.jpg"
featuredImageAlt: "Three illustrated maps showing different points, with dotted lines converging on one pedestrian entrance."
draft: false
---

Imagine a ferry terminal with three points on three maps. The first is where the ferry docks. The second is where cars queue. The third is a door pedestrians can actually walk through. All three are correct. Send someone with a suitcase to the first one and see how much they care.

This is how I like to think about a shared maps platform. It is tempting to begin with the three teams that own those maps, draw a box around them and call the result a platform. I would rather start with the person with the suitcase. What does the first team need to send that person to the right door? And why would that team trust someone else's service to do it?

## Start with the problem one team would pay to get rid of

Let’s invent a small travel company. Its destination guide needs a point for the terminal. Its navigation team needs to distinguish entrances. Its support team needs to explain why an address leads to a locked gate. Each has a map, and each has a good reason for drawing it differently.

I would start with navigation. Give that team a small, versioned dataset of pedestrian entrances for one city’s ferry terminals. Each record gets a stable entrance ID, the terminal it belongs to, coordinates and a source. When there is no verified pedestrian entrance, return “unknown.” Do not quietly substitute the terminal’s centre point. That makes for a lovely demo and a miserable walk.

It sounds like a small change, which is exactly why I like it. You can compare the new result to the old one without migrating the rest of the map. You can also find out quickly whether the painful part was the missing data, the integration, or keeping the data current. Those are three different problems; they don’t deserve the same roadmap.

## The first hard decision is what to leave alone

The destination guide might ask to move its map to the shared renderer at the same time. It’s a reasonable request. If you already have people in a room talking about maps, why not fix the other map too?

Because now you won’t know why the pilot worked or failed. The navigation team might spend the month fixing style regressions instead of finding out whether it can stop patching entrances by hand. I’d leave the renderer and both teams’ interfaces alone. Share the entrance data, not the whole stack. I’d make an exception only if the existing client genuinely can’t consume the data without a bigger change. In that case I’d reconsider the pilot before I quietly doubled it.

I ran into a version of that choice when I [rewrote CaveRace 2](/caverace-2/). I wanted to keep the original levels and gameplay, not all the machinery they used to run on. Here the choice is almost the reverse: keep the products people already use, and agree on the one piece underneath them that’s worth sharing.

## Write down who gets the awkward call

If someone reports a locked gate on Saturday, “we jointly own the platform” isn’t an answer. One team needs to own the shared entrance record: what counts as a verified source, how a correction goes out, and which versions are still supported. The navigation team should own what its customer sees, including the fallback if an entrance is unknown. A named sponsor should settle priority conflicts neither team can resolve, not make routine calls about individual records.

I’d also agree on who can turn the integration off. If the new feed starts sending people to the wrong place, the navigation team shouldn’t have to wait for the next platform meeting to switch back. Knowing how to leave makes it easier to agree to try the thing in the first place.

## The pilot fits on one page

This is the page I’d want both teams to fill in before building anything. The scope and measures below are proposals, not results.

| Question | Proposed answer |
| --- | --- |
| Who goes first? | Navigation, for pedestrian access to ferry terminals in one city. Name one delivery owner on each team. |
| What does the adopter get? | A versioned entrance feed, an example integration, and one place to report corrections. No new renderer. |
| What is the baseline? | Before integrating, use a small fixed list of verified entrances and record where the current product sends a pedestrian. Keep unknowns separate from wrong answers. |
| How do we judge it? | Re-run the same list. Look for fewer wrong endpoints without hiding misses behind more “unknown” answers. Time how long a verified correction takes to reach the product, and track how much manual work each team still does. |
| When do we decide? | At an agreed review date, with thresholds set after the baseline and before the rollout. If the data isn’t better, corrections aren’t easier, or the adopter still needs the old spreadsheet, fix the specific problem or switch back. Don’t sign up the next team yet. |

If the pilot works, I’d ask a second team to try it without a private tour of the code. The support team might need the same entrance ID and a public-facing name, but it shouldn’t need to learn how the navigation client works. If it does, we’ve built a useful feature for the first team, not a platform. That’s still a respectable result. It just earns a different next investment.

A box on an org chart can tell me where to take a complaint. I’d much rather build something that gets the person with the suitcase to the right door.
