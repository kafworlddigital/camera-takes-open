# Development

Run the local checks with Python 3.9 or later on macOS. The second command requires Google Chrome and FFmpeg.

```sh
python3 -B takes.py --test
python3 -B mock.py
```

The browser test uses a temporary Chrome profile, simulated video and silent audio. It covers one and two views, stopping with Escape, interrupted sessions and linking a note after the take. It does not establish hardware quality.

To build the optional launcher with Apple’s developer tools, run `bash script/build.sh`. Open `dist/Camera Takes.app` to start the same local helper in Terminal and open Chrome. See [the recorder panel](panel.html), [the Python helper](takes.py) and [the launcher](script/Launcher.swift).

The build script signs the app locally. It produces a developer build without a notarised installer. No build step starts a recording.

## Train demo

Run `node --test docs/demo/timeline.test.js` with Node.js 18 or later. Open `docs/demo/index.html` in a browser to check playback, a note written during the gap and a note written while paused.

## Reporting a problem

Use a short, reproducible example with invented notes and generated media. Include the macOS version, the command you ran, what you expected and what happened. For camera issues, include the Chrome version and number of views.

Keep personal notes, recordings, private tab addresses, session files and local paths out of public issues.
