# Caspian Daryn

https://aziouza.github.io/caspian-daryn/

GitHub Pages publishes the root of main using the built-in pages-build-deployment workflow. Check the Actions page after pushing. The backup/before-pages-refresh branch retains the previous website.

The three languages use index.html, ru.html and en.html. Shared articles live in data/content.json. Use Kazakh|Russian|English to supply translations. Keep this public repository free of credentials, student records and private documents. All published content and uploaded PDFs are public, including their Git history.

Manage public content with the [Content Admin form](https://github.com/aziouza/caspian-daryn/actions/workflows/content-admin.yml). Sign in as repository owner aziouza, select Run workflow from main, choose the section, and enter Kazakh|Russian|English text. Leave publish unchecked to validate without changing anything, or check it to commit only data/content.json and trigger the Portal quality gate; the live site is updated only after that gate succeeds. For editing, use the existing record ID from data/content.json. Student results, winners, protocols and contact fields are excluded from the editor. Never publish private or personal data. The public portal contains no link to content administration. Access the GitHub-authenticated form directly as repository owner; no authentication or write credentials live on Pages.

Practice quizzes in assets/ui.js run locally. Answers are public, certificates are unofficial and up to 20 results are kept in browser storage. Each attempt draws four maths questions or three questions in other subjects from the existing question bank; previous results retain their original score denominator. Do not use this for ranked or official exams. No central student database is connected.

Preview with python -m http.server 8080 in the repository. Test with python tests/pages.py http://127.0.0.1:8080/ from the repository root after installing Playwright and Chromium.

## Impeccable design tools

Impeccable v4.13.16 (Apache-2.0) is installed as a project-scoped Codex skill in `.agents/skills/impeccable/`, copied from [the official project](https://github.com/pbakaus/impeccable/tree/ba1ff6f68a9f5ac8b0ef3275214765a0ec41a83f). It is a development tool only: no browser bundle, public site dependencies, or deployment configuration have been changed.

In a Codex session opened in this repository, use `$impeccable init` to establish project context, then `$impeccable audit`, `$impeccable critique`, `$impeccable polish`, or `$impeccable adapt` with a specific target. The official launcher may download its checksum-verified engine on first use; a restricted network can prevent that. Manual installation does not enable automatic design hooks. For full installation or updates, consult the [official documentation](https://impeccable.style/docs).


## Production readiness and quality gate

- Pull requests and pushes to main run the **Portal quality gate** workflow (static checks, certificate unit/state tests, real Chromium at 360/768/1440 px, and public-artifact allowlist).
- Administrator: configure branch protection/ruleset for main and require **Quality checks** before merging. Protect the branch against direct pushes and bypass; the workflow alone cannot enforce this setting.
- To switch from the existing branch-based Pages publishing to tested-artifact deployment, set Settings > Pages > Source to GitHub Actions, then set repository Actions variable `PAGES_ACTIONS_ENABLED=true` and manually run Portal quality gate. The deploy job is opt-in until then. Once enabled it publishes only the files allowed by tests/build_public.py, and only after all tests pass. Keep the existing publication source until ready to switch.
- The official certificate verifier is deliberately disabled until a separate institution-approved Supabase project is configured. Follow [Supabase setup](supabase/SETUP.md). Do not enter private keys or student data in this repository.
- The official private staff application is not yet delivered: deploy it separately with Auth, RLS, role verification, MFA and an institution-approved storage policy. Do not publish staff routes on GitHub Pages.
- Practice participation certificates are unofficial and anonymous. The portal exposes no name/alias input. The disabled official QR route remains preserved for continuity; public navigation does not promote it.

Local checks: `python tests/portal_check.py`, `node tests/certificates-unit.cjs`, `node tests/verification-state.cjs`; install Playwright and run `python -m playwright install chromium` before the browser suite. Set CHROMIUM_EXECUTABLE only when a working system browser is available.

## Classic layout performance
The original IBM Plex Sans TTF fonts remain for PDF generation and older-browser fallbacks. The public portal and QR verifier prefer losslessly converted WOFF2 versions: same font glyph map and metrics, no added network dependency. The two compressed downloads total 146,220 bytes vs 436,448 bytes in TTF (66.5% smaller). Main layout, original logo, mountains and waves are unchanged.
