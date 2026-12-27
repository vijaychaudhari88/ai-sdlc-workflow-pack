# UI & RTL Review Micro-Checklist (Lazy-Loaded)

Load during **Phase 7 (`sdlc-review`)** only when the `web` or `android` profile is active **and** UI files changed in the diff.

## 9-Pass UI Anti-Slop Redline Rubric

1. **Hierarchy:** One clear primary action, scannable heading order, no competing CTAs or visual noise.
2. **Spacing & rhythm:** Consistent spacing scale, balanced padding, aligned baselines, no cramped or orphaned controls.
3. **Typography:** Legible sizes/weights, comfortable line length, restrained palette of font weights.
4. **Color & contrast:** WCAG 2.2 AA contrast for text and UI states; semantic status colors; dark/light mode parity.
5. **Responsive layout:** Clean flow from narrow mobile to desktop with zero horizontal overflow or clipping.
6. **Interaction states:** Explicit loading, empty, error, disabled, and success states (no silent failures).
7. **Accessibility & keyboard:** Semantic landmarks/labels, visible focus indicators, logical tab order, Escape closes modals/menus.
8. **Motion & stability:** Subtle, purposeful transitions honoring `prefers-reduced-motion`; zero layout shift on load.
9. **Content & XSS hygiene:** Concise real copy (no placeholder slop) and strict escaping of untrusted user text.

## RTL Mirroring Checklist

- **Logical CSS properties:** Prefer `margin-inline-*`, `padding-inline-*`, `inset-inline-*`, `border-inline-*`, and `text-align: start/end` over physical `left`/`right`.
- **Directional icons:** Mirror arrows, chevrons, back/forward, and progress indicators; keep symmetric, media-playback, and brand icons unmirrored.
- **Bidi isolation:** Wrap embedded LTR tokens (URLs, IDs, code, emails, numbers with units) in `<bdi>` or `dir="auto"`.
- **Controls & navigation:** Verify horizontal scroll, swipe gestures, and keyboard arrow keys behave naturally under `dir="rtl"`.
