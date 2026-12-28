# Camera Takes for macOS

Record a webcam and microphone, with the option to add video from one camera tab in Chrome. The recorder works on its own. When Spoken Notes Local is present, saved takes also list the IDs of notes made at the same time.

## Start

Use macOS 14 or later, Google Chrome and Python 3.9 or newer. No Python packages are required. FFmpeg is optional for a combined MP4 and recovery. The helper looks for `ffmpeg` on your PATH and in the usual Homebrew locations. Leave at least 2.5 GB free to start and more for long recordings.

Open Terminal in this folder and run

```sh
sh "Camera Takes.command"
```

Keep Terminal open. A local page opens in Chrome. Its server listens only on this Mac. Camera Takes makes no external requests. Keep the temporary page address to yourself.

1. Get permission from everyone involved. Click **Preview camera** and allow Chrome to use the camera and microphone. Check the picture and microphone meter. Choose the inputs in Chrome if necessary.
2. For a second angle, use **Choose second tab** and select a camera tab you control. Check both previews. Sharing records everything visible in that tab, even if you navigate elsewhere. Both original files use the same microphone. Tab audio is excluded.
3. Set a time limit and click **Start recording**. To add a marker, enter a label and press Return. Keep the Mac awake.
4. Use **Stop & save** or Esc in the recorder tab. In preview, Esc releases devices without recording. Leave the tab open until saving finishes. Stop any other camera app and Spoken Notes Local separately.
5. Choose **Saved takes** to open `~/Movies/Camera Takes`. Wait for any combined review to finish before quitting. Close the tab. The helper exits after three idle minutes. To quit sooner, press Control-C in its Terminal after all saves and reviews are complete.

## Files and recovery

Each folder contains the original WebM files and `session.json` with the times, markers and recording flags. With FFmpeg, two views also produce `Both views.mp4` using one microphone track. A slow second feed may appear out of sync. If export fails, both original recordings remain available.

An interruption can lose the last seconds. Wait at least 15 seconds after the last write. Under **Recent takes**, use **Older takes** and **Newer takes** to move through ten recordings at a time. Choose **Recover** beside the interrupted recording. This requires FFmpeg and tries to copy playable data into separate MKV files. The list shows which views were recovered and which are missing. Inspect the end of each result. An empty or damaged recording may be unrecoverable.

## Local note timing

Camera Takes looks in `~/Library/Application Support/Spoken Notes Local/Clips` for IDs formed from a Unix start time in milliseconds, an underscore and twelve lowercase hexadecimal characters. It uses WAV headers for mono 16 kHz, 16-bit PCM duration and treats a typed TXT note as a point in time. It skips incomplete headers and reads no note text or audio samples. Use **Refresh links** once outstanding notes have finished saving.

After a take is saved, Camera Takes creates `Time links.json` if it can read the local Clips folder. An empty list (`[]`) means the check found no matching notes. If the folder was missing, save a note in Spoken Notes Local, then choose **Refresh links** beside the saved take to run the check. Open and partially recovered takes have no confirmed end time, so Camera Takes skips them.

Each link contains only the clip ID and the overlap boundaries in milliseconds from the start of the take. Equal boundaries indicate a point. The end of the take is excluded. If a long pause or clock change interrupts recording, links stop at the last reliable time shown under **Recent takes**. A time match alone says nothing about the content or anyone’s attention.

## Synthetic checks

```sh
python3 -B takes.py --test
python3 -B mock.py
```

The first command checks local writes, sequence errors, note timing and access to older takes in a temporary folder. **Run checks** does the same. The second requires Chrome and FFmpeg. It uses a temporary browser profile, generated video and silent audio to check both recording modes, markers, stop, Esc, combined export and recovery. Neither test uses a physical camera or microphone. Check real input quality with a short take before relying on the recorder.
