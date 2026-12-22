#pragma once

// Copy one firmware/node_00x/node_config.h file beside SmartRoadFirmware.ino
// and rename it node_config.h before compiling outside Wokwi.
#define NODE_ID "NODE_001"
#define NODE_NAME "North Corridor Node"
#define ROAD_SEGMENT_ID "SEGMENT_001"
#define LATITUDE 12.971599
#define LONGITUDE 77.594566
#define GPS_SOURCE "static_configuration"
#define NOMINAL_DISTANCE_CM 100.0f

#define WIFI_SSID "Wokwi-GUEST"
#define WIFI_PASSWORD ""
#define API_URL "https://YOUR-PUBLIC-ENDPOINT.example/api/v1/telemetry"
#define DEVICE_API_KEY "replace-with-node-specific-key"
