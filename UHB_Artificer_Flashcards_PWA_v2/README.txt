UHB Artificer Flashcards PWA v2

Purpose:
- Simple offline flashcard PWA based on the user's Paint layout.
- Main screen has only Review and Test.
- Review shows term/title at top and meaning below at the same time. There is no flip/reveal behavior.
- Test shows one meaning and five possible title answers.
- Navigation buttons are placed at the bottom of screens.
- Progress screen is available from bottom navigation and localStorage preserves progress.

Run locally:
1. Unzip the package.
2. Open a command window in this folder.
3. Run: python -m http.server 8000
4. Open: http://localhost:8000

Direct file opening can show the app, but service-worker offline/install behavior requires localhost or HTTPS.
