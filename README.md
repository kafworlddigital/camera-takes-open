[![Camera Takes · KAF World Digital. Watch the simulated train journey.](docs/artwork/banner.png)](https://kafworlddigital.github.io/camera-takes-open/)

# Camera Takes

Record a webcam and an optional Chrome tab as separate local files, with one microphone and timestamped markers. Match a completed take to notes from [Spoken Notes](https://github.com/kafworlddigital/spoken-notes-open) or use Camera Takes on its own.

The demo and silent films simulate how notes and video fit together. They jump to a note automatically. With a real take, use the saved offset in your video player.

[**Try the train demo**](https://kafworlddigital.github.io/camera-takes-open/demo/) · [20-second simulation trailer](https://kafworlddigital.github.io/camera-takes-open/) · [60-second simulation tour](https://kafworlddigital.github.io/camera-takes-open/?tour) · [Download the source](https://github.com/kafworlddigital/camera-takes-open/archive/refs/heads/main.zip)

This developer build has been tested only with simulated inputs. Check your physical cameras and microphone with a short take first. Real camera feeds can have different delays.

## See two views of one moment

Open [the scene at 38.4 seconds](https://kafworlddigital.github.io/camera-takes-open/demo/#t=38400). The side and overhead views show the train at the same instant. Press **Play**, save a note of your own and select its timestamp to return.

The browser demo uses a simulated railway. It needs no camera, microphone or account. Open [docs/demo/index.html](docs/demo/index.html) from the downloaded folder to try it offline.

## Record your first take

You’ll need macOS 14 or later, Google Chrome, Python 3.9 or later and at least 2.5 GB of free space. No additional Python packages are required. Run the following from the repository root.

```sh
sh "Camera Takes.command"
```

1. Leave Terminal open. A local helper opens the recorder in Chrome.
2. With everyone’s permission, select **Preview camera** and check the picture and microphone meter.
3. Optionally select **Choose second tab** and share a camera feed you control. The whole tab is captured, including any page you navigate to. The second view uses the same microphone and skips tab audio.
4. Choose **Start recording**. Enter a marker and press **Return**. Choose **Stop & save** and wait for saving to finish.

## What you get

Open **Saved takes** to find the take under `~/Movies/Camera Takes`.

| File | Contents |
| --- | --- |
| WebM originals | One recording for each view |
| `session.json` | Times, markers and recording status |
| `Both views.mp4` | Side-by-side review when two views and FFmpeg are available |
| `Time links.json` | Matching note IDs and offsets for completed takes when a local Spoken Notes folder is available |

Recordings stay on your Mac. A camera service open in a shared tab may have its own storage and network behaviour.

## Connect Spoken Notes

Save a typed note in [Spoken Notes](https://github.com/kafworlddigital/spoken-notes-open) during a take on the same Mac. After saving the take, choose **Refresh links**. Look up the note’s offset in `Time links.json` and seek to it in your player. Camera Takes reads filenames and WAV headers. It leaves note text and audio samples alone.

For example, `"start_ms": 38400` means you can seek to **38.4 seconds** from the start of the recording. [See a complete example](TIMING.md).

[Recording and recovery guide](GUIDE.md) · [Timing format](TIMING.md) · [Development and tests](CONTRIBUTING.md) · [Credits and rights](NOTICE.md)

## Licence

The code is available under the [MIT licence](LICENSE). KAF World Digital retains all rights to the [branding, icons, artwork and videos](NOTICE.md).

Built by [KAF World Digital](https://github.com/kafworlddigital).
