# Exercise 5 — HLS verification

## Packaging command

The current ladder ZIP from Exercise 4 was extracted to a temporary input
directory and packaged with the revised three-rung script:

```powershell
Expand-Archive -LiteralPath P2/ex4/encoding_ladder.zip -DestinationPath P2/ex5-stream/_ladder-input -Force
python P2/ex5-stream/package_hls.py P2/ex5-stream/_ladder-input --out-dir P2/ex5-stream/hls --segment-time 4
```

The temporary input directory was removed after packaging. The script now
contains only 720p, 480p and 360p in `RUNGS`; no 1080p playlist or segment is
part of the result.

## Master playlist

`P2/ex5-stream/hls/master.m3u8` contains these three variants:

```text
#EXT-X-STREAM-INF:BANDWIDTH=2500000,RESOLUTION=1280x720
720p/index.m3u8
#EXT-X-STREAM-INF:BANDWIDTH=1000000,RESOLUTION=854x480
480p/index.m3u8
#EXT-X-STREAM-INF:BANDWIDTH=600000,RESOLUTION=640x360
360p/index.m3u8
```

Each media playlist is VOD, has two segments of approximately 4.04 s and
2.96 s, and includes `#EXT-X-INDEPENDENT-SEGMENTS` so the player can switch at
segment boundaries.

| Variant | Segment files | Resolution | Codec | FPS |
|---|---:|---:|---|---:|
| 720p | 2 | 1280×720 | H.264 | 24 |
| 480p | 2 | 854×480 | H.264 | 24 |
| 360p | 2 | 640×360 | H.264 | 24 |

All six `.ts` files were probed with `ffprobe`; their durations and stream
resolutions match their corresponding playlists.

## Player

Serve the player over HTTP (rather than opening the HTML with `file://`):

```powershell
python -m http.server 8000 --directory P2/ex5-stream
```

Open <http://127.0.0.1:8000/player.html>. The player loads
`hls/master.m3u8` through hls.js, starts at 720p, and offers 720p/480p/360p in
the manual quality selector. It displays the active resolution after each
level switch. Use browser DevTools Network throttling while selecting the
renditions, or choose each quality manually and record the player screen.

A local static-server check returned HTTP 200 for `player.html`,
`hls/master.m3u8` and the 720p media playlist. The fetched master playlist is
saved as `master-from-http.m3u8` beside this report.

The player was then improved without changing the HLS packaging: it has an
AMOLED-black responsive layout, a manual 720p/480p/360p selector, telemetry to
the right of the video on wide screens, square video corners, bitrate/
bandwidth/buffer/frame telemetry, buffering and fatal-error feedback, and
accessible labels. The Available qualities section, Auto option, and
switch-history panel were deliberately not implemented.
