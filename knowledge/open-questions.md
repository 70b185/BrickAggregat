# Open questions

Things sources disagree on or nobody has tested. Discuss them in
[Discussions → Q&A](https://github.com/70b185/BrickAggregat/discussions/categories/q-a); when one is settled on
a device, write the answer into the right page with device, firmware version and date, and remove it here.

| # | Question | Why it matters | Sources |
| --- | --- | --- | --- |
| Q1 | **Can the Brick's bottom USB-C port carry audio in both directions at once?** One direction plus MIDI both ways is settled: brickio's gadget modules did it on a Brick Pro with an iPad (muOS, 2026-12-22), m8-headless-trimui does one-way audio on KNULLI (see [audio-midi.md](audio-midi.md#usb-ports)). The controller driver offers one isochronous endpoint, so both ways would need another kernel or a protocol over bulk endpoints. Still open: does brickio's version work on the plain Brick (D-TRK OS says its own does), and how does OZMA do it? | Recording a Brick straight into a DAW while playing back from it | {brickio-ipad} {ozma} {m8-headless-trimui} |
| Q3 | **Does the Brick Hammer have the Brick's 14-LED layout?** | LED meters and feedback | {tbr-hw} {ledoh} |
| Q5 | **Audio input on the Brick**: PolyBrik's sample recorder records silence on NextUI; BrickTape (KNULLI) records from the mic and USB, GrainBrick (KNULLI) processes live input, Conduit (muOS) records from the mic or a USB interface. Is input a firmware question (mixer setup) rather than hardware? | sampling on the device | {polybrik} {bricktape} {conduit} |
| Q6 | **Lowest usable latency on NextUI** with the internal codec (no USB interface): has anyone measured it? | live playing | |
| Q7 | **USB MIDI on NextUI**: which projects get class-compliant MIDI working there, and is anything missing in NextUI's kernel/modules compared with KNULLI? | controllers for NextUI paks | {lgpt} {polybrik} {polytracker} |
