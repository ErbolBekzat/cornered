# CORNERED: game plan

## The idea in one sentence

**The video is the game played by its own AI.** The game uses the same rules (see `RULES.md`). The player decides what the square becomes and when it stands its ground, and can take over whenever they want.

## Recommended mode: auto-battler with a hand on the wheel (to confirm)

The square moves, fights, flees and rests on its own, exactly like in the video. The player:

1. **Chooses each level-up attribute** (STR / AGI / INT / PER). This is the main decision.
2. **Chooses the skill** at Lv 5 and after evolving, from 2-3 offers instead of a random one.
3. **Chooses the evolution** at Lv 10. All four classes are offered, and the most-trained attribute's class is highlighted.
4. **Sets a stance**:
   - *Bold*: it fights at a lower odds threshold and flees later.
   - *Normal*: the video's behaviour.
   - *Careful*: it only takes safe fights and flees early.

   The stance changes the `ratio` threshold (.7) and the flee limit.
5. **Takes direct control** at any time (WASD / joystick on touch). It goes back to auto when the player releases control, or after a few idle seconds.

Why this mode:

- It's the same experience the video sells, so viewers who click the link get what they saw.
- It works for idle and casual players (CrazyGames) and for players who want to steer.
- It can be built in stages. Watching is the first milestone, controls come next.

The alternatives are pure idle (watch only) or pure action (always manual). Both are easy to support later, because they are the same simulation with different inputs.

## Loops

- **Moment to moment**: fight, flee, rest, loot. Tension comes from reading the odds.
- **Run**: level from 1 to 14 in one land. Meanwhile the world grows stronger every 150 s (max 3 times), so waiting isn't free.
- **Death** (roguelite, as in the video): the square is reborn at its birthplace, keeps its levels, attributes and skills, and loses all gear.
- **Goal**: beat the land's Giant. The pull-back reveals the next land.
- **Campaign**: several lands, each with its own enemies and giant, ending with the colossal square.

## Platform and tech (recommended: Unity 2D, WebGL, CrazyGames)

This is the same pipeline as Centric. It also builds to desktop and mobile later if wanted.

### Architecture: one deterministic simulation, two front-ends

```
game/
  Assets/Cornered/Core/      pure C#, no UnityEngine: Sim, Hero, Enemy, Rules, Rng, Events
  Assets/Cornered/View/      Unity: sprites, camera, HUD, VFX, audio, reading Sim state + events
  Assets/Cornered/Input/     stance, choices, manual control → commands into the Sim
```

- **Core**:
  - fixed 60 Hz step
  - its own seeded RNG (PCG or xorshift), never `UnityEngine.Random`
  - the same event names as Python (`hit`, `hurt`, `kill`, `level`, `skill`, `item`, `chest`, `flee`, `death`, `reborn`, `grow`, `evolve`, `bossgo`, `roar`, ...)
  - player choices enter as commands at a given step, so a whole run is **seed + command list**. That makes replays, "share your run" and bug reports trivial.
- **Port order**:
  1. `RULES.md` numbers as data (ScriptableObjects or JSON).
  2. Hero stats and combat.
  3. Enemy AI and attacks.
  4. The square's autopilot.
  5. Bosses and phases.
  6. Growth, chests and gear.
  7. Death and rebirth.
- **Python stays the video tool and the reference.** The C# port won't reproduce seed 29 bit for bit (different RNG), and that's fine. Later option: the C# Core writes a replay file and the Python renderer draws it, so videos and game share one simulation.

### Look in Unity

- URP 2D with bloom for the glows.
- Faceted shapes drawn as meshes or sprites.
- See-through trees with a sprite mask or shader around characters.
- Vignette as post-processing.
- The pre-painted world can start as one big baked texture (the video's `world_fx.npy` look) and later become tiles.

## Milestones

- **M0, spec**: these docs. *(done)*
- **M1, watchable**: the C# Core runs Land 1 on autopilot, with a basic view and the same HUD as the video. A seed picker.
- **M2, playable**: attribute, skill and evolution choices, stance, manual control, death and rebirth.
- **M3, feel**: film-style visuals, see-through trees, sound from events, the Giant's phases and the pull-back ending.
- **M4, web release**: WebGL build, CrazyGames SDK, saves, a menu, a short tutorial (the first triangle).
- **M5, Land 2**: new enemies, a new giant, and video Part 2 recorded from the game's own simulation.

## Open questions for Erbol

1. Is the mode right (auto plus choices plus takeover), or should it be pure idle or pure action?
2. Unity WebGL for CrazyGames (recommended), or a plain web canvas (TypeScript) game?
3. Should evolution stay automatic from the most-trained attribute (as in the video), or be a choice?
4. Should death and rebirth keep levels (forgiving, as in the video) or reset more (harder)?
5. Monetisation: none, ads (CrazyGames rewarded ads, such as "revive with your gear"), or a paid desktop version later?
