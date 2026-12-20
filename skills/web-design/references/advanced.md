# Audit a complete form journey under failure

Pick the primary task and define the visible result of success. Rehearse it with a keyboard, a narrow viewport, zoom, long translated labels and slow responses. Use mock submissions or an authorized test environment.

1. Start empty. Confirm labels remain visible after typing, required formats are discoverable and the primary action is reachable without an overlay covering it.
2. Submit an invalid value. Keep valid entries. Associate errors with the affected controls, announce the result and provide a clear focus path to correction.
3. Simulate a delayed response and repeated activation. Preserve focus and show progress. Verify a single logical submission with the application layer. A disabled button alone cannot guarantee this.
4. Test a known rejection separately from lost confirmation. Restore editing on rejection. For an uncertain result offer a status check before another submission.
5. Verify the confirmation names the outcome and next step. Return through browser history and check for accidental resubmission.

Report the first blocked interaction, viewport, input method and proof after repair. Mark untested assistive technology explicitly.
