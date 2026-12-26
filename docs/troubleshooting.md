<!-- Modified by the Turkish edition (animasyon-motoru), 2026-12-26: one row on Turkish captions, folder name in the key row.
     Original: NoCodeHack animation-engine, https://github.com/nocodehack/animation-engine, Apache License 2.0. -->

# Troubleshooting

Ask the agent first: *"check my setup"*. It runs `python -m engine doctor` and explains each line.

| Problem | Fix |
|---|---|
| `Python 3.10 or newer not found` | Install Python from python.org (Windows: tick "Add python.exe to PATH") or `winget install Python.Python.3.12`, then run the installer again. |
| `OpenGL 3.3` / `GPU` FAIL | Update your graphics driver. On laptops with two GPUs, set Python to "High performance" (Windows: Settings > System > Display > Graphics). Remote desktops and some VMs have no OpenGL 3.3. On a headless Linux server, install EGL/Mesa (`libegl1`). |
| `ffmpeg` FAIL | The installer ships one through `imageio-ffmpeg`. If that failed: Windows `winget install Gyan.FFmpeg`, macOS `brew install ffmpeg`, Ubuntu `sudo apt install ffmpeg`. |
| `ELEVENLABS_API_KEY` missing (warning) | Only needed for the voice. Put `ELEVENLABS_API_KEY=...` in `animasyon-motoru/.env` directly. Never paste secrets into chat. Free plan: 10,000 credits a month. |
| ElevenLabs `401` / `quota` | Wrong key, or the month's credits are used. Check your ElevenLabs account. |
| `/animation-engine` not listed | Start a new Claude Code session. Check `~/.claude/skills/animation-engine/SKILL.md` exists (run the installer again if not). |
| Codex does not know the skill | Check `~/.agents/skills/animation-engine/SKILL.md` exists, start a new Codex session, say "use the animation-engine skill". |
| Render is slow or the PC freezes | Use `--quality draft` while you work. Close other GPU apps. Run one render at a time. |
| `check` FAIL | That is the point: the number tells the agent what to fix. Ask it to fix the scene, never to loosen the check. |
| Captions or voice out of sync | The voice is the clock. Re-make `words.json` from the same `voice.mp3`, never edit the audio to fit the picture. |
| Captions show empty boxes for ğ, ş or İ | The bundled Fredoka font does not have these letters. Set `ENGINE_CAPTION_FONT` to a font file that has them, for example on macOS `export ENGINE_CAPTION_FONT="/System/Library/Fonts/Supplemental/Verdana Bold.ttf"`, then render again. |
