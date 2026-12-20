# Resume a form after sign-in or a popup

Use the host's supported browser controls and takeover flow. Keep the original application tab, visible record identifier, intended action and last confirmed step. Never capture passwords, codes or session material.

1. If authentication moves to another tab, identify the requested application and expected return destination. Hand private authentication to the user when required. Reuse the authenticated session.
2. On return rediscover visible tabs and page state. Recheck account, workspace and record. Discard element handles and screen positions from before the redirect.
3. Compare the saved state with the intended change. A visible success toast might refer to a different request. An empty form might be a fresh draft after a successful submission.
4. If submission may already have happened, inspect the record or confirmation history before another click. If it is pending, wait within a bounded interval. If inaccessible, report the uncertainty.

For read-only requests stop at the evidence. Keep screenshots limited to required content and avoid exposing other tabs or personal data.
