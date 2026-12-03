# QUALITY – what makes an episode look and sound finished

These rules come from building a whole 13-minute episode with this skill after the Achilles example, part by part, until
every part was accepted. They are newer than `example/achilles/`. **Where the example does something else, these rules
win.** The example still shows the structure (files, shots, cues, build); this file shows the level a finished part has
to reach. Every rule was found on a real render, most of them because something looked or sounded wrong.

Paths: `tools/…` for measuring and checking (`measure_video.py`, `anim_check.py`, `grade_fit.py`, `voice_profile.py`) means
the skill's own `tools/` folder; the voice and sound tools (`tighten_pauses.py`, `pause_map.py`, `take_check.py`,
`fix_word_starts.py`, `mixcheck_stems.py`) are in the episode's `tools/`, copied from `example/achilles/tools/`.

Measured on the finished parts of that episode (prologue and chapters, 57–83 s each): 26.6–30.3 cuts per minute, 0–5 %
static shots, luma 0.23–0.29, saturation 0.48–0.54, −14.1 to −14.3 LUFS, music 12.6–13.8 dB under the voice, 90–94 % of
the cuts with a sound starting within 100 ms, no gap and no dead silence anywhere.

## 1. How to work: everything shared first, then part by part
1. **First everything that every part uses:** life plan, the whole script, **all narrator takes at once with the same
   settings**, every character at every age, the sets and props, the look, the chapter and title cards, the music theme,
   the sound plan. Show each of them and wait for the person's OK.
2. **Then one part at a time** (part 1 = hook + prologue, part 2 = chapter I, …). A part is only finished when the person
   says so. A finished part is not touched again, except for a fault that affects the whole video.
3. **What made a part good goes into a list** (in the episode folder) – every next part has to meet the whole list.
   Feedback from the person is a rule for all later parts, not just a fix for this one.
4. **One part = one piece with one sound track** (hook + prologue joined), so music and effects run across the joint.
   The chapter card of the NEXT chapter stands at the end of a part (reverse cymbal → soft boom on the card); the next part
   starts **without** its own card, with a 5-frame fade-in.
5. **The check chain before the person sees anything:** a probe sheet (one small frame per shot) → fix → full render →
   `tools/measure_video.py` (with `--chapters`) → the measuring tool's shot sheet → the sound against the cuts (an audio
   tool such as earshot `timeline` with the cuts as cues, or at least `tools/mixcheck_stems.py` and listening) →
   `tools/anim_check.py` → only then show it. Keep contact sheets small and few.

## 2. The voice
- **A voice of your own.** Don't clone another creator's voice. Design one (a voice library's voice design, or record
  yourself) and measure it against the reference with `tools/voice_profile.py`.
- **Not flat.** A read-out TTS voice measured 4.9–8.3 semitones of melody range and sat at 118–126 Hz; the reference
  narrator has ~11.5 semitones and ~137–139 Hz. The difference is audible as "bored". What fixed it: a newer expressive
  model (for example ElevenLabs eleven_v4) with **few** direction tags in the text (`[pause]`, `[dryly]`, `[warmly]`) –
  many tags make it theatrical. Too much bass in a voice: cut ~6 dB of low end in the mix.
- **Compare takes before choosing:** two takes per part, `example/achilles/tools/take_check.py` (pace, longest gap,
  level, pitch, and how exactly the script was read). Whisper invents echo words after sentence ends – check suspicious
  spots by listening to a 4-second cut.
- **No dramatic pauses.** Pauses before punchlines and hiccups in the middle of a sentence were the most criticised thing.
  Cap EVERY pause before building: `tools/tighten_pauses.py <in.wav> <words.json> <out.wav> <out words.json>
  "auto:0.42,0.22,0.08"` (0.42 s after . ? !, 0.22 s after , ; :, 0.08 s where the script has no mark). Then
  `tools/pause_map.py` must show no pause without punctuation. The narration flows; **a punchline lives from the picture
  and the pop, not from a pause.** (`pace_pauses.py` lengthens pauses – only for a take that is far too fast.)
- **Mouth noises:** whisper often adds a smack or a click in a pause to the next word ("Then," started 0.7 s early), and
  the pause tool then cuts the wrong place. After capping, compare the silences with the word starts (more than 0.1 s apart
  = suspect), mute the noise, shorten the silence, shift the word timings.
- **Word timings:** transcribe → voice_prep → `fix_word_ends.py` → `fix_word_starts.py` (the build runs all of them).
  After any cut in the audio, check that the word ends still match the silences up to the very end (a drift of 12 ms per
  joint adds up to 0.6 s after 50 joints – the pictures then come late).

## 3. Cuts and transitions
- **Cut 1 frame before the word** (not 2–3): soft first sounds ("And", "Your", "No") are heard about a frame after
  whisper's start. Choose cue phrases that occur once; for a word that occurs several times give its number `n` – the word
  search ignores punctuation ("name:" = "name,"), otherwise a graphic appears before its word or a written page stays empty.
- **Every hard cut gets its own light or colour.** The cut detector (and the eye) misses cuts between two dark pictures, two
  framings of the same room, or a zoom into a black picture: 35 of 43 designed cuts were found at first. Warm lamp light for
  inserts, a tinted room, white light with black silhouettes for a death, gag backdrops (rays in gold / pink / blue) for
  punchlines – then 40 of 43.
- **Soft transitions like the reference, not only hard cuts** (`example/achilles/lib/trans.js`): a whip pan with motion
  blur (7 frames around the cut, both pictures side by side), a push (the new page slides up and pushes the old one out),
  a **zoom through an object** (the prologue's book title card becomes the first scene), and a scene that **shrinks into an
  old photo** before a red circle is drawn on it. Graphics slide in from the side or pop in 2–3 frames.
- **Plan the density with that in mind:** the cut detector does not count whips, pushes and zooms. For ~27 measured cuts
  per minute build ~45 shots in 80 s. Prologue like the newest reference (~25–30 cuts per minute), every other chapter ≥ 16.
- **Never cut an animation off.** Typing, writing, a label with its arrow, a counter, a stamp must be finished and the
  picture must stand still ≥ 0.5 s before the cut. Start the animation on the cut, make it faster, or merge two short shots.
  Check: `tools/anim_check.py out/ep/<piece>`.
- **Light flashes are not a strobe:** a siren light that changes colour every 4 frames flickers and is counted as cuts.
  A few short flashes (red, blue, red, 4 frames each) over a calm picture.
- **Every sentence has its picture, and the picture shows exactly what the sentence says.** The plants and the symbol
  object are on screen every time they are said.

## 4. The look: clean
- **Clean like the newest reference:** no paper grain, vignette 0.75, light pools no darker than 0.5
  (`example/achilles/lib/look.js` has these defaults). Labels lie **on top of** the look (not graded) and move with the
  camera; never at the frame edge (at zoom > 1.3 put them in a fixed screen area).
- **Labels like the reference:** smaller than you think (×0.72), white with a thin dark outline, **no drop shadow**, a thin
  arrow.
- **Colour grade neutral:** fit it with `tools/grade_fit.py fit <frames> <target.json> --neutral` on ~60 sample frames
  against ~200 frames of a reference. Fitted channel by channel, the reference's warm content (fire, wood, dusk) turned skin
  orange, white walls olive and blue nights purple. Split tone instead: shadows stay blue, only the highlights a little
  warm. (`--gamma-only` gives values for the simple grade in `lib/scene.js`.)
- **Closer shots:** the reference is mostly medium and close shots with a pool of light and silhouettes in the foreground;
  wide shots look flat. Set a light pool per shot and go close more often.
- **Nothing stands still:** every shot drifts (`S.camera`), title cards push in slowly, characters breathe and blink (adults
  too, 3 frames closed), expressions change on the word (smile; sad → angry).

## 5. Characters and places
- **Kids are chibi with real faces:** a round-square head, eyes with an iris, thick brows, a painted shadow in the face.
  **Adults are half-realistic:** a smaller head (about 0.56 of the chibi size), a real body.
- **A build per character** (slim / average / stocky / lanky / small): one body for everybody makes thin heroes look fat.
- **Arms are one shape, not parts stuck together:** one outline from shoulder to hand, no line at the elbow, driven by a
  shoulder and an elbow angle (a small rig), so the arm can move in the shot. Redraw the shoulder over the end of the arm, so
  the shoulder line flows into the sleeve with only a thin seam. Robot-like joints with gaps are the first thing people see.
- **Clothes:** a clean three-tone cel shading. The painted soft edge only in the face. **Real hands** (open, or a fist seen
  from the thumb side). A head tilt.
- **Faces:** no cheek strokes on young characters (they read as scratches); older ones get lines. The hairstyle of the
  child and the adult must be the same, so the kid is recognisable.
- **The close-up is the same figure, scaled up** – not a second drawing that looks slightly different.
- **Places:** rooms in one-point perspective, wallpaper patterns, windows with their own sky and city, warm lamps against
  a deep blue night, light falling through doors. Depth of field (blur) behind close-ups. Layers, so characters can stand
  behind a desk, bars or a crowd.
- **Render every character and set as a sheet and look at it** before using it – and next to a frame of the reference for
  comparison (keep reference frames local, never in the episode or the repo).

## 6. Sound
- **One sound vocabulary for the episode:** a soft round **pop on every graphic**, as loud as the stressed syllables of
  the voice (never louder); a **whoosh on every whip pan** with its peak on the cut; glockenspiel / celesta for cute
  moments; riser, sub-drop and reverse cymbal only at big moments; foley only for actions you really see (no apple bite
  when nobody bites). The same thing on screen always gets the same sound.
- **Every cut gets a sound that belongs to its picture** – also when the sentence starts with a quiet word (an air
  rush into white light, the hiss of a TV, paper for a list). Silent cuts feel dead.
- **Check every effect by listening before using it.** A sound file's name is not what it sounds like: a "racket hit"
  sounded like a light switch, a "shutter snap" like a can, "chips crunch" like ice cubes, "heels walk" like a box lid.
  With an audio tool (earshot `describe`) or your own ears – if it doesn't sound like the thing, don't use it (for
  footsteps that fail, lay a city ambience under the street picture instead).
- **Effects with a lead-in** (a cell door, a heavy object) start earlier; check the onset against the cut.
- **Levels:** music ~13 dB under the voice (a score file sets `export const MIX = { music: -8.6, duck: -3 }`), no effect
  louder than the voice syllables (`tools/mixcheck_stems.py`; a heartbeat or a sub-drop sounds soft but is loud on the
  meter). Final: −14 LUFS with a two-pass loudnorm and true peak −2.2 dBTP, because AAC raises the peak by ~0.3 dB.
- **The music never stops.** The reference stops its music before punchlines; in practice that sounded like a gap every
  time. The music runs under the punchlines. A change of theme is a crossfade **inside a sentence pause** (the new theme
  starts in the pause, the old fades over it); if one ends before the word and the next starts on the word, there is a hole.
- **Own music:** an own melody, written for the character (dark material for a dark story). Lead lines from real
  instrument recordings (piano, harp, strings); a choir or an organ made in code never carries alone – it reads as
  synthetic. Check how real it sounds before using it. Measured tags are rough; the person's ear decides.
- **Comedy stops at the end of a life:** from the low point on no gag sounds (pops, dings), only foley, whoosh, sub-drop.

## 7. Text devices that work
- Name tag on the hero, pointer labels with arrows, strike-through → 13 frames → a yellow replacement, stamps, counters,
  close-up inserts (an object fills the frame for 2–4 s), a list gag with three labels (the last one the joke).
- **Every plant gets an old photo with a red circle** when it is planted ("Remember that." / "Hold that thought."), and the
  same photo comes back at the payoff.
- **The comment call is its own graphic:** a pause sign, the crib with a shadow baby, an own comment box with an arrow
  down, likes with a crown – no platform logo and no channel name.
- **Death only as a silhouette.**

## 8. Keep this file alive
Every time a part is accepted or the person gives feedback, the rule behind it goes into this file (in general words,
without anyone's private data), new check tools go into `tools/`, and the change goes into `CHANGELOG.md`. Somebody who
installs the skill gets only these files – what is not written here does not exist for them.
