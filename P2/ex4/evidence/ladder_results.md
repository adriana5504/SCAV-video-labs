# Exercise 4 — Encoding ladder evidence

## Request

```powershell
curl.exe --fail --max-time 600 `
  -F "file=@P2/video/BigBuckBunny.mp4" `
  -o P2/ex4/encoding_ladder.zip `
  -w "HTTP %{http_code}; bytes %{size_download}\n" `
  http://127.0.0.1:8002/video/ladder
```

Observed response: HTTP **200**, ZIP size **3,563,559 bytes** (about 3.56 MB).

## ZIP contents and FFprobe results

The ZIP contained three MP4 files. Each is H.264, `yuv420p`, 24 fps and 7.000
seconds long. The bitrate column is the measured video-stream bitrate from
FFprobe; the configured target is documented in the API's ladder table.

The inspection used:

```powershell
ffprobe -v error -show_entries "format=duration,size:stream=index,codec_type,codec_name,width,height,pix_fmt,bit_rate,avg_frame_rate,duration" -of json <rendition.mp4>
```

| Rendition | Resolution | Video bitrate | File size |
|---|---:|---:|---:|
| `bbb_720p.mp4` | 1280×720 | 2,101,616 bit/s | 1,959,051 bytes |
| `bbb_480p.mp4` | 854×480 | 963,949 bit/s | 963,503 bytes |
| `bbb_360p.mp4` | 640×360 | 595,181 bit/s | 640,683 bytes |

The source is only 1280×720, so the ladder contains only source-native
resolutions and does not upscale the input.

## Verification

- New endpoint test: `3 passed`.
- Full Docker suite: `79 passed`, `78.79%` coverage, one existing
  `httpx`/Starlette deprecation warning.
- The endpoint was tested against the live Compose API, and every ZIP member
  was inspected with `ffprobe`.
