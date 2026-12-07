# Phase 7.7 · Ask AmendLens UI integration

Implementation commit `dc856af1ea1225866bf429a9647ff5c0aa16bc51`, based on `8d2c88f3cfeb79f7359cfedbf657bac67e80d994`.

Ask AmendLens submits each question independently to `POST /api/awareness/structured` through the existing `VITE_API_URL` configuration. The chat renders applicable sections in English or Kannada, preserves the response language for each turn, and keeps official quotations separate in expandable source cards. Reviewed amendment footnotes have distinct labels. The five-tab navigation, themes, and language selector are unchanged.

The composer prevents concurrent submissions, supports Enter to send and Shift+Enter for a new line, and keeps an unrelated draft during retry. Requests time out after 20 seconds. Network errors, server unavailability, timeout, and provider-disabled fallback have distinct messages. Retrying replaces the failed turn. Chat data stays in the current tab and only the submitted question and language are sent. External providers remained disabled.

## Verification

- **Backend** — All 123 tests passed. The existing launcher started the offline classifier and all 2,381 evidence chunks with a separate SQLite copy for testing.
- **Frontend** — ESLint, TypeScript, and the Vite production build passed.
- **Browser** — English and Kannada constitutional questions, 86th Amendment significance, all Article 334A conditions, assault and wage abstention, clarification, unrelated questions, and provider-disabled fallback passed. Expanded sources showed official English wording and HTTPS PDF links with page references. Light and dark layouts passed at the 390 px preview and the chat fit a 360 px browser viewport. New long replies scrolled to the answer heading.
- **Browser recovery** — A temporary loopback proxy exercised connection loss, HTTP 503, and the timeout against the real interface. A pending submission blocked an extra send. Retry recovered through the live backend, retained the separate draft, and kept a single turn for the original question.

## Remaining limitations

The app still needs a reachable FastAPI backend. The browser checks exercised responsive layouts and keyboard submission. Physical Android keyboards, WebView behavior, and APK packaging remain unverified. Phase 8 verification, conversational memory, and packaging remain outside this phase.
