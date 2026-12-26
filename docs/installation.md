<!-- Modified by the Turkish edition (animasyon-motoru), 2026-12-26: install address and folder name.
     Original: NoCodeHack animation-engine, https://github.com/nocodehack/animation-engine, Apache License 2.0. -->

# Installation

This is the Turkish edition of [NoCodeHack's animation-engine](https://github.com/nocodehack/animation-engine). The steps are the same as the original.

## The one-line way (recommended)
Open Claude Code or Codex in a new, empty folder and paste:

```
Install the animation-engine skill from github.com/GITHUB_HESAP/animasyon-motoru and check my setup.
```

The agent clones this repo into `./animasyon-motoru`, runs the installer and reads you the setup check.

## By hand
```
git clone https://github.com/GITHUB_HESAP/animasyon-motoru
cd animasyon-motoru
powershell -ExecutionPolicy Bypass -File install.ps1     # Windows
bash install.sh                                          # macOS / Linux
```

The installer:
1. finds Python 3.10+ and makes a private environment in `.venv` (nothing is installed system-wide);
2. installs `requirements.txt` (ModernGL, NumPy, SciPy, OpenCV, Pillow, and an FFmpeg binary through `imageio-ffmpeg`);
3. copies `.env.example` to `.env` (your ElevenLabs key goes there, it is never committed);
4. registers the skill for Claude Code (`~/.claude/skills/animation-engine`) and Codex (`~/.agents/skills/animation-engine`),
   with a small `engine-root.txt` that tells the skill where the engine and its Python are;
5. runs `python -m engine doctor`.

Then: Claude Code `/animation-engine` (open a new session if the command is not listed yet), Codex "use the animation-engine skill".

## Check it works
```
.venv/Scripts/python -m engine render examples/quick-test --quality draft     # Windows
.venv/bin/python -m engine render examples/quick-test --quality draft         # macOS / Linux
```
You get `examples/quick-test/out/draft.mp4`.

## Update
`git pull` in the `animasyon-motoru` folder, then run the installer again.

## Project-local registration

Set the environment variable `ANIMATION_SKILL_HOME` to an absolute project directory before installation to place both skill folders there. Start a new agent session in that project. Leave it unset for normal user-wide registration.
