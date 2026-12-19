# How it works

## Build pipeline

1. **Locate the game.** Steam library folders are read from `libraryfolders.vdf` (and the registry on Windows).
2. **Extract vanilla files.** `Source2Viewer-CLI` decompiles these files out of `pak01_dir.vpk`:
   `dashboard.vxml_c`, `dashboard_background_manager.vxml_c`, `dashboard_background_last_match.vxml_c`,
   `dashboard_background_last_match.vcss_c` and `dashboard_page_home.vxml_c`.
3. **Patch.** The XML is parsed and edited structurally, not text-replaced:
   - `dashboard.xml` and `dashboard_background_manager.xml` get `override-background="DOTADashboardBackgroundLastMatch"`.
   - `dashboard_background_last_match.xml` gets the wallpaper movie, a glass card wrapped around the vanilla `DetailsContainer`, the stats row, the now-playing plate and the hero toggle. The black fade overlay is removed.
   - The vanilla CSS gets `assets/overlay.css` appended.
   - `assets/d2pfx_stats.js` is added as a menu script.
4. **Compile** the sources to `.vxml_c`, `.vcss_c`, `.vjs_c`.
5. **Pack** everything plus the video into a VPK (v2, data embedded, no external archives).

Each patch looks for anchors by id or tag. When an anchor is missing the build fails with the name of the element instead of producing a broken mod.

## Blur

Panorama has no reliable backdrop blur here, so the glass card contains a second copy of the wallpaper video, offset so it lines up with the real one, blurred and clipped to the card. This assumes the wallpaper is aligned like the main background (centered, full height).

## Stats card values

Communication score, behavior score and MMR are dialog variables filled by the game only inside the profile pages. The menu script finds those labels once they exist and copies their text to the card. On startup it opens the profile pages for a moment and returns home so the values are available without visiting them manually.

## Now playing

```text
player (MPRIS / Windows media controls / Navidrome)
        |  poll every ~2 s
        v
   lastmatch-np  --renders-->  PNG plate  --serves-->  http://127.0.0.1:8765/np.png
                                                         ^
                                       menu script reloads it every ~3 s
```

Two stacked images are swapped so the plate never flashes while reloading. A 2x2 transparent PNG means nothing is playing and the plate collapses.
