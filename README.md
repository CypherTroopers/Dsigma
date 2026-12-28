# DeepSigma

Open [index.html](index.html) in a browser to read the complete presentation. The table of contents links to sections on the same page. A link such as `#team` opens the team section.

## Run locally

Python 3.7+ is enough for HTTP. No additional packages are required.

```sh
git clone https://github.com/CypherTroopers/Dsigma.git
cd Dsigma
./start.py --host 127.0.0.1
```

Open [http://127.0.0.1:9800/](http://127.0.0.1:9800/). For an existing server, `./start.py` listens on all interfaces by default. Restart a running copy once after upgrading from the multi-page version.

- `./start.py --diagnose` checks the HTTP server and logs incoming connections.
- `./start.py --pq` enables optional post-quantum HTTPS. It requires Python 3.10+ linked to OpenSSL 3.5+, the OpenSSL 3.5+ CLI and a compatible client.

## Edit the presentation

Each file in [pages/](pages/) contains one editable HTML section. Edit [summary.html](pages/summary.html) for the introduction, [team.html](pages/team.html) for biographies or [market.html](pages/market.html) for chart data. Keep the section ID aligned with the filename. Use paths relative to the site root, such as `assets/images/globe.webp`, and link to other sections with `href="#terms"`.

Edit [template.html](template.html) for the header, navigation labels and reading order. Each navigation link matches a section file. Shared styles, scripts, images and fonts are in [assets/](assets/).

The Python server reads the sources on each request. Save your changes and refresh the browser. Old URLs such as `/pages/team.html` redirect to the corresponding section.

## Build and verify

Run these commands before committing changes or publishing static files.

```sh
python3 build.py
python3 -m unittest discover -s tests
```

- `index.html` is generated. Publish it together with `assets/` for static hosting. Direct edits to this file are overwritten on the next build.
- `dist/standalone.html` contains the entire presentation with embedded styles, scripts, images and fonts. Share it as a single file. The Python server also generates this edition at `/standalone.html`.
