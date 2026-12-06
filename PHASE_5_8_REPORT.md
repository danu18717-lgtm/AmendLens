# Phase 5.8 frontend and startup verification

**Status.** Phase 5.8 is accepted as an operational recovery checkpoint. The project owner synchronized the desktop checkout to `9903a0c1284b61d7075f07461f58ced6c0614016`, backed up the database and completed manual desktop acceptance. The historical layout and console failure did not reproduce during the investigation, and its root cause remains unconfirmed.

## Desktop acceptance reported by the project owner

- The updated Windows launcher worked, and the frontend layout and floating navigation rendered correctly.
- The direct FastAPI endpoint and the Vite proxy both reported ML readiness. All six classification results reproduced the writable-checkout results below. Kannada API responses rendered correctly when decoded explicitly as UTF-8. The round-trip timings below were measured in the writable checkout.
- Backend health was OK and the database schema version was 3. The desktop reported 502 Constitutional Articles, 63 verified mappings, 52 reviewed footnotes, 23 amendment numbers with verified links, 106 enacted amendment identities, 15 legal catalogue entries and zero persisted duplicate provision keys.

## Frontend diagnosis

- The initial live desktop browser showed the approved layout at desktop and 390 × 844. The five-link pill used CSS grid and a 999 px radius, with no horizontal overflow. Vite reported that it connected. The reported registration and socket errors did not occur.
- The previously verified Phase 3.2 stylesheet, Vite config, HTML entry and React bootstrap matched the desktop starting revision in Git. The current React layout retained its five-tab navigation and 15 Explore entries.
- The live Vite 7.3.8 refresh runtime exports `register` by name. Its default export provides `injectIntoGlobalHook`. In Chrome, the named register was a function and a real component edit hot-updated over the Vite WebSocket while preserving the composer draft and page state. The earlier `RefreshRuntime.register` error is consistent with the transformed module loading a runtime with a different export shape. The origin of the earlier mismatch was not captured.
- The earlier `localhost:undefined` fallback points to Vite's WebSocket addressing. That addressing failure and the JavaScript runtime export failure are distinct symptoms. The session did not establish a shared cause or a link to the historical broken layout.
- The old launcher polled just 30 seconds and skipped model status. In the writable checkout, the initial Vite process answered proxy requests while dev-module and CSS requests timed out. Application-only dependency discovery, Tailwind scanning limited to frontend source, and file-watcher exclusions for generated trees were applied together. A fresh launch then served the assets, model and proxy in 23.6 seconds. The individual contribution of each discovery change was not isolated.

## Changes and launcher checks

- `START_AMENDLENS.bat` calls `START_AMENDLENS.ps1`. The launcher detects the virtual environment and the extracted model, honors an explicit model path, uses offline flags, polls each server up to 300 seconds, verifies model metadata, verifies direct and proxied API readiness and checks frontend assets. The app opens at `http://localhost:5173/`, retaining the existing browser origin for saved data. Readiness probes use explicit IPv4 loopback. Logs are written under `artifacts/logs`.
- `backend/app/main.py` and `vite.config.ts` provide matching instance identifiers for launcher-managed servers. The launcher can reuse a matching instance and refuses unrecognized listeners. It limits cleanup to processes it started. The Vite HMR client uses the configured frontend port. Dependency discovery starts at `index.html`.
- `frontend/style.css` explicitly scans the frontend for Tailwind utilities. The component structure and design rules were preserved. `eslint.config.js` excludes generated Python and model directories. The launcher, ignore rules and README document startup and logs.
- Configured cold startup passed on API port 8058 and frontend port 5158 with a live copy of the desktop database and the offline model. A second launch reused both servers. A deliberately occupied frontend port returned exit 1 and the other listener remained usable. A concurrent invocation was also refused by the mutex. The absent Python dependency check returned a diagnostic during development. The final dependency probe reflects the required runtime imports. Browser automation used the printed localhost URL. Default-browser handoff, no-model startup and a malformed installation were not exercised end to end in the finalized launcher.

## Chrome and visual acceptance

Live HTTP browser checks passed at 320 × 568, 360 × 800, 390 × 844, 412 × 915, 430 × 932 and 1280 × 900. Checks covered all five tabs, all 15 Explore entries, navigation touch target sizes, layout overflow, composer clearance, Tailwind's computed screen-reader-only utility, global search, 106 amendment rows, amendment details, Article 14, rights, duties, principles, schedules, Preamble, timeline, saved-reference reload, law catalogue access, evidence drawer, Kannada, dark theme and scenario submission. No console errors or uncaught JavaScript errors were recorded in those runs. The source drawer and official-reference links were checked. Remote PDF loading and the native mobile keyboard were not exercised.

The [screenshots](screenshots/phase-5.8/) include original and updated home screens at 390 and 1280 pixels wide, plus live Explorer screens. The original screenshots use the frontend from `ba4316c`, served on a test port against the same live API. They show the healthy baseline.

## Scenario Analyzer and model

The composer in `frontend/app.tsx` calls `submitScenario` in `frontend/api.ts`. FastAPI's `POST /api/scenarios` deliberately returns `unavailable`, `knowledge_not_configured` and an empty evidence array. `POST /api/ml/classify` is a separate experimental domain classification endpoint. The composer does not call it. The English and Kannada screen copy now explains that full analysis is pending and points users to Explore. The API contract and model implementation were preserved.

The live test instance reported model `0.1.0`, taxonomy `0.2.0`, CPU, threshold `0.35` and experimental status. Each of the six requests was sent directly and through Vite. Scores and labels were identical across both paths. Times below are observed HTTP round trips in milliseconds, not isolated inference time. One proxy request took 5.472 seconds during the run.

| Request | Status and returned result | Direct / proxy ms |
| --- | --- | ---: |
| My employer did not pay me this month. | classified, employment_labour (ID 4), 0.925784 | 69 / 88 |
| ಈ ತಿಂಗಳು ಕೆಲಸ ಮಾಡಿದ ಸಂಬಳ ಬಂದಿಲ್ಲ. | classified, employment_labour (ID 4), 0.911047 | 48 / 120 |
| My friend got beaten by an unknown guy. | clarification_required, no labels, English clarification | 72 / 5472 |
| ನನ್ನ ಸ್ನೇಹಿತನಿಗೆ ಅಪರಿಚಿತ ವ್ಯಕ್ತಿಯೊಬ್ಬ ಹೊಡೆದಿದ್ದಾನೆ. | classified, criminal_law (ID 1), 0.907854 | 59 / 176 |
| ಆಕಾಶದ ಬಣ್ಣ ಏನು? | clarification_required, no labels, Kannada clarification | 51 / 611 |
| I have a serious problem. What should I do? | classified, legal_aid (ID 13), 0.366766 | 67 / 107 |

The English assault request missed the expected criminal label. The vague English request returned a label just over threshold even though clarification was appropriate. No score is returned for suppressed labels. These results reinforce the experimental status of the classifier. No calibration or inference changes were applied.

## Regression and integrity

- Backend suite with the actual configured model: **51 passed**. An earlier run with a deeply nested Windows test fixture path passed 48 with three file-publish failures; all passed using a short temporary base.
- ESLint, TypeScript and production Vite build passed. The generated CSS was 20.90 kB.
- Live health, ML status, actual inference, scenario contract and legal catalogue worked both directly and through the proxy. Constitutional API results included 502 Articles, 704 detected footnotes, 480 explicit amendment references, 101 extracted amendment numbers, 63 verified mappings across 52 reviewed footnotes, 23 amendment numbers with verified links and 106 verified directory identities. The live legal catalogue returned 15 items.
- Desktop SQLite opened read-only. `PRAGMA integrity_check` returned `ok`, with zero rows from `PRAGMA foreign_key_check`. Both archived Constitution PDF hashes matched their database values. The desktop and writable model installations passed the existing manifest validator with the original 14 labels, tokenizer, 256-token limit and 0.35 threshold. The original desktop ZIP hash was `e0aa63eef85b77761c9f0906e18916deb725bdbfe5f37e9d379234ca27fa93d2`.
- The early desktop UI inspection and a later connection refusal preceded the owner's successful post-synchronization acceptance. The paired classification measurements above came from the updated writable checkout on separate ports with a desktop database snapshot. The owner subsequently reproduced the classification results on the synchronized desktop.

## Phase 6 handoff

Use the accepted Phase 5.8 desktop commit, schema version 3, verified constitutional evidence and the 15-entry catalogue as the starting baseline. The local classifier remains experimental and separate from the Scenario Analyzer. Phase 4 knowledge expansion and independent legal and Kannada annotation validation remain open. The historical frontend cause, default-browser handoff, native mobile keyboard, remote PDF loading, no-model startup and malformed-installation cases remain unverified. Phase 6 — Multilingual Hybrid RAG is queued for the owner's detailed implementation prompt.