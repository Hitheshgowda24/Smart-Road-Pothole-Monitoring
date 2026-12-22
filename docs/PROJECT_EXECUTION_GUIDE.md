# Project Execution Guide

## Delivered scope

This guide covers the integrated firmware, Wokwi circuit, FastAPI backend, AI modules, React dashboard, and local validation workflow. The repository root `README.md` is the authoritative quick-start guide; this document adds Wokwi and production detail.

## Wokwi browser workflow

1. Create/import a Wokwi ESP32 Arduino project from the files in `wokwi/`.
2. Confirm `diagram.json`, `sketch.ino`, and `libraries.txt` are present.
3. In `sketch.ino`, replace `API_URL` with an authorized public HTTPS endpoint and replace the placeholder node key. Do not commit a real key.
4. Start the simulation and open Serial Monitor at 115200.
5. Wait for MPU baseline and Wi-Fi/NTP initialization.
6. Exercise the potentiometer bands and all button modes.
7. Confirm Serial JSON has an ISO timestamp ending in `Z`, `simulation: true`, and static location source.
8. Confirm the endpoint receives `X-API-Key` and returns 2xx.
9. Stop the endpoint or use an invalid key to verify failure counting and `COMMS DEGRADED`.

Hosted Wokwi cannot call a private localhost endpoint. Use a user-controlled tunnel with suitable access controls or a deployed endpoint. The official network guide documents `Wokwi-GUEST`: https://docs.wokwi.com/guides/esp32-wifi.

## Wokwi VS Code workflow

Build the Arduino sketch using the local toolchain, then set the exact output `.bin` and `.elf` paths in `wokwi/wokwi.toml`. The checked-in file expects `wokwi/build/sketch.ino.bin` and `wokwi/build/sketch.ino.elf`. Start the Wokwi extension only after those files exist. Configuration reference: https://docs.wokwi.com/vscode/project-config.

The sketch was compiled during project validation with Arduino CLI 1.6.0 and ESP32 core 3.3.5. The Wokwi extension/runtime remains a manual step because no Wokwi CI token was configured. To reproduce compilation, install Arduino CLI and the libraries in `wokwi/libraries.txt`, copy `wokwi/sketch.ino` into a same-named Arduino sketch folder, and compile for `esp32:esp32:esp32`.

## Select another node profile

For Wokwi, copy the profile constants from the selected `firmware/node_00x/node_config.h` into the top profile block in `wokwi/sketch.ino`, including its unique key placeholder. For the shared entry point, define `NODE_PROFILE_HEADER` as `"../node_002/node_config.h"` or `"../node_003/node_config.h"` at compile time. Do not run two physical devices with one key.

## Static checks on Windows PowerShell

From the repository root, the following commands inspect syntax without modifying files:

```powershell
Get-Content -Raw .\wokwi\diagram.json | ConvertFrom-Json | Out-Null
Get-Content -Raw .\firmware\node_001\profile.json | ConvertFrom-Json | Out-Null
Get-Content -Raw .\firmware\node_002\profile.json | ConvertFrom-Json | Out-Null
Get-Content -Raw .\firmware\node_003\profile.json | ConvertFrom-Json | Out-Null
python -c "import tomllib,pathlib; tomllib.loads(pathlib.Path('wokwi/wokwi.toml').read_text())"
```

A JSON/TOML parse verifies syntax only. It does not verify Wokwi part pin names, compilation, electrical operation, network access, API behavior, or field validity.

## Production checklist

- Replace simulation-only insecure TLS with certificate validation.
- Provision credentials securely and support rotation/revocation.
- Replace demonstration coordinates with approved surveyed data.
- Validate sensor mounting, baseline method, thresholds, and timing using labelled field observations.
- Add persistent unsent-message queue, watchdog, brownout/power protection, and signed update/rollback.
- Document retention, access, privacy, and incident response.
- Keep simulation and production records distinguishable throughout ingestion and reports.

All web-derived guidance is paraphrased for compliance with licensing restrictions.
