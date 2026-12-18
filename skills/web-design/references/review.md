# Verify a real journey

Pick representative narrow, medium and wide widths such as 320, 768 and 1440 CSS pixels. Include one size just below the point where navigation or columns collapse.

| Probe | Pass condition | First place to inspect |
| --- | --- | --- |
| Long URL, large number, missing image | All actions still reachable | Intrinsic sizing, flex minima, fallback content |
| Keyboard only | Visible focus follows reading order and returns after dialog close | Native controls, focus management, overlays |
| Zoom and reflow | Labels and actions remain visible without page-wide horizontal scroll | Fixed heights, sticky navigation, breakpoint assumptions |
| Invalid form, slow retry | Error associated with input, edits survive, one logical submission | Pending state, validation and server-side duplicate handling |
| Motion reduced, dark theme if supported | State and meaning remain visible | Contrast, transition dependency, icon labels |
| Refresh, deep link, back | Correct content, selection and navigation | Route state, browser history and data cache |

Inspect contrast, meaningful heading order, accessible names, form instructions and controls hidden by sticky elements. Test interaction with a real input method where available. Automated scans cover only part of accessibility. Check console and network failures, image sizes, layout shifts and the slowest step in the main flow. Report measured observations and matching screenshots without exposing private data.

[WCAG quick reference](https://www.w3.org/WAI/WCAG22/quickref/)
