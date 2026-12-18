# Notes for AI assistants working in this repo

- **Read first**: `docs/RULES.md` (the rules both video and game must follow), then `docs/GAME.md` or `video/README.md` depending on the task.
- **One set of rules**: `video/sim6.py` is the reference simulation. When a rule changes, update `sim6.py`, `docs/RULES.md` and (once it exists) the C# Core together, or write in `RULES.md` which side is ahead.
- **Owner preferences**:
  - surgical, targeted changes instead of rewrites
  - complete runnable scripts
  - explain what each change does and why
  - be honest when something doesn't look right
- **Video code**:
  - Files import each other by name (`render` → `sim`, `rfx_base` → `render` + `sim6`, `renderfx` → `rfx_base` + `renderhd`), so don't rename them casually.
  - Never commit `.npy`, `.pkl` or `.mp4` files; they are rebuilt by the code (see `.gitignore`).
  - Check stills (`python3 renderfx.py T`) before any full render, and say how long a full render will take before starting one.
- **Game code** (planned, Unity 2D, WebGL for CrazyGames):
  - The simulation core is pure C# with no UnityEngine, a fixed 60 Hz step, a seeded RNG of its own, and the same event names as `sim6.py`.
  - Player input enters the simulation only as commands.
