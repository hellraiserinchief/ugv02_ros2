# 12. Audio: the ReSpeaker

How the ReSpeaker works, what we measured on our board, and how the `ugv02_audio` node uses it.

## The device

The ReSpeaker Mic Array v2.0 (USB `2886:0018`) has four microphones and an XMOS XVF-3000 chip that does audio processing on the board. It shows up as two things:
1. **A USB sound card**, in the standard USB audio class, so Linux needs no special driver. `/proc/asound/cards` shows it as card 2: `ArrayUAC10 ... ReSpeaker 4 Mic Array (UAC1.0)`.
2. **A USB control interface**, used to read direction of arrival (DOA) and voice activity (VAD), and to change processing parameters. It needs `pyusb` (`python3-usb`, Dockerfile step 8).

## ALSA basics

**ALSA** is Linux's sound layer. Devices are addressed as `hw:CARD,DEVICE`, e.g. `hw:2,0`. Its command-line tools are `arecord` and `aplay`.

```bash
cat /proc/asound/cards                    # sound cards and their numbers
arecord -l                                # capture devices
cat /proc/asound/card2/stream0            # formats, channels and rates the USB card offers
arecord -D hw:2,0 -f S16_LE -r 16000 -c 6 -d 3 /tmp/t.wav    # 3 s, 6 channels
sox /tmp/t.wav -c 2 /tmp/t_ch0.wav remix 1 1   # channel 0 → stereo (the output is 2 ch, 24-bit)
aplay -D plughw:ArrayUAC10,0 /tmp/t_ch0.wav     # plughw converts the format for the device
```

Card numbers can change with plug-in order. Addressing the card by name, `hw:ArrayUAC10,0`, is more stable. `hw:` passes audio straight through, so the file must match what the device accepts; `plughw:` converts channels, format and rate for you.

## Our firmware: 6 channels at 16 kHz

The board runs the **6-channel firmware**. One frame holds six 16-bit samples:

| Channel | Content | Our test levels (RMS) |
| --- | --- | --- |
| 0 | **processed** audio for speech recognition: beamformed, noise suppressed, echo cancelled | 125 |
| 1–4 | the four **raw** microphones | ~63 each, evenly matched |
| 5 | **playback reference**: what the board is playing through its jack | 0 (nothing playing) |

**Why have a playback reference?** If the robot speaks through a speaker on the ReSpeaker's own jack, the chip knows exactly what was played. It can then subtract that sound from the microphones: **acoustic echo cancellation (AEC)**. That way the robot doesn't hear itself.

## Measured: echo cancellation on our board

We played a 440 Hz tone at `vol 0.5` through a speaker on the ReSpeaker's jack. We waited 2 s for the echo canceller to adapt, then recorded all 6 channels and measured each one's RMS (`sox ... remix N stat`):

| Channel | RMS | Reading it |
| --- | --- | --- |
| 5, playback reference | 0.354 | = 0.5/√2, the RMS of a sine with peak 0.5: the chip sees exactly what we played |
| 1–4, raw mics | 0.27–0.30 | the tone, loud; the four mics agree within 10 % |
| 0, processed | 0.070 | the tone after echo cancellation |

**Reduction:** 20·log₁₀(0.29 / 0.070) ≈ **12 dB**, about ¼ of the amplitude.

**Rules of thumb:**
- Amplitude ratios use 20·log₁₀; power ratios use 10·log₁₀.
- 6 dB is a factor of 2 in amplitude, and 20 dB a factor of 10.

**Getting more cancellation:** AEC removes only what it can predict from the reference. A small speaker driven hard distorts, and distortion isn't in the reference. Keeping the volume moderate and the speaker a little further from the mics usually helps.

**Hiss:** our speaker hisses even with its plug pulled out. That's its own amplifier, not the ReSpeaker. Keep the speaker's gain low and the digital level high.

## Available firmwares

The XVF-3000 firmware is replaced over USB with Seeed's `dfu.py`, from [respeaker/usb_4_mic_array](https://github.com/respeaker/usb_4_mic_array). It needs `pyusb` and `click`:

```bash
sudo python3 dfu.py --download 6_channels_firmware.bin    # or 1_channel_firmware.bin
sudo python3 dfu.py --revertfactory                       # the documented recovery
```

| Firmware | Channels | Use it? |
| --- | --- | --- |
| `6_channels_firmware.bin` (factory, **what we have**) | 6 at 16 kHz: processed, 4 raw, playback reference | **yes**: speech-ready audio plus raw mics for our own experiments |
| `1_channel_firmware.bin` | 1 at 16 kHz: processed only | only if USB bandwidth or CPU gets tight and we never need raw mics |
| older builds in the repo's git history (48 kHz, fixed-gain `*_6.02dB`/`*_12.04dB`) | 1 or 6 | **no**: no longer on the repo's main branch. Flashing v2.0.0 or older firmware onto a newer "A"-suffix (65 nm) chip makes it impossible to upgrade later |
| `i2s_i1o2.bin` (Seeed wiki FAQ) | not documented | no: we couldn't verify what it does |
| `MicArrayV3_firmware/*` | — | **no**: for the v3.x board, which has a different audio codec |

DOA, VAD and the processing parameters (`tuning.py`: `DOAANGLE`, `VOICEACTIVITY`, `SPEECHDETECTED`, AGC/AEC/noise-suppression switches) use the separate USB control interface, which both the 1- and 6-channel firmwares provide. You can read them while audio is streaming.

**AEC only works for sound played through the ReSpeaker itself.** If the TTS speaker were on a different sound card, the chip would have no echo reference and would hear the robot's voice. So the speaker goes on the ReSpeaker's 3.5 mm jack.

## The `ugv02_audio` node, walked through

The code is in `src/ugv02_audio/`, a second package next to `ugv02_bringup`. It follows the same pattern: hardware logic in plain Python modules you can test without ROS, and a thin ROS node on top.

```
src/ugv02_audio/
├── ugv02_audio/respeaker_usb.py   USB control reads (DOA, VAD) + doa_to_yaw()   no ROS
├── ugv02_audio/tts.py             espeak-ng | aplay pipeline + a speech queue    no ROS
├── ugv02_audio/audio_node.py      the ROS node: timer, publishers, subscriber
├── config/audio.yaml              parameters (device, voice, speed, poll rate, DOA offset)
├── launch/audio.launch.py         start it alone
└── test/                          pytest for the two no-ROS modules
```

### 1. Reading DOA and VAD over USB (`respeaker_usb.py`)

The XVF-3000 answers USB **vendor control requests**: small questions sent to the device outside the audio stream.
- `ReSpeakerUsb.read('DOAANGLE')` sends a request with the parameter's id (21) and an encoded offset.
- The device answers with 8 bytes: two little-endian 32-bit integers, `struct.unpack('<ii', ...)`.
- For integer parameters the first one is the value. Float parameters use value × 2^exponent.
- The encoding is copied from Seeed's `tuning.py`. The tests check it byte by byte with a fake device, so a mistake shows up without hardware.
- `pyusb` is imported only inside `find_device()`. The module and its tests therefore work on a machine without `pyusb`, and the node just logs "pyusb is not installed" and carries on.

`respeaker_probe`, an extra executable in `setup.py`, prints the raw values 10 times a second. It's a quick hardware check with no ROS involved.

### 2. From an angle to a ROS message

The array reports 0–359° in **its own** frame: which direction is 0, and which way the angle turns, depends on how the board is mounted. `doa_to_yaw(angle, offset, reverse)` maps it onto the robot's frame and wraps the result to (−π, π]. The defaults are an offset of 0 and no reversal, until we calibrate (exercise below).

The node publishes it as a `geometry_msgs/PoseStamped` in `respeaker_link`, a pose whose orientation points at the sound. Orientations in ROS are **quaternions**. A pure rotation by yaw about z is:

```
x = 0, y = 0, z = sin(yaw/2), w = cos(yaw/2)
```

So a yaw of 90° arrives as z = w = 0.707. We saw exactly that on the real board for a raw reading of 90°. Whether 90° really means the rover's left depends on the calibration below. A PoseStamped is used instead of a plain number so that RViz can draw it as an arrow, and so that once the URDF defines `respeaker_link`, TF can turn it into a direction in `odom` or `map` (note 7).

### 3. Speaking without blocking (`tts.py`)

Speaking takes seconds. If the `/tts/say` callback spoke directly, the node's single thread would be stuck, and the DOA timer would stop for that time. So:
- the callback only puts the text on a **queue** (`Speaker.say`, which returns immediately);
- a **worker thread** takes sentences off the queue one at a time and runs `espeak-ng --stdin --stdout | aplay -q -D plughw:ArrayUAC10,0`;
- if more than `max_queue` sentences are waiting, new ones are **dropped** with a warning, so a flood of messages can't build up minutes of speech.

The text goes in on **stdin**, not as a command-line argument. A message like `-h` therefore can't be misread as an option, and no shell is involved, so there's nothing to escape.

Playing through the ReSpeaker itself also gives its echo canceller the playback reference (channel 5), so the microphones don't hear the robot's own voice as loudly (see "Measured" above).

### 4. The node (`audio_node.py`)

- Parameters come from `config/audio.yaml` (note 2).
- **Timer at `poll_rate` (10 Hz):** read DOA and VAD, then publish `/audio/doa` and `/audio/vad`.
- **Missing hardware:** if the array is unplugged, or `pyusb` is missing, the node logs one warning and retries every `usb_retry` seconds. It never crashes, which matters because on this TX2 the ReSpeaker and the lidar share the one USB-A port for now. The same idea appears in the ESP32 driver's reconnect.
- **Subscription to `/tts/say`:** hands the text to the `Speaker`.
- **Shutdown:** `Speaker.close()` drops queued sentences and lets the current one finish.

`rover.launch.py` starts the node with everything else, except in `sim:=true` (force it with `audio:=true`, skip it with `audio:=false`). `run_rover.sh` builds both packages.

**Parameter types:** most nodes (like our driver, note 2) crash at startup if YAML gives `90` where `90.0` was declared. The audio node declares its numbers with `ParameterDescriptor(dynamic_typing=True)` and casts them itself, so both forms work. It's a small, reusable trick.

## Try it

In the container, with the ReSpeaker plugged in:

```bash
arecord -D hw:ArrayUAC10,0 -f S16_LE -r 16000 -c 6 -d 5 /tmp/t.wav
sox /tmp/t.wav -n remix 1 stat 2>&1 | grep -E "RMS.*amplitude"   # processed channel level
sox /tmp/t.wav -n remix 2 stat 2>&1 | grep -E "RMS.*amplitude"   # raw mic 1
```

Speak during the recording, then compare it to a silent one. Also compare channel 0 (processed, sox `remix 1`) with channel 1 (raw mic 1, sox `remix 2`). sox counts channels from 1. The processed channel should rise more for your voice than for background noise.

### Try the node

```bash
ros2 launch ugv02_audio audio.launch.py                      # or the whole rover.launch.py
ros2 topic echo /audio/vad                                   # speak: true / false
ros2 topic echo /audio/doa --field pose.orientation          # walk around the rover while talking
ros2 topic pub --once /tts/say std_msgs/msg/String "{data: 'Have a nice day'}"
/ros2_ws/install/ugv02_audio/lib/ugv02_audio/respeaker_probe # raw values, no ROS (Ctrl-C)
```

**Exercise: calibrate the DOA.**
1. Run `respeaker_probe` and speak or clap from straight in **front** of the rover. Note the angle: that's the array's reading for "forward".
2. Now speak from the rover's **left** and compute (left − front) mod 360. The ROS yaw for left is +90°, so if the result is about 90, the array turns counter-clockwise like ROS. If it's about 270, set `doa_reverse: true`. The mod handles readings that wrap past 0, e.g. front 300 and left 30 gives (30 − 300) mod 360 = 90.
3. Set `doa_offset_deg` so that front comes out as 0. With `doa_reverse: false`, use offset = −(front reading). With `doa_reverse: true`, use offset = +(front reading). Write it as `-271.0` or `-271`; the node accepts both.
4. Rebuild (the YAML is copied at build time, note 3), relaunch, and check that front gives yaw ≈ 0 and left gives ≈ +90°. In RViz, a Pose display on `/audio/doa` with Fixed Frame `respeaker_link` shows the arrow.

**Exercise: listen while speaking.** Run `ros2 topic echo /audio/vad`, then send a long sentence to `/tts/say`. Does VAD trigger on the robot's own voice? Echo cancellation should keep it mostly false. Then talk over the robot.
