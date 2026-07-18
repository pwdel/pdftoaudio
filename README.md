## Project Workspace

Create the local working folders before the first book:

```bash
./pdftoaudio workspace --fix
```

Put source PDFs in `books/`:

```text
books/my-book.pdf
```

Generated job files are written under `jobs/<book>/`. The repository keeps `*.pdf`, `books/*`, and `jobs/` in `.gitignore` so source PDFs, generated text, and audio do not get checked into GitHub by accident. Credentials belong outside repositories under `$HOME/.keys/`.

Machine setup lives in `REQUIREMENTS.md`.

Set up the locked Python environment with uv:

```bash
direnv allow
uv sync --locked
```

## Job CLI Workflow

The new workflow uses one directory per book under `jobs/`.

```bash
./pdftoaudio workspace --fix
./pdftoaudio init my-book ./books/my-book.pdf
./pdftoaudio extract my-book
./pdftoaudio sanitize my-book
./pdftoaudio review my-book
./pdftoaudio clean my-book --mode codex
./pdftoaudio chunk my-book
./pdftoaudio synthesize my-book --provider google
./pdftoaudio finalize my-book
./pdftoaudio status my-book
```

Files are written under:

```text
jobs/my-book/
  source/original.pdf
  text/raw.txt
  text/sanitized.txt
  text/cleaned.txt
  cleanup/sections.json
  cleanup/input/001.json
  cleanup/output/001.json
  reports/sanitize.json
  reports/line-map.json
  reports/review.json
  reports/cleanup.json
  reports/cleanup.md
  reports/tts-validation.json
  reports/chunk.json
  reports/synthesize.json
  reports/finalize.json
  chunks/001.txt
  chunks/001.txt.done
  chunks/002.txt
  audio/001.mp3
  audio/final.mp3
  manifest.json
```

`sanitize` applies conservative character and whitespace cleanup. `review` flags suspicious line ranges without editing text. `clean --mode codex` repairs extraction damage in resumable sections and records each change. `chunk` splits cleaned text into TTS requests, `synthesize` creates MP3 segments, and `finalize` joins them into one audiobook.

## Codex Cleanup

```bash
./pdftoaudio clean my-book --mode codex
```

Cleanup preserves prose meaning and order, joins PDF-wrapped paragraphs, repairs split words, and removes reviewed page furniture. Codex converts dense code listings and tables into spoken explanations while retaining technical meaning. Each section carries a source digest, so reruns reuse completed work and reject stale output.

Use `--section N` to clean one section without assembling the book. Use `--force` after changing sanitized text or cleanup settings. Audit details live in `reports/cleanup.json` and `reports/cleanup.md`.

`chunk` reads `text/cleaned.txt` by default:

```bash
./pdftoaudio chunk my-book
```

For diagnostics, you can bypass cleanup explicitly:

```bash
./pdftoaudio chunk my-book --source sanitized
```

The default chunk limit is 4,900 UTF-8 bytes. `chunk` keeps each request-sized file under that byte limit. It prefers sentence endings, then paragraph, line, and whitespace boundaries; if punctuation is missing, it still chunks by size instead of treating the whole run as one sentence.

`synthesize` uses Google TTS for now:

```bash
./pdftoaudio synthesize my-book --provider google
```

By default it uses `en-US-Casual-K`, writes MP3 segments under `jobs/my-book/audio/`, and creates `chunks/NNN.txt.done` sidecars after successful synthesis. Keep Google credentials outside repositories at `$HOME/.keys/googletexttospeech/gen-lang-client.json`, or pass `--credentials` with another external path.

Before contacting Google, synthesis rejects empty text, replacement characters, unsafe controls, and sentences of 500 characters or more. Literal `<`, `>`, and `&` produce warnings because the current provider sends plain text rather than SSML.

## Final Audio

```bash
./pdftoaudio finalize my-book
```

`finalize` verifies the ordered synthesis report and every expected MP3, then uses FFmpeg to create `jobs/my-book/audio/final.mp3`. `stitch` is an alias. The command records inputs, duration, and byte size in `reports/finalize.json`.

## Long Sentences

Google TTS can reject input that contains very long sentences. The older `sentences_length` helper still exists for inspecting one legacy chunk file:

```bash
./sentences_length ../text/document_title/04.txt
```

The new CLI checks this earlier:

```bash
./pdftoaudio review my-book
```

`review` scans `jobs/my-book/text/sanitized.txt` and writes `jobs/my-book/reports/review.json`. Sentences at 500 characters or longer are reported with the issue code `long_sentence`. The command only reports the issue; it does not split or rewrite the sentence.

The older script workflow still exists while the CLI migration is in progress.

## Older Script Workflow

* Place a text PDF within the `books/` directory. To make it easier, rename it something that is easy to type such as, `pdf_name.pdf`
* Within the project root directory, run `./read pdf ${pdf_name.pdf}` in the terminal.
* App will extract the text from the pdf and give a rough estimate on the cost to convert to audio .mp3 file using Google TTS standard.
* Review and clean up the .txt file manually, erase any oddities that you don't want in your mp3 file.
* Activate the Google TTS / Audio container by running `./read speech pdf_name.pdf.txt` (the `pdf_name.pdf.txt` is a placeholder to later turn this into a full function). This will put you in the container shell after installing needed tools.
* With your cleaned up `pdf_name.pdf.txt` file, run `chunk_texts pdf_name.pdf.txt` to chunk the large text file that you manually cleaned up into 5000 or less byte chunks numbered `01.txt`, `02.txt` and so on in the directory `pdf_name`. This is necessary to make requests via Google TTS.
* Run `texttospeech pdf_name` on your designated text file. This will send requests to Google TTS and output individual files of the format `01.mp3`,`02.mp3`, etc. to the directory `audio/pdf_name`. Please see the section on Google TTS Quotas below for API usage.
* Finally you can string together all of the mp3s generated by running the command `string_together_mp3s pdf_name` which will place a final mp3 titled `audio/finalized/pdf_name.mp3` which will be a concatenation of all of the individual numbered mp3 files.

## About Google TTS Quotas

* As of writing this readme file, Google TTS imposes a 5000 bytes per request quota, and a 1000 requests per minute quota.
* Therefore:

```
(5000 bytes/request)(1000 requests/minute) = 5000000 bytes/minute = 5M bytes/minute
```

* If appropriately chunked, assuming there are 300,000 characters in a large document, this would suggest around 16 large documents per minute can be processed.
* That being said, the free tier of Google TTS is 1,000,000 or 1M bytes, so after 1M bytes there would be a cost per byte.
* Bytes are approximately equal to one character, accepting special characters which may be more than one byte, but our cost estimation function assumes incorrectly that 1 character = 1 byte.


[Google TTS Quotas](https://cloud.google.com/text-to-speech/quotas)


## SSML Reference Guide

https://cloud.google.com/text-to-speech/docs/ssml

## Known Errors in Google SSML

### Sentences Too Long

* The following type of error may arise:

`An error occurred: 400 This request contains sentences that are too long. Consider splitting up long sentences with sentence ending punctuation e.g. periods. Also consider removing SSML sentence tags (e.g. '<s>') as they can confuse Cloud Text-to-Speech.`

* We have put together `sentences_length` to analyze individual documents for sentences that might be too long. Run this on the document in question with, for example:

```
./sentences_length ../text/document_title/04.txt
```

* ...This will print out the length of each sentence via a simple regex function, demarcating sentences by `.`, `!` or `?`.

* Typically sentences with 500+ characters are too long for Google TTS.
