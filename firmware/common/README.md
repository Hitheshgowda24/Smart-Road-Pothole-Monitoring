# Shared ESP32 firmware configuration

`wokwi/sketch.ino` is the directly runnable, self-contained simulation firmware. `SmartRoadFirmware.ino` is the shared build entry point: it includes one node profile and then the same implementation, avoiding behavioral drift. It selects `NODE_001` by default. Override the `NODE_PROFILE_HEADER` compiler definition with `"../node_002/node_config.h"` or `"../node_003/node_config.h"` for another node. Keep the repository-relative layout when using this entry point. The profile headers deliberately contain placeholders rather than secrets.

## Profile selection

- `firmware/node_001/node_config.h`: `NODE_001`, segment 001.
- `firmware/node_002/node_config.h`: `NODE_002`, segment 002.
- `firmware/node_003/node_config.h`: `NODE_003`, segment 003.
- `profile.json` is the machine-readable deployment record. Every location uses `source: static_configuration`; there is no GPS receiver in the circuit.

The coordinates are demonstration configuration only. Replace them with surveyed coordinates before field use. Give every node a distinct backend-issued key and never commit a real key. The Wokwi default network is `Wokwi-GUEST` with an empty password. A private localhost API is not reachable from the hosted simulator, so use an authorized public HTTPS endpoint or tunnel.

## Shared behavior

The MPU6050 is calibrated at boot. The algorithm calculates acceleration-magnitude deviation, gyro magnitude above baseline, and distance deviation, then combines them with weights 0.65, 0.20, and 0.15. This local score is demonstrative, not a validated road-condition model. The potentiometer or button-selected mode supplies a repeatable condition floor: normal 0.15, warning 0.58, critical 0.90. Thresholds are warning 0.40 and critical 0.75.

NTP supplies UTC timestamps. Telemetry uses the implemented top-level FastAPI field names and `X-API-Key`; raw MPU6050 values are converted to g and degrees/second. Wi-Fi reconnect delay grows from 1 to 30 seconds. Three consecutive send failures produce a local communication warning while sensor acquisition continues.

## Production changes

Validate TLS certificates rather than using the simulation-only insecure HTTPS client, provision keys outside source control, calibrate per enclosure/vehicle, protect and level-shift 5 V signals, add watchdog and persistent queueing, and validate thresholds against labelled field data.
