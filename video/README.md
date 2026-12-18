# Video pipeline

Python renders the 13-minute CORNERED video: 2560x1440, 30 fps, with sound. Nothing is drawn by hand.

## Setup

```bash
sudo apt install ffmpeg libcairo2
pip install -r requirements.txt
```

## Commands (run inside `video/`)

| Command | What it does |
|---|---|
| `python3 full.py` | Full render to `Cornered_2K.mp4`. The first run bakes the world into `world_fx.npy`, `world_fx_bare.npy` and `macro_fx.npy` (about 290 MB each). It then simulates seed 29, renders 30 s parts in parallel into `parts8/`, joins them and adds sound. A re-run only renders missing parts, so delete one part's `.mp4` to redo just that part. |
| `python3 renderfx.py 140,705` | Saves full-size stills at those seconds of simulation time (`fx_<frame>.png`). Check these before a full render. |
| `python3 audio.py 29 silent.mp4 out.mp4` | Rebuilds only the sound and muxes it onto a silent video. |
| `python3 scan.py 0 400` | Scans seeds 0-399 for good story arcs and writes `r6.pkl`. |
| `python3 branch.py 29` | Branches seed 29's final fight 40 ways and lists close wins. That's how `PLAN={29:[(38701,9)]}` was chosen. |

A full render takes about 1.5-2 h on 2 CPU cores. It is mostly drawing: the simulation itself is fast.

## Files

These are kept under their working names, because they import each other.

| File | Role |
|---|---|
| `sim6.py` | **The simulation**: world, enemies, hero, autopilot, bosses, growth, death and rebirth. The game's reference (see `../docs/RULES.md`). |
| `rfx_base.py` | Renderer core: camera, HUD, cards, edits (cuts and 5 s attribute inserts), the `tmap` time map, and part rendering. |
| `renderfx.py` | The **film style**, patched onto `rfx_base`: world painting, enemies, HUD layout, post effects, the ending map and the edge fade. |
| `renderhd.py`, `rhd_base.py` | The earlier "painted" style. `renderfx` reuses its river, paths and lair positions. |
| `render.py`, `sim.py` | The first 30 s test. Only kept because `render.py` holds the drawing helpers (`rr`, `poly`, `text`, `icon`, ...) and imports `sim.py`. |
| `audio.py` | Every sound is synthesised from simulation events (scipy), panned and levelled. |
| `full.py`, `scan.py`, `branch.py` | The runners described above. |

## Key settings

- In `sim6.py`:
  - `GROW=150.`: seconds between "the world grows stronger".
  - `DODGE=6.`: dodge cooldown before the INT factor.
  - `BOSSD=72`: the Giant's damage.
  - `RAGE=(13,1.,1.)`: the Giant's level and its HP and damage multipliers in the final fight.
  - `PLAN={29:[(38701,9)]}`: reseeds the random generator at that frame to pick the final fight's branch.
- In `rfx_base.py`:
  - `SC=2`: 2K output.
  - `FAST`: walking speed-ups.
  - `INS`: length of the attribute detail inserts.
  - The bitrate for each part is set in `part()`.
- Upload limit for sending the video in chat is 400 MB. Parts are encoded at about 3.7 Mbit/s, which gives roughly 380 MB.
