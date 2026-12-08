# Produce a requested study lesson

Read this only when the user requests audio. Use the existing `./pdftoaudio` CLI for every generation, regeneration, and finalization stage. This is a study-specific handoff to the existing renderer, not another speech engine. The podcast plugin need not be installed.

## Prepare

Locate the user's actual pdftoaudio checkout, not this installed plugin cache. Read its repository guidance, `README.md`, `REQUIREMENTS.md`, and actual command help. Verify the chosen voice, script edition, objective map, checked answers, and requested runtime. Retain an established voice preference; otherwise use or agree on the configured voice.

Keep scripts under ignored `books/` and jobs under ignored `jobs/`. Use a new job slug for changed narration: synthesis may reuse completed MP3 chunks. Resume only after matching script/chapter/chunk/voice state. Keep credentials in the existing external configuration. Estimate text usage and disclose pricing assumptions before paid synthesis; an audio request normally authorizes rendering, while curriculum/manuscript requests do not.

Plain-text TTS cannot guarantee answer silence. Use a spoken invitation to pause and separate question/explanation chapters where useful. Do not insert SSML tags or stage directions into text, or promise precise timed gaps. A precise-pause feature requires an explicitly scoped CLI enhancement.

## Existing text route

Check options against current help. With a fresh job name and the actual narration file:

```bash
uv run ./pdftoaudio import-text course-lesson-v1 books/course/lessons/lesson/v1/script.txt
uv run ./pdftoaudio chapters course-lesson-v1
uv run ./pdftoaudio chunk course-lesson-v1
uv run ./pdftoaudio synthesize course-lesson-v1 --provider google
uv run ./pdftoaudio finalize course-lesson-v1
uv run ./pdftoaudio status course-lesson-v1
```

Inspect included text, chapter plan, chunk report, and TTS validation before synthesis. Supply the selected voice using the documented option. Only synthesis contacts the speech provider in this route. Stop on a failed stage and inspect its report; resume unchanged chunks after a transient failure instead of regenerating them blindly. Do not call speech APIs directly or assemble delivery audio outside the CLI.

## Verify and deliver

Check CLI completion and every expected ordered segment. Inspect MP3/M4B codec and measured duration, M4B chapter order and timestamps through the file's end, and decode both outputs with ffmpeg to detect corruption. Technical inspection does not establish pronunciation or listening quality; sample actual audio when the environment supports it and state which checks occurred. Revise material runtime misses through a fresh script edition rather than padding or changing playback speed silently.

Deliver the outputs, script, notes, exercises, separate answer key, source/claim records, measured runtime, and remaining limits. A local delivery is complete without cloud upload or public publishing. Those actions require their own requested destination and authorization. Rendering does not update learning status; record exposure only when there is evidence that the learner listened.
