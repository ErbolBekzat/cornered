# CORNERED

A weak white square is born into a world of hostile shapes. It fights, flees, rests, loots, levels up, evolves, dies and is reborn, then comes back to face the Giant.

CORNERED is two things built on the same rules:

1. **A simulation video series.** The first video is 13 minutes long and rendered entirely with Python code. Nothing is scripted except the choice of the final fight's branch.
2. **A game**, planned next. It is an auto-battler where you choose what the square becomes and when it stands its ground, and you can take control at any time.

## Repository

```
docs/STORY.md    concept, look, the first video's story beats, series hook
docs/RULES.md    every rule and number of the world, hero, enemies and autopilot (the game's spec)
docs/GAME.md     game design, recommended tech (Unity 2D WebGL → CrazyGames), architecture, milestones, open questions
video/           the Python simulation and 2K film-style renderer that made the video (see video/README.md)
game/            (to come) Unity project
```

## Quick start (video)

```bash
cd video
pip install -r requirements.txt     # and ffmpeg
python3 renderfx.py 140             # one full-size still at 2:20 of simulation time
python3 full.py                     # the whole video → Cornered_2K.mp4 (about 1.5-2 h on 2 cores)
```

## Status

- [x] Video 1: "Can a square beat the Giant?" (seed 29, film style, 2K)
- [ ] Game M1: the C# simulation runs Land 1 on autopilot (see `docs/GAME.md`)
