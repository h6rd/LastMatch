# Troubleshooting

## The menu looks vanilla

1. Check that `gameinfo.gi` still contains the search path for your VPK. Game updates overwrite it.
2. Confirm the VPK contains `panorama/layout/dashboard.vxml_c`.
3. Run the game with `-console -condebug` and search the log:

   ```sh
   grep -iE 'd2pfx|last_match|panorama.*(error|fail)' "<dota>/game/dota/console.log" | tail -40
   ```

## `PATCH FAILED`

The game update changed a vanilla file. Extract the current files and open an issue with them:

```sh
Source2Viewer-CLI -i "<dota>/game/dota/pak01_dir.vpk" --vpk_filepath panorama/layout/dashboard_background_last_match.vxml_c -d -o out
Source2Viewer-CLI -i "<dota>/game/dota/pak01_dir.vpk" --vpk_filepath panorama/styles/dashboard_background_last_match.vcss_c -d -o out
```

## Stats show a dash

The values appear after the profile pages have loaded once. Wait a few seconds after the menu opens, or open your profile manually. Look for `d2pfx` lines in `console.log` for diagnostics.

## Now playing plate does not appear

- Check the feed: `curl -s localhost:8765/np.png -o /tmp/t.png && file /tmp/t.png`. A playing track gives an 816 x 144 PNG, nothing playing gives 2 x 2.
- Linux: `playerctl -a metadata` must list your player.
- Windows: the track must show up in the system volume flyout.
- Navidrome only lists tracks that the client reports as "now playing".

## Squares instead of letters on the plate

The font lookup uses `fc-match` on Linux and system fonts on Windows. Install a font that covers your script (for example Noto Sans CJK).
