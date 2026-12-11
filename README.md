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

Type or paste text into the input to update the statistics and visualizations.
Use **Clear text** to start over. The frequency chart shows the eight most
common pairs; the network shows all characters and non-self connections.

Letters are lowercased, and only ASCII letters and `,./;` are counted. Other
characters, including spaces, are removed before pairs are counted, so pairs
can cross spaces but not new lines. A pair and its reverse share one frequency.

Aside from the optional local server, the Python files are the earlier desktop
and experimental keyboard layout prototype. They are not used by the browser
app; layout optimization remains future work.
