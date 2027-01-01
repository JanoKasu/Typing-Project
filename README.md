# Keystroke

**[Try it in your browser](https://janokasu.github.io/Typing-Project/)**

[![Keystroke: a blue keyboard with yellow threads joining the letters of a sentence](docs/keystroke.png)](https://janokasu.github.io/Typing-Project/)

Type anything and watch it become threads on a keyboard. Each thread joins two
characters you typed one after the other. Then see the keys rearrange to suit your
text, and find out which pairs set it apart from 60 modern books, or from a second
text of your own. You can save the keyboard as a picture, too. The picture never
includes your text.

It is a way to explore typing patterns, not a pitch for a new keyboard layout. Your
text is analyzed in your browser and is never uploaded or saved.

## What is interesting inside

- **An optimizer that runs as you type.** It places all 30 keys at once with gradient
  descent, then polishes the result with swaps ([`core/optimize.blood`](core/optimize.blood)).
  Press **Watch the optimizer work** to replay the search step by step, beside the lines
  of code that do it ([`app/replay.blood`](app/replay.blood)).
- **Pictures drawn from scratch.** The saved picture is drawn pixel by pixel, letters
  included, by a small drawing surface in Blood ([`app/canvas.blood`](app/canvas.blood)).
- **A model from real books.** Training reads 60 openly licensed books from 2014 to 2025
  and counts 55,263,505 characters ([`train/`](train/main.blood)).
- **Finger effort measured, not guessed.** A study of 10,165 typing logs and a survey of key
  comfort sets the optimizer's weights ([`docs/finger-effort.md`](docs/finger-effort.md)).
- **One language throughout.** The training, the study, the page, its server and its tests,
  including the one that drives a real browser, are all written in Blood.

Keystroke is written in [Blood](https://github.com/anomalyco/blood). The page is
a static file plus a WebAssembly module, using the
[blood-web](https://github.com/anomalyco/blood-web) framework and its small
JavaScript runtime.

## Project structure

| Folder | What it holds |
| --- | --- |
| `core/` | Pair counting, the match score, the keyboard optimizer, and the saved model format |
| `app/` | The interactive page, compiled to WebAssembly |
| `site/` | The static page around it, its styles, and the build program |
| `train/` | The program that trains the model |
| `study/` | The program that measures the finger effort weights |
| `data/model.json` | The trained model |
| `serve/` | A local web server for the built site |
| `browser/` | A check that drives the finished site in Chrome |

## Set up

Blood is pre-alpha and changes often, so this project pins version **0.0.28**.
Install that version by following the
[Blood instructions](https://github.com/anomalyco/blood#readme). You also need
Clang 16 or newer and `wasm-ld`, which comes with LLVM's `lld`. Blood's Windows
support is experimental.

## Build and run

```text
blood build app.bw_call -o target/keystroke.wasm --emit cdylib --target wasm32-unknown-unknown --opt z --lto full
blood run site.main
blood run serve.main
```

Create the `target` folder first if it does not exist. The site is written to
`target/site` and served at `http://localhost:8001`.

## Test

```text
blood test
```

To check the finished site in Chrome or Chromium, build it for a path, as GitHub
Pages serves it:

```text
blood run site.main -- /Typing-Project
blood build serve.main -o target/serve
blood run browser.main
```

Set `CHROMIUM_PATH` if your browser is not found.

## Publish

Every push runs all the tests. A push to `main` also publishes the site to GitHub
Pages, but only if they pass. In the repository's **Settings > Pages**, the source must be
**GitHub Actions**.

## Train the model

```text
blood run --release train.main                    train on the 60 books
blood run --release train.main -- --retrain       solve again from the saved counts
blood run --release train.main -- --try mine.txt  see a layout for your own text, saving nothing
```

The books are open textbooks and other long works published on
[Pressbooks](https://pressbooks.com). They were chosen by hand to be long, modern and
openly licensed; [`train/books.blood`](train/books.blood) lists each one with its authors,
year and license, and the site credits them all. To change the selection, edit that list.

Their text comes from the [Common Pile](https://huggingface.co/datasets/common-pile/pressbooks),
a collection of openly licensed writing, at one fixed revision. The first run downloads
420 MB with `curl` into `data/corpus/`. Only paragraphs of prose are counted, and a passage
that appears in several books counts once. GitHub Actions repeats the training when
`train/` changes.

## Measure finger effort

```text
blood run --release study.main
```

This downloads about 2 GB with `git` and `curl` into `data/study/`, measures the weights in
`core/optimize.blood` again, and fails if they no longer match.

## How it works

Letters are lowercased, and only ASCII letters and `,./;` are counted. Other
characters are skipped, so pairs can cross spaces but not new lines. A pair and
its reverse share one count and are named in their more common order. The match
score is the cosine similarity between your pair counts and the model's. The lists of
pairs you use more and less compare each pair's share of your text with its share of
the books, or of your second text.

The optimizer gives every key a slot on a 3 by 10 grid. It lowers a cost made of
finger travel between common pairs and the effort of pressing each slot, using
gradient descent over a relaxed assignment and then pairwise swaps.

Changing hands is free. Staying on one hand costs 8, plus 6 for each row crossed, plus 15 if
one finger types both keys. Those are milliseconds, measured from about a million pairs typed
by 3,696 practiced typists. Speed hardly differs from key to key, so the cost of pressing each
key comes from a study of which keys people find comfortable. Each cost is weighted by how
often the key or pair occurs. A few choices are still judgment, and the scores compare layouts
rather than predict typing speed. [Where the finger effort numbers come
from](docs/finger-effort.md) explains each one.

## License

Made by [Ian McCracken](https://github.com/JanoKasu). The code is under the
[MIT License](LICENSE). The font, Familjen Grotesk, is under the
[SIL Open Font License](site/fonts/LICENSE.txt). The books behind `data/model.json` keep
their own licenses, listed in [`train/books.blood`](train/books.blood) and on the site.
