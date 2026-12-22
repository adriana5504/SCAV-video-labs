# Exercise 7 — AI pipeline: themeable Monster API Studio

This folder contains the Exercise 7 implementation for issue #3. It is a
standalone copy of the Exercise 6 browser client with a persistent dark/light
theme. The existing API routes are unchanged.

## Run

Start the P2 API and serve this folder from the repository root:

```powershell
docker compose -f P2/docker-compose.yml up --build -d --wait
python -m http.server 8003 --directory P2/ex7-ai-pipeline
```

Open <http://127.0.0.1:8003/>.

## Theme behavior

- The first visit follows the operating-system `prefers-color-scheme` value.
- Dark mode remains the safe fallback if the preference cannot be read.
- The compact rectangular theme control switches between Light and Dark using
  the supplied `sun-icon.png` and `moon-icon.png`; a divider separates the two
  choices.
- The selected theme is stored as `monster-api-theme` in `localStorage`.
- Reloading the page restores the selected theme.
- The selected option uses the same accent colors as the other controls, and
  keyboard focus and readable contrast are retained in both themes.

## Verification

```powershell
node -e "const fs=require('fs'); const html=fs.readFileSync('P2/ex7-ai-pipeline/index.html','utf8'); const a=html.indexOf('<script>')+8,b=html.indexOf('</script>'); new Function(html.slice(a,b)); console.log('Exercise 7 JavaScript syntax OK')"
```

The API functionality remains inherited from Exercise 6. The final human
decision is made on the GitHub pull request after Copilot's code review.

The Codex review findings are recorded in
[`CODEX_REVIEW.md`](CODEX_REVIEW.md). The light-theme contrast finding has been
fixed; browser interaction evidence remains recommended before merging.

My human decisions and manual corrections are recorded in
[`HUMAN_REVIEW.md`](HUMAN_REVIEW.md). The download link uses `#1a522c`, and the
theme control uses the supplied local icons with accessible text labels.

The icon files are loaded locally, so the control works without an external
icon library or network request. CSS masking applies the current theme accent
to both icons, while the fallback text symbols remain available in browsers
without CSS mask support.
