# AmendLens mobile UI redesign

Baseline `d7040da`. The supplied mobile reference guided the Home layout. The new Home screen uses a navy welcome hero, an original gold-outline Parliament illustration and open-book logo, a restrained tricolour accent, and an overlapping composer on an off-white content surface. The four suggested questions open the existing Ask AI conversation and submit through the same structured awareness endpoint. The three feature cards open the existing Article Explorer, Amendment Explorer and Amendment Timeline.

The five-tab navigation uses a raised, gold-ringed Ask AI control. Explore, Ask AI, History and Settings share the navy, gold and theme-aware surfaces. All 15 Explore categories remain available. The redesign keeps the existing preference and bookmark storage, tab-local conversation state, structured answer and source components, and the current HTTP integrations. Scenario questions and local document selection are available in the Ask AI layout.

## Verification

- Checked Home at **320, 360, 390, 412 and 430 CSS pixels** in English and Kannada in both themes. Across all 20 combinations, the geometry checks found no horizontal overflow, header overlap, clipped card or navigation text, or checked touch target smaller than 44 CSS pixels.
- Opened all five tabs at 320 px, confirmed the active state and all 15 Explore categories, and followed each Home feature card to its destination.
- Submitted a typed question with Enter and exercised all four suggested questions across English and Kannada. Live responses rendered through the structured API. The reservation answer displayed its implementation conditions. The expanded Article 14 source showed the indexed quotation and an HTTPS official PDF link.
- Checked short-viewport keyboard scrolling with Tab and confirmed that the page content scrolled while the tab bar stayed in place. Verified voice and attachment availability notices. No browser console errors were captured in the smoke run.
- **ESLint, TypeScript and the production build passed.** The backend, model artifacts and data paths were unchanged from the baseline.

## Screenshots

| Browser viewport | Capture |
| --- | --- |
| 390 × 844 | [English Home, light theme](screenshots/ui-redesign/home-en-light.jpg) |
| 390 × 844 | [Kannada Home, dark theme](screenshots/ui-redesign/home-kn-dark.jpg) |
| 390 × 844 | [Ask AI with Article 14 quotation expanded](screenshots/ui-redesign/ask-en-source.jpg) |

## Remaining limitations

Voice recording and server-side document analysis are unavailable. The file picker still previews a filename locally. Conversations remain tab-local. The desktop browser checks exercise responsive layouts and keyboard behavior. Physical Android, Android WebView, and APK installation checks remain pending. The delivery target is an installable Capacitor Android APK backed by FastAPI over HTTPS.
