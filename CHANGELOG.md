# Changelog

## 1.2.0 – 2026-12-03

Everything learned from building a whole new 13-minute episode part by part after the Achilles example. Your Claude gets
it from the files, without the chat it came from.

- New: `QUALITY.md`, the level a finished part has to reach – how to work (everything shared first, then part by part, the
  check chain), the voice (a voice of your own, not flat, compare takes, no dramatic pauses, mouth noises, word timings),
  cuts and transitions (1 frame before the word, own light per hard cut, whip and push, never cut an animation off), the
  clean look, characters and places, sound (one vocabulary, a sound on every cut, check every effect by listening, levels,
  the music never stops), text devices. Measured targets of the finished parts. Where the example differs, it wins.
- `SKILL.md`: read `QUALITY.md` first; the checkpoints in the new order (all takes → cast → sets, look, cards, music, sound
  plan → part by part); the voice section rewritten; measure-and-fix with the new checks.
- New tools in `tools/`: `voice_profile.py` (melody range and pitch against the reference, `WHISPER_LANG`), `grade_fit.py`
  (colour grade fitted against a reference, `--neutral`, `--gamma-only`), `anim_check.py` (no animation cut off).
- New tools in `example/achilles/tools/`: `tighten_pauses.py` (caps every pause, `"auto:0.42,0.22,0.08"`), `pause_map.py`,
  `take_check.py` (compare two takes), `fix_word_starts.py` (whisper starts words inside the pause before them),
  `mixcheck_stems.py` (no effect louder than the voice).
- New in `example/achilles/lib/`: `look.js` (clean look: no grain, vignette 0.75, light pools at most 0.5, neutral split-tone
  grade) and `trans.js` (whip pan with motion blur, push).
- Build: `fix_word_starts.py` runs after `fix_word_ends.py`. A score can set its own levels with
  `export const MIX = { music: …, duck: … }`.
- README: links to the new video.

## 1.1.0 – 2026-12-02

- Renamed: the skill is now `what-if-you-were-born`, the repo `what-if-you-were-born-skill`. Install it into
  `~/.claude/skills/what-if-you-were-born` (README, Install).
- Neutral wording everywhere: the skill describes the format and "the reference videos", without naming any channel.
- The study keeps only numbers and measurements: no video IDs, no video titles, no chapter titles, no quoted first or last
  lines. The reference videos are listed as video_1 … video_9 with the character each one is about (`SKILL.md`,
  `study/transcripts.md`). The formula and every measured number stay the same.
- `tools/study_transcripts.py` writes into `references/` by default (was `research/`).
- README: the video link is a placeholder until the new video is online; the legal notes say "not affiliated with any YouTube
  channel or creator".

## 1.0.1 – 2026-11-29

- Any character you choose, from games, films and books too (Kratos, Geralt …). Claude builds the character you name instead
  of refusing it or suggesting an original one. Using it stays your own decision and responsibility (README, legal notes).
- No limits in the skill any more: every former rule is now your free choice (characters, reference videos, sounds, voices,
  the look). The "no gore" look is the measured default of the reference videos, not a rule.
- README: "Your freedom" replaces "Ground rules"; the legal notes state clearly that any violation is yours alone.

## 1.0.0 – 2026-11-24

First public version.

- The complete workflow from a name to a finished episode (`SKILL.md`), with the questions Claude asks first and six
  checkpoints that wait for your OK. No fixed length: the story decides (the reference videos run 7–14 minutes).
- The style bible and the script formula, measured on six reference videos (16–17 Nov 2026), with the view counts at the
  study and one week later, plus the three newest episodes (Ghost, John Marston, Tommy Vercetti, measured 24 Nov 2026): longer
  episodes, the hook inside the prologue, a new ending, no text on the thumbnail, and the cut density measured per chapter.
- A whole example episode, "What If You Were Born as Achilles?", as a working project (`example/achilles/`).
- The build runs on Windows, macOS and Linux (`tools/build_episode.mjs`); the PowerShell build stays as a Windows extra.
- Every sound effect is also made in code (`tools/sfx_synth.mjs`), so an episode builds complete without an effects library.
- Narration in other languages: `WHISPER_LANG`.
- Gotchas from building the example, in `SKILL.md`.
- README: how it works, install in the Claude app, render tips with measured times, what to do when something goes wrong, and
  legal notes (your choice and your responsibility, no warranty, not affiliated).
