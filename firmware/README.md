# Firmware profiles

The executable implementation is shared with `wokwi/sketch.ino` to keep the tested simulation and firmware behavior aligned. `common/SmartRoadFirmware.ino` selects `NODE_001` by default and includes that implementation. Set the compiler definition `NODE_PROFILE_HEADER` to `"../node_002/node_config.h"` or `"../node_003/node_config.h"` for another deployment.

Each profile has a C/C++ header for compilation and JSON for provisioning/audit. Locations are explicitly static demonstration configuration, not GPS measurements. Read `common/README.md` before replacing endpoint or key placeholders.
