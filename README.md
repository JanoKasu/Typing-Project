# Keystroke

A live typing experiment that visualizes character and bigram patterns. All
analysis happens in your browser; no text is uploaded or saved.

## Run and deploy

Open `index.html` in a browser, or run the included local server with Python:

```text
python Main.py
```

Visit `http://localhost:8000`. Deploy `index.html`, `styles.css`, and `app.js`
together to any static web host. The app can also be embedded in a portfolio
with an iframe pointing to its hosted URL.

To run the browser checks, start the static server above and visit
`http://localhost:8000/tests/browser.html`.

Type or paste text into the input to update the statistics and visualizations,
including a keyboard layout optimized for your text by gradient descent (run
in the browser). The text is never stored or uploaded; it only drives the
displayed layout.
Use **Clear text** to start over, or **Try sample text** for a quick demo. Your
typing sits beside the trained model, with the same data for each: stats, the
eight most common pairs (as a share of all pairs), a network of the 60
strongest connections, and a keyboard layout. A match score shows how similar
your pair frequencies are to the model's.

Letters are lowercased, and only ASCII letters and `,./;` are counted. Other
characters, including spaces, are removed before pairs are counted, so pairs
can cross spaces but not new lines. A pair and its reverse share one frequency.

## Train on Project Gutenberg

The included `model.json` is trained on five public-domain Project Gutenberg
books. The browser loads this saved model after the page starts and displays
the trained keyboard under **The trained model**.

To reproduce or refresh it:

```text
python TrainGutenberg.py
```

The trainer downloads and caches the clean book bodies in `files/gutenberg/`,
counts them with the same rules as the browser, trains the relaxed
gradient-descent layout, and saves `model.json`. Supply `--book-id` repeatedly
to choose a different corpus. A local server is required to load `model.json`,
so use `python Main.py` rather than opening `index.html` directly.

Run `python Optimizer.py` to experiment with a custom frequency file and
compare the result against QWERTY. The desktop prototype is optional and also
uses the same reader and optimizer.
