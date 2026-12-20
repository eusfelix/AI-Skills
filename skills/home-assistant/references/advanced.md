# Test restart, stale sensors and manual overrides

Model a ten-minute courtesy light using helpers or a simulated entity before touching a physical device. Record the trigger, current state, ownership of the last action, absolute expiry and any manual override.

| Event | Decision to test |
| --- | --- |
| Duplicate motion | Extend or preserve the deadline according to the agreed rule. Avoid independent timers competing over one light |
| Restart before expiry | Reconcile persisted intent with actual state. Restore only the remaining time |
| Restart after expiry | Recheck current ownership and override before applying the expired action |
| Sensor unavailable | Treat as unknown. Do not equate it with no motion |
| Person changes the light | Preserve manual control. Invalidate the stale scheduled action when appropriate |

Inspect traces for skipped conditions, overlapping runs and action errors. Confirm the physical state separately when authorized. Never transfer convenience logic to locks, alarms or heating without device-specific safeguards, failure behavior and independent manual control.
