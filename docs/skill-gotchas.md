# Skill gotchas

One line each: the skill reference file it belongs in, then the fact.

- `references/setup.md`: checking DeSmuME's GUI keyboard input from a script: `PrintWindow` returns a blank game area (capture the window's rect from the screen instead), and an Alt tap to win the foreground opens the menu bar.
- `references/emulator-qa.md`: DeSmuME QA fork JIT missed one-shot `L.on_exec` hooks on NitroMain function entries and ignored `arm9.r15` writes inside `registerexec(WaitVBlank)`; hooking every-frame WaitVBlank and writing `arm9.r14` redirected its `pop {r3, pc}` cleanly at full JIT speed (still use `--debugger` for the string viewer hook on `0x02017E88`).
