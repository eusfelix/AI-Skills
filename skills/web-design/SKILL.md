---
name: web-design
description: "Design, build or improve a website, landing page, dashboard or web app interface. Fix mobile layout, accessibility, UX, visual hierarchy and responsive behavior. „Se suprapun butoanele pe telefon” or „fă formularul mai ușor de completat de pe mobil”. For server errors or downtime use web-hosting."
---

# Web design and interface implementation

**Language.** Reply in the language the user writes in, whether English, Romanian or another one. Apply this to questions, approval prompts, headings, report labels and explanations of helper results or errors, even though this skill is written in English. Use English when the language is unclear. A requested output language takes priority. Keep commands, code, identifiers, JSON fields and quoted messages unchanged. Use the correct diacritics of the language.

Use the project's existing build and preview tools on the available OS. Check font fallback, keyboard shortcuts, scrolling and viewport behavior on target browsers. Label simulated viewport checks separately from real device tests.

For a matching case, see [Audit a complete form journey under failure](references/advanced.md).

**A layout works only with sample content.** Stress a real screen with a long Romanian label, an unbroken identifier, an empty result and a narrow viewport at increased zoom. Keep the primary action reachable by keyboard. Let prose wrap, preserve copyable full identifiers and give wide data its own scroll region where needed. Check focus after filtering removes the selected item. Verify reading order and that the page itself stays usable.

Identify the audience, their primary task and what success looks like. Inspect the existing route, design system, assets, data and build command. For a requested implementation, build the working interface through the real application route. For a critique, prioritize findings by blocked task and user impact.

## Compose the screen

1. Write one concrete sentence describing the first screen. Name what leads visually, what gets less emphasis and the next action. Use real content lengths, including the longest likely label. Preserve established brand tokens and component conventions.
2. Choose a composition from [layout decisions](references/layout.md). Sketch the reading order for narrow screens before fixing desktop columns. Make the most important action easy to reach with a keyboard and a thumb.
3. Set a small type scale, spacing rhythm, text measure and color roles. Use one dominant visual anchor per view. Remove generic decoration and competing calls to action. Use original or authorized assets with a deliberate crop, responsive sizes, dimensions and meaningful alt text where appropriate.
4. Implement semantics first. Connect navigation, actions, validation and data. Define loading, empty, long-content, error, disabled, success and retry behavior where relevant. Keep entered values after recoverable errors. Make double submission harmless.
5. Exercise the primary flow using [visual and interaction checks](references/review.md). Review actual rendered screenshots and fix the most visible failure before taking final captures. If rendering is unavailable, state what was checked statically.

Example for a hosting dashboard with a failed backup. Lead with the affected service, last verified restore point and safe inspection action. Group healthy services in a scan-friendly list. On mobile keep status and the affected resource together, with details on demand. A retry should expose pending state and the eventual job result.

Deliver the working route or requested design artifact, key design decisions tied to the task, tested widths and behaviors, and any mocked data or integration gaps.

Use the selected `safe-mode` session preference for consequential actions. Follow the [expert-team contract](references/expert-team.md) with a frontend designer and an independent accessibility and interaction reviewer.
