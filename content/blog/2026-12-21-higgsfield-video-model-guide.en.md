---
title: "Higgsfield Video and Lipsync Models: A Living Field Guide"
date: 2026-12-21T12:00:00-05:00
lastmod: 2026-12-21T12:00:00-05:00
reviewed_at: 2026-12-21
slug: higgsfield-video-model-guide
author: Yoonsoo Park
description: "An ongoing catalog and hands-on field log of Higgsfield video and lipsync models: what is currently available across the CLI and Web Studio, which models we tested, their observed credit rates, and when each model works best."
maintenance_status: living
living_scope: "Updated as Higgsfield ships new video and lipsync models or reprices existing routes we benchmark."
categories:
  - AI
tags:
  - AI
  - Video Generation
  - Higgsfield
  - Measured
  - CLI
---

AI video platforms change faster than normal engineering docs can keep up with. On Higgsfield alone, a workflow that required two separate generation passes and 80+ credits one week can drop to a single pass under 30 credits a few weeks later when a new model lands.

This page is a **living catch-up log** for Higgsfield's video and talking-character (lipsync) lineup. Rather than publishing a one-off snapshot that goes stale next month, I keep the current catalog map, hands-on test results, observed credit rates, and model-selection rules in one place and update them whenever we evaluate a new release.

## Why Catch-Up Matters on Higgsfield

Two practical quirks make it easy to overpay or miss better routes if you only check Higgsfield once:

1. **The CLI catalog and Web Lipsync Studio do not expose the same models.** As of `higgsfield` CLI `v1.2.2`, `higgsfield model list` returns 160 total models (52 video), while the Web [Lipsync Studio](https://higgsfield.ai/lipsync-studio) lists 8 talking/lipsync models that do not appear in CLI `model list` at all (though jobs submitted on the web still appear in `higgsfield generate list` and can be awaited with `higgsfield generate wait`).
2. **Per-second credit rates vary by more than 10x across models solving similar tasks.** On the same 6-second voice clip, quotes on Higgsfield currently span from ~6 credits (`Kling Avatars 2.0` Standard) up to 144 credits (`Higgsfield Intone`).

Checking both catalogs before starting a batch takes five minutes and zero credits, and regularly saves 50% to 75% on generation spend.

## Current Higgsfield Video & Lipsync Model Map (December 2026)

To make the lineup easier to scan, it helps to group models by **input contract** rather than brand name.

### 1. Image + Audio (Single-Pass Talking / Avatars — Web Lipsync Studio)

These models take one portrait image plus an audio track and generate the full talking performance in a single pass.

| Model | Surface | Resolution | Max Audio | Observed / Quoted Rate | Notes |
| --- | --- | --- | --- | --- | --- |
| **Kling Avatars 2.0** (`kling_speak`) | Web | 720p (Std) / 1080p (Pro) | **Up to 5 min** | Std `~1.0 cr/s`, Pro `~2.0 cr/s` | Tested Std (5.9 s = 6 cr) and 4 Pro clips (10.8–17.0 s = 22–35 cr) |
| **Kling 2.6 Lipsync** | Web | 1080p | 10 s | Not quoted | Shorter cap than Avatars 2.0 |
| **Wan 2.5 Speak / Speak Fast** | Web | 480p–1080p | 10 s | Not quoted | Older Wan talking generation |
| **Higgsfield Speak 2.0** | Web | 720p | 15 s | `20–31 cr` for 6 s | Pricier than Kling Avatars 2.0 at lower res |
| **Infinite Talk** | Web | 480p–720p | 15 s | `21–84 cr` for 6 s | High cost for 480p–720p output |

### 2. Video + Audio (Lip-Sync Dubbing — Web Lipsync Studio)

These models keep an existing video's body motion, camera, and framing while re-driving the mouth to a new audio track.

| Model | Surface | Resolution | Max Duration | Observed / Quoted Rate | Notes |
| --- | --- | --- | --- | --- | --- |
| **Sync Lipsync 3** (`sync_so`) | Web | Up to 4K | 15 s | `~3.0 cr/s` of input video | Tested across 6 s–14 s clips (`18.48–42.48 cr`) |
| **Kling Lipsync** | Web | 720p | 15 s | Not quoted | 720p cap |

### 3. Start/End Frames & General Video (CLI `v1.2.2` + Web)

The CLI exposes 52 video models across several families (`wan2_7`, `wan3_0`, `wan3_0_prime`, `happy_wan`, `happy_wan_prime`, `magi_2`, `seedance_2_0`, `seedance_2_5`, `kling2_6`, `kling3_0`, `kling3_0_turbo`, `kling_o3_flf`, `kling_o3_image_reference`, `kling_video_edit`, `kling4_0`, `kling_4_0_flash`, `kling_4_5_preview`, `intone`, `veo3_1`, `veo3_1_lite`, `grok_video_v15`, `minimax_h3`, `muse_video_2_0`, `gemini_omni_flash_1_2`, `flux_3_video`). The ones most relevant to controlled character motion and audio-driven clips are below:

| Model (`CLI ID`) | Start + End Frame Lock | Audio Input Together | Max Duration | Observed / Quoted Rate | Notes |
| --- | --- | --- | --- | --- | --- |
| **Wan 2.7** (`wan2_7`) | Yes | **Yes** | 15 s | 720p `1.5 cr/s`, 1080p `2.5 cr/s` | Tested 720p 7 s (`10.5 cr`); rare 1-call CLI `start+end+audio` |
| **MAGI-2 Frames** (`magi_2`) | Yes | No (mutually exclusive with frames) | **30 s** | 1080p `2.5 cr/s` | Tested 6 s–14 s (`15–35 cr`); strong fixed-camera stability |
| **Seedance 2.5** (`seedance_2_5`) | Yes (`omni_reference`) | Yes | 15 s | 480p `3.0 cr/s`, 720p `7.0 cr/s` | Tested 480p 6 s (`18 cr`) and 14 s (`42 cr`) |
| **Wan 3.0 / Prime** (`wan3_0`) | Check per schema | Separate mode | 15 s | Pending test | On watchlist for next catch-up pass |
| **Kling 4.0 / 4.5 Preview** (`kling4_0`, `kling_4_5_preview`) | Image / frames | Check per schema | 10–15 s | Pending test | On watchlist for next catch-up pass |
| **Higgsfield Intone** (`intone`) | Single image | Yes | 12 s | `144 cr` (6 s) / `240 cr` (12 s) | Quoted `20–24 cr/s`; skipped on cost |

### 4. Built-In Video Utilities (CLI)

Higgsfield also exposes post-processing utility models in the CLI (`sam_3_video`, `video_background_remover`, `video_deflicker`, `topaz_video`, `fps_boost`). We have not needed paid utility passes yet because local matting and compositing handle static-background extraction at zero credits, but they are worth tracking for complex moving-camera footage.

## Hands-On Test Results

All five tested models below were evaluated on the same benchmark style: a **fixed-camera 2D hand-painted character portrait** paired with clean **48 kHz mono voice clips** (ranging from 5.9 s to 17.0 s), checking lip-to-WAV alignment, pause behavior, facial/wardrobe consistency, and framing stability.

### 1. Kling Avatars 2.0 (`kling_speak`) — Best Lip-Sync Acting & Cost Efficiency

- **Runs tested:**
  - **Standard (720p):** 5.9 s audio → **6.00 cr** (`1280×720 @ 30 fps`, 7.20 s output with an automatic 1.3 s calm resting tail).
  - **Pro (1080p):** 4 production clips spanning **10.80 s to 17.01 s** (`22 cr`, `28 cr`, `31 cr`, `35 cr` — consistent `~2.05 cr/s`; all returned `1920×1072 @ 30 fps`).
- **Where it excelled:**
  - Produced the most natural lip shapes, jaw/cheek coordination, blinking, and subtle head/hand acting of every model we tested.
  - Locked onto the source WAV with **`0.0 ms` lag** (`0.9999` normalized waveform correlation, `1.0000` 50 ms envelope correlation) across every single run from 5.9 s up to 17.0 s.
  - When fed a character on a **plain solid neutral backdrop**, it kept the backdrop completely uniform across 10–17 s clips, making clean local alpha matting straightforward.
  - Supports audio up to **5 minutes** in one pass at roughly `1 cr/s` (Standard) or `2 cr/s` (Pro) — about **65–70% cheaper** than a two-pass motion + lip-sync pipeline.
- **Practical watch-outs observed:**
  - **No `end_image` slot:** Because you only supply one input image, the final pose is not pixel-locked to a target frame (easy to handle with a short settling blend or cut, less ideal if you need an exact seamless loop without post-processing).
  - **Pro output dimensions:** Pro returned `1920×1072 @ 30 fps` (nearest multiple-of-16 height to 1080) rather than `1920×1080 @ 48 fps`; a simple Lanczos resize back to `1920×1080` aligned cleanly with the reference portrait.
  - **Occasional bottom-margin text hallucination on long clips:** Across our 4 Pro runs (10.8–17.0 s), Kling hallucinated pseudo-CJK subtitle text near the bottom margin (`y ~ 960–1070`) on 3 of 4 clips — even when prompted explicitly with `"Strictly no subtitles, no captions, no text"`. Plan a visual QA pass or a clean lower-margin mask/crop when using Kling Pro on longer clips.

### 2. Wan 2.7 (`wan2_7`) — Best Single-Pass CLI Model with Start/End Frame Lock

- **Run tested:** 720p, 7 s → **10.50 cr** (`1280×720 @ 30 fps`, 210 frames) with `start_image`, `end_image`, and `audio` passed together in a single CLI call.
- **Where it excelled:**
  - One of the very few models on Higgsfield that accepts **`start_image` + `end_image` + `audio` simultaneously** in one automated CLI request (whereas `magi_2` rejects audio when frame slots are used).
  - Kept `0.0 ms` WAV alignment (`0.9994` waveform correlation, `1.0000` envelope correlation) and held both boundary poses tightly (`9.27` start / `8.47` end mean absolute RGB diff against the reference still).
  - Costs `1.5 cr/s` at 720p and `2.5 cr/s` at 1080p (~55–60% cheaper than two-pass `MAGI-2 + Sync 3`).
- **Where it trailed:**
  - In direct side-by-side comparison on the same voice clip, mouth articulation and subtle facial acting felt slightly stiffer than `Kling Avatars 2.0`, and duration caps at **15 seconds**.

### 3. MAGI-2 Frames (`magi_2`) — Best Fixed-Camera Silent Motion & Boundary Fidelity

- **Runs tested:** 1080p silent clips from 6 s to 14 s (`15.00–35.00 cr` at `2.5 cr/s`), using identical `start_image` and `end_image` frames with prompt enhancement off.
- **Where it excelled:**
  - Consistently preserved fixed camera framing, lighting, wardrobe texture, hands, and background props across up to **30 seconds** (`8.57–10.88` boundary RGB diff vs the input frame).
  - Reliable choice when you need controlled gesture or environmental motion that must start and end on exact approved frames.
- **Limitation:**
  - Cannot combine `start_image`/`end_image` with audio references, so any spoken clip requires a separate lip-sync pass afterward.

### 4. Sync Lipsync 3 (`sync_so`) — Best for Re-Dubbing an Already-Approved Motion Clip

- **Runs tested:** 6 s to 14 s Web Lipsync Studio passes (`18.48–42.48 cr` at `~3.0 cr/s`, plus a `9.60 cr` 3.2 s isolated excerpt retry).
- **Where it excelled:**
  - Preserved the underlying body motion, head turns, and framing of an existing video while re-driving the lips to match a new WAV (`0.9999` audio alignment).
- **Practical watch-outs observed:**
  - **Web-only submission** as of CLI `v1.2.2` (though results can be polled and downloaded from the CLI).
  - The Web UI defaults to `sync_mode=bounce`, which trims the returned video to the exact WAV length rather than keeping a trailing silent tail.
  - If the silent source video already settled into a closed smile before the WAV's final words, Sync 3 can under-articulate the last phrase.

### 5. Seedance 2.5 (`seedance_2_5`, `omni_reference`) — Weak Fit for Locked-Camera Lipsync

- **Runs tested:** 480p at 6 s (`18 cr`) and 14 s (`42 cr`) with start frame, end frame, expression reference, and WAV attached.
- **Why we did not adopt it for this workload:**
  - Even with both boundary frames supplied, framing, hand placement, and sweater details drifted noticeably (`28.25–28.71` boundary RGB diff vs `8.57–10.88` on `MAGI-2` and `Wan 2.7`).
  - Speech pause timing shifted relative to the input WAV (for example, a quiet interval shifting from `1.08–1.82 s` in the original recording to `1.22–2.80 s` in the generated track), breaking alignment when played back against the original voice file.

### Models Audited and Skipped on Cost / Spec (0 Credits Spent)

Before spending credits, schema and price checks ruled out three candidates for our workload:

- **Higgsfield Intone (`intone`):** Quoted `144 cr` for 6 s and `240 cr` for 12 s (`20–24 cr/s`) — roughly 10x the cost of `Kling Avatars 2.0` Pro.
- **Higgsfield Speak 2.0:** Quoted `20–31 cr` for 6 s at 720p (higher cost and lower resolution than `Kling Avatars 2.0` Pro at `~14 cr` for 6 s).
- **Infinite Talk:** Quoted `21–84 cr` for 6 s at 480p–720p.

## Quick Picker: When Each Model Works Best

| Scenario | Recommended Model | Why |
| --- | --- | --- |
| Best lip-sync acting, long dialogue (>15 s), or lowest cost per second | **Kling Avatars 2.0** (Pro 1080p / Std 720p) | Best mouth/face acting, `0.0 ms` sync, up to 5 min, `~1–2 cr/s` |
| Single-pass CLI automation requiring exact `start_image` + `end_image` + `audio` (`<= 15 s`) | **Wan 2.7** (`wan2_7`) | Only tested CLI model that accepts both boundary frames and audio in one call |
| Silent fixed-camera motion or exact start-to-end loop (up to 30 s) | **MAGI-2 Frames** (`magi_2`) | Tightest camera, wardrobe, and start/end frame preservation up to 30 s |
| Re-dubbing an already-approved video clip to a new voice track (`<= 15 s`) | **Sync Lipsync 3** (`sync_so`) | Keeps source body acting intact while syncing lips to the new WAV |

## Zero-Credit Catch-Up Routine Before Every New Batch

Because Higgsfield adds models frequently without unifying CLI and Web surfaces, running this five-minute zero-credit check before any new production batch catches new winners early:

```bash
# 1. Check live credit balance and recent job history
higgsfield account status
higgsfield generate list --size 10

# 2. Scan for newly added video models in the CLI catalog
higgsfield model list --type video

# 3. Inspect exact input slots (e.g., whether start_image + end_image + audio coexist)
higgsfield model get wan2_7

# 4. Quote exact cost before submitting anything
higgsfield generate cost wan2_7 --param duration=7 --param resolution=1080p
```

After checking the CLI, open [Higgsfield Lipsync Studio](https://higgsfield.ai/lipsync-studio) in a browser to check for Web-only avatar/dubbing releases and live button credit quotes before committing a batch.

## Update Log

- **2026-12-21 — Initial field guide published:** Audited 52 CLI (`v1.2.2`) video models and 8 Web Lipsync Studio models. Added hands-on test measurements for `Kling Avatars 2.0` (Standard 720p and Pro 1080p), `Wan 2.7`, `MAGI-2 Frames`, `Sync Lipsync 3`, and `Seedance 2.5`, plus 0-credit pricing audits for `Intone`, `Higgsfield Speak 2.0`, and `Infinite Talk`.
- **Next on the watchlist:** `Wan 3.0` / `Wan 3.0 Prime`, `Kling 4.0` / `Kling 4.5 Preview`, and tracking whether Web Lipsync Studio models gain direct CLI submission support.
