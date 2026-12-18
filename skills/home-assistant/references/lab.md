# Virtual demand lab

[Demand package](../examples/demand_lab.yaml) is a worked example with only two [boolean helpers](https://www.home-assistant.io/integrations/input_boolean/) and one [number helper](https://www.home-assistant.io/integrations/input_number/). Never map the output directly to a heater. A real system needs independent limits, valid sensor range, freshness, minimum cycle times, fault handling and a local override.

## Replay on paper first

Start with the declared initial values. Read branches in order at startup and after each input change. The numeric bounds -1 and 41 include the helper's full 0 through 40 range. The first matching branch wins.

| Input change | Expected virtual demand | Explanation |
| --- | --- | --- |
| Start disabled at 21 | off | Disabled guard |
| Enable at 21 | off | Inside band, preserve previous value |
| Drop to 19 | on | Below 20 |
| Rise through 20, 21 and 22 | on | Both boundaries are inside the band |
| Rise to 23 | off | Above 22 |
| Return to 21 | off | Same input as before, different history |
| Drop to 19 then disable | on then off | Override takes priority |
| Enable while still at 19 | on | Enable is also a trigger |
| Simulate unavailable temperature while on | off | Guard rejects missing data |
| Recover to 21 | off | No automatic demand in the band |

The unavailable row is a synthetic failure case. Avoid forcing device states to simulate faults. On restart these helpers have explicit initial values. Changing the output alone does not retrigger this automation.

## Optional native verification

Only in an authorized isolated instance with no production connections, confirm there are no existing IDs or listeners using these names. For an existing `homeassistant.packages` configuration using `!include_dir_named packages`, use the example as a single file inside that directory. Otherwise follow the installed [package layout](https://www.home-assistant.io/docs/configuration/packages/). Preserve existing mappings. Check the configuration before activation.

Confirm the actual entity IDs match the example. Change only the two inputs and inspect the trace, branch and helper output after each step. If the trace never appears, check package loading and automation ID. If it appears twice, look for duplicate definitions or another writer. After testing remove the lab package, revert its include if introduced solely for this test, validate and confirm the lab is gone.
