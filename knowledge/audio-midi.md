# Sound and MIDI

For instruments, trackers, samplers and players. The most detailed public source is {tbr-audio}
(sydilaxe's notes from their muOS apps, with a shared C library, {brickio}); this page summarises it and adds what
other projects report. Read the sources for code.

## The audio path per firmware

| | Stock, NextUI, MinUI, CrossMix | muOS |
| --- | --- | --- |
| Server | ALSA directly `[src]` | PipeWire + WirePlumber `[src]` |
| Built-in card | `audiocodec` (card 0) | same card, as a PipeWire sink |
| Speaker | mono | mono |
| Headphones | 3.5 mm stereo | 3.5 mm stereo |
| USB audio | an ALSA card | a PipeWire sink |

Source: {tbr-audio}. On muOS, log `SDL_GetCurrentAudioDriver()` at start to know whether SDL went through PipeWire
or ALSA's PipeWire plugin.

**USB audio on NextUI**: one project found that the stock audio library pins ALSA's `default` device to the internal
codec (and rewrites `hw:0,0` to `hw:1,0`), so SDL never reaches a USB card. Their fix: find the USB card in
`/proc/asound/cards` in `launch.sh`, then point SDL straight at it with `SDL_AUDIODRIVER=alsa` `[hw]` {trimui-fixes}.
**USB audio on the Brick Pro stock OS**: the stock ALSA config defines `sysdefault` without a `CARD` argument, so
SDL3 cannot open `sysdefault:N` to list cards and misses USB audio; an `.asoundrc` that overrides
`ctl.sysdefault`/`pcm.sysdefault` for the app process alone fixed it `[hw]` {m8c-brickpro-stock}. The stock kernel
has `cdc_acm` built in, so USB serial devices appear as `/dev/ttyACM0` `[hw]` {m8c-brickpro-stock}.

**USB audio on the Brick Pro with NextUI 6.15.0**: the volume buttons act on the first non-internal card, which can be
a USB source (an M8) rather than the USB headphone adapter; one port therefore picks its output card in `launch.sh`
and bridges audio with `arecord`/`aplay`. The built-in headphone output had audible noise and clicks even with
nothing playing, cause unknown `[hw]` {m8c-brickpro-nextui}.

SideB prefers a USB DAC whenever the system exposes it as an ALSA card `[hw]` {sideb}.

**USB DAC volume on the Brick stock OS**: the volume keys act on the built-in card's `digital volume` control on
`hw:0` and do not reach a USB-C DAC. UsbAudioBrick listens for events on that control, watches `/dev/snd` for
hot-plugging and copies the 0-20 volume steps onto the DAC's own mixer; dongles without a hardware playback volume get
software gain instead. Its system-wide EQ is an ALSA `extplug` that takes over `pcm.!hw` and `pcm.!plughw` in
`/etc/asound.conf`, keeping the original as `asound.conf.orig` `[doc]` {usbaudiobrick}.

**Rear USB port on KNULLI (Brick)**: a knulli-linux change merged into the development branch on 2026-11-08 enables the
rear port and USB audio support in the kernel; stable builds may not have it yet `[doc]` {audreybrick-notes}.

**Brick Pro ALSA mixer paths**: xinced routes output by switching the Allwinner A133P mixer controls `External Speaker Switch`,
`LINEOUT Switch` and `Headphone`, detects USB-C DACs through `/proc/asound/cards` and 3.5 mm headphones through
`/sys/class/switch`/`extcon`, and offers bit-perfect output straight to `hw:X,0` versus the shared `dmix` path
`[src]` {xinced}.

## Latency and buffers

- Opening a USB interface **directly through `plughw:CARD=<id>`** (skipping `dmix`/`dsnoop` and PipeWire) took
  latency from about 90 ms to about 25 ms in the sydilaxe apps `[hw]` {tbr-audio}; full duplex at 64 frames gave
  about 4 ms round trip `[hw]` {brickio}.
- Buffers that worked: 512 frames at 48 kHz (~10.7 ms) for synths, 1024 for stream decoding; brickio starts at
  256 and grows only after dropouts `[hw]` {tbr-audio}.
- **ALSA period limits on the Brick Pro's internal codec** (stock 1.1.x): playback ran clean at every period from 64
  to 1024 frames with 2 or 3 periods, 64 x 2 (2.67 ms at 48 kHz) even at 50 % DSP load; 32 is rejected, and capture
  needs at least 128 frames `[hw]` {brickpro-skill}.
- Engines pick one rate and resample on load: brickrack and TimeATronics' player run at **48 kHz** {brickrack}
  {tm-player}; Ambience converts everything to 44.1 kHz stereo {ambience}.

## Real-time habits that paid off

All `[hw]` in {tbr-audio}:

- Render on your own thread into a ring buffer; let the SDL callback only copy (its timing is uneven on PipeWire).
- `SCHED_FIFO` for the render thread (they use 45; MIDI 40), switchable by an environment variable.
- Pin threads with `pthread_setaffinity_np` (voices on core 2, effects on core 3, leave 0–1 to UI and system).
- `mlockall(MCL_CURRENT | MCL_FUTURE)` so audio never waits on a page fault.
- Flush denormals to zero on every audio thread (set FZ in AArch64's FPCR); reverb tails otherwise cost many times
  the CPU.
- Set the governor to `performance` with all four cores online while the instrument runs; restore it on exit.
- Watch the callback rate; if a driver gets stuck feeding at half speed, reopen the device.

## USB ports

- On the Brick the **top USB-C port is the host** (MIDI controllers, audio interfaces, hubs); it supplies about
  500 mA, so use a powered hub for hungry devices `[hw]` {tbr-hw}.
- On the Brick Pro the **top port** is the host too: an M8 Headless (Teensy) is found there and not on the bottom
  port (stock OS, November 2026) `[hw]` {m8c-brickpro-stock}.
- The **bottom port** charges and can be a USB device (gadget). The kernel has no USB audio or USB MIDI gadget
  function; a FunctionFS probe bound one isochronous endpoint in one direction but not one each way `[hw]` {tbr-hw}.
  OZMA's README nevertheless describes the bottom port as "sound card + MIDI port" for an iPad `[doc]` {ozma}.
  How is listed in [open-questions.md](open-questions.md).
- On the Brick Pro stock kernel too: USB audio and MIDI host drivers and the ALSA sequencer are there, a USB MIDI or
  UAC2 gadget and `snd-aloop` are not `[doc]` {brickpro-skill}.
- On KNULLI (kernel 4.9.191) m8-headless-trimui loads UAC2 gadget modules it builds itself and turns the bottom
  port into a USB sound card, but **one direction at a time**: a capture module (computer or phone into the Brick) or a
  playback module (Brick out to the computer), never both. KNULLI's own USB Mode setting has to be off first, and a
  plain wall charger on that port carries no data `[doc]` {m8-headless-trimui}.
- **The bottom port can be a second host on the plain Brick**: on stock firmware 1.1.1, writing `usb_host` to
  `/sys/devices/platform/soc/usbc0/otg_role` as root starts the port's host drivers and its 5 V supply; `usb_device` goes
  back to charging, and a restart does too. A MIDI keyboard at the bottom and a USB sound card on top worked at the same
  time without a hub (one Brick, 2027-01-01) `[hw]` {ttreu-audio-midi}. Never connect a charger or a computer while the
  port is in host mode, and do not read the files beside `otg_role`: reading them can already switch the port `[doc]`
  {ttreu-audio-midi}. Brick Pro and other firmwares are untested.
- **Left and right swapped**: when the Brick starts with a USB sound card plugged in, that card becomes card 0 and the
  built-in chip card 1 with its `DAC Swap` switch on, which swaps the channels on the speakers and the headphone jack.
  Turning the switch off fixes it until the next restart `[hw]` {ttreu-audio-midi}.

- **An iPad or computer on the bottom port, on muOS**: brickio ports the USB Audio Class 2 and MIDI gadget functions
  of Linux 5.15 to the 4.9.191 kernel as modules, so the handheld is a class-compliant device without a driver on the
  other side. On a Brick Pro with an iPad (2026-12-22) recording, sampling and MIDI in both directions worked without
  dropouts `[hw]` {brickio-ipad}; the plain Brick is still to be tried.
- **The same on the plain Brick, in D-TRK OS**: a UAC2 module patched to a single isochronous endpoint plus a MIDI module
  for 4.9.191 give stereo output at 44.1 kHz and MIDI both ways on the bottom port. The README states it for the TG3040
  without a test record `[doc]` {d-trk-os}.
- **Why audio goes one way at a time**: the port's controller driver gives a gadget one isochronous endpoint, which
  cannot send and receive at once. MIDI uses bulk endpoints and runs both ways beside the audio. One millisecond of
  audio has to fit into 1024 bytes: at 48 kHz up to 8 channels at 16 bit or 6 at 24 bit `[src]` {brickio-ipad}.

## USB MIDI

- ALSA raw MIDI: scan `/dev/snd/midiC*D*`, open `O_RDWR | O_NONBLOCK`, rescan every second or two for hot-plug,
  read on a thread of its own `[hw]` {tbr-audio}.
- The ALSA sequencer works too (pocketpads uses it through ctypes, untested with real hardware at the time) {pocketpads}.
- Clock out: 24 pulses per quarter note plus START/STOP, timed to when the sound is heard (add about one buffer of
  output latency) `[hw]` {tbr-audio}.
- mgba-midisync turns the Game Boy link port into USB MIDI clock for LSDj and FMS `[hw]` {mgba-midisync}.
- PolyTracker (KNULLI) supports class-compliant USB MIDI and USB audio out on the host port; PolyBrik (NextUI) does
  not yet `[doc]` {polytracker} {polybrik}.
- Little Piggy Tracker's MIDI depends on kernel support per firmware `[doc]` {lgpt}.
- m8-headless-trimui connects every ALSA MIDI device on the top port (through a hub) to the M8 in both directions
  when m8c starts, and needs a `cdc-acm` module for the Teensy that it ships for kernel 4.9.191 `[doc]`
  {m8-headless-trimui}.

## Syncing without USB

HI5 and Columbia Street put the mix in mono on one side of the headphone jack and clock pulses on the other, to
drive a Pocket Operator or Volca `[hw]` {tbr-audio}.

## Recording

- M8Tape captures the Dirtywave M8's 24-channel USB audio with `arecord` (24-bit, 44.1 kHz) and splits each take
  into 12 stereo files `[hw]` {m8tape}.
- On the Smart Pro, the built-in microphone records mono 16-bit 44.1 kHz; the default "Line In" source is noisy
  on the right channel `[hw]` {picotracker-trimui}. Whether the same holds on the Brick: not reported.
