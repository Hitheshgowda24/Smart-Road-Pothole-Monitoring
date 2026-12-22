// Shared build entry point. Override NODE_PROFILE_HEADER at compile time to select
// ../node_002/node_config.h or ../node_003/node_config.h.
#ifndef NODE_PROFILE_HEADER
#define NODE_PROFILE_HEADER "../node_001/node_config.h"
#endif
#include NODE_PROFILE_HEADER

// Adapt profile field names to the self-contained Wokwi implementation.
#define NODE_LATITUDE LATITUDE
#define NODE_LONGITUDE LONGITUDE
#define EXTERNAL_NODE_PROFILE
#include "../../wokwi/sketch.ino"
