# Caspian Daryn

https://aziouza.github.io/caspian-daryn/

GitHub Pages publishes the root of main using the built-in pages-build-deployment workflow. Check the Actions page after pushing. The backup/before-pages-refresh branch retains the previous website.

The three languages use index.html, ru.html and en.html. Shared articles live in data/content.json. Use Kazakh|Russian|English to supply translations. Keep this public repository free of credentials, student records and private documents. All published content and uploaded PDFs are public, including their Git history.

The /admin/ editor requires the repository owner's GitHub identity and repository write permission. For direct editing without a token use GitHub's authenticated file editor. The web editor accepts a short-lived fine-grained token limited to this repository with Contents read/write, kept in memory. Disconnect after editing. Do not share it. Branch protection and GitHub access settings remain authoritative.

Practice quizzes in assets/ui.js run locally. Answers are public, certificates are unofficial and up to 20 results are kept in browser storage. Do not use this for ranked or official exams. No central student database is connected.

Preview with python -m http.server 8080 in the repository. Test with python tests/pages.py http://127.0.0.1:8080/ from the repository root after installing Playwright and Chromium.

## Impeccable design tools

Impeccable v4.13.16 (Apache-2.0) is installed as a project-scoped Codex skill in `.agents/skills/impeccable/`, copied from [the official project](https://github.com/pbakaus/impeccable/tree/ba1ff6f68a9f5ac8b0ef3275214765a0ec41a83f). It is a development tool only: no browser bundle, public site dependencies, or deployment configuration have been changed.

In a Codex session opened in this repository, use `$impeccable init` to establish project context, then `$impeccable audit`, `$impeccable critique`, `$impeccable polish`, or `$impeccable adapt` with a specific target. The official launcher may download its checksum-verified engine on first use; a restricted network can prevent that. Manual installation does not enable automatic design hooks. For full installation or updates, consult the [official documentation](https://impeccable.style/docs).

## Official diploma and certificate verification

The independent certificate registry is at `certificates/` (staff) and `verify/` (public). The existing quiz and CMS continue unchanged. See [installation and security checklist](supabase/SETUP.md). Live issuance is deliberately disabled until the authorised institution configures its own Supabase project and permanent verification URL.
