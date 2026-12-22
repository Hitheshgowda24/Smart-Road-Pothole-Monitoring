# Architecture and Behavior Diagrams

These diagrams describe the implemented system. External services such as NTP, OpenStreetMap tiles, an HTTPS tunnel, PostgreSQL, and RDD2022 model training are configurable rather than bundled.

## 1. System architecture

```mermaid
flowchart LR
  subgraph Edge[Independent ESP32 monitoring nodes]
    N1[NODE_001 normal profile]
    N2[NODE_002 pothole profile]
    N3[NODE_003 crack profile]
    Sensors[MPU6050 + HC-SR04 + controls]
    Local[OLED + LEDs + buzzer]
    Sensors --> N1
    Sensors --> N2
    Sensors --> N3
    N1 --> Local
    N2 --> Local
    N3 --> Local
  end
  subgraph Cloud[Cloud-capable application]
    API[FastAPI REST and device ingestion]
    Auth[JWT users + hashed device keys]
    DB[(SQLite or PostgreSQL)]
    AI[Ultralytics adapter + fusion + severity]
    ML[Rule baseline + RandomForest]
    Reports[CSV + PDF]
    API --> Auth
    API --> DB
    API --> AI
    API --> ML
    DB --> Reports
  end
  UI[React dashboard]
  N1 -->|HTTP JSON + X-API-Key| API
  N2 -->|HTTP JSON + X-API-Key| API
  N3 -->|HTTP JSON + X-API-Key| API
  UI -->|JWT REST requests and image uploads| API
  API --> UI
```

## 2. Data-flow diagram

```mermaid
flowchart TB
  IMU[MPU6050 XYZ acceleration and gyro] --> E1((Edge acquisition))
  SONAR[HC-SR04 distance] --> E1
  CTRL[Explicit simulation controls] --> E2((Local anomaly calculation))
  E1 --> E2
  PROFILE[(Node identity, segment, static coordinates)] --> E3((Timestamp and serialize))
  E2 --> E3
  E3 -->|Authenticated idempotent telemetry| P1((Validate and persist))
  CAMERA[User image upload] --> P2((Actual-model inference))
  P1 --> STORE[(Relational database)]
  P2 --> STORE
  STORE --> P3((Fusion, severity, deterioration analytics))
  P3 --> P4((Maintenance prediction))
  P4 --> DASH[Dashboard, map, alerts, reports]
  DASH --> WORK[(Maintenance request)]
  WORK --> REPAIR((Before/after repair verification))
  STORE --> REPAIR
  REPAIR --> DASH
```

## 3. Use-case diagram

```mermaid
flowchart LR
  Device([ESP32 node])
  Admin([Administrator])
  Maintainer([Maintenance user])
  Researcher([Researcher])
  Device --- A((Send telemetry and heartbeat))
  Device --- B((Show local condition and communication alarm))
  Admin --- C((Register segments and devices))
  Admin --- D((Manage authorized users))
  Admin --- E((View all monitoring and analytics))
  Maintainer --- F((Upload and inspect road image))
  Maintainer --- G((Acknowledge alert))
  Maintainer --- H((Create and update maintenance request))
  Maintainer --- I((Verify repair from before/after evidence))
  Researcher --- J((Train and evaluate RDD model))
  Researcher --- K((Compare vision, sensor, and fused scores))
  Researcher --- L((Export CSV/PDF evidence))
```

## 4. Telemetry activity diagram

```mermaid
flowchart TD
  Start([Power on]) --> Init[Initialize GPIO, I2C, display, MPU6050]
  Init --> Cal{MPU ready?}
  Cal -->|yes| Baseline[Collect stationary baseline]
  Cal -->|no| Fault[Red local fault]
  Baseline --> Connect[Connect Wokwi-GUEST and NTP]
  Fault --> Connect
  Connect --> Loop[Service button and Wi-Fi backoff]
  Loop --> Sample{250 ms sample due?}
  Sample -->|yes| Read[Read raw sensors and controls]
  Read --> Score[Calculate sensor and anomaly scores]
  Score --> Local[Update OLED, LEDs, buzzer]
  Sample -->|no| Due
  Local --> Due{5 s telemetry due?}
  Due -->|no| Loop
  Due -->|yes| Ready{Wi-Fi, NTP, and valid sensor values?}
  Ready -->|no| Failure[Increment failure count; continue local monitoring]
  Ready -->|yes| Post[POST contract with X-API-Key]
  Post --> Result{HTTP 2xx?}
  Result -->|yes| Clear[Clear communication failures]
  Result -->|no| Failure
  Clear --> Loop
  Failure --> Loop
```

## 5. Detection, maintenance, and repair sequence

```mermaid
sequenceDiagram
  actor User
  participant UI as React dashboard
  participant API as FastAPI
  participant Vision as Ultralytics RDD adapter
  participant Fusion as Fusion/severity service
  participant DB as SQL database
  User->>UI: Sign in
  UI->>API: OAuth2 password request
  API-->>UI: JWT
  User->>UI: Upload before-repair image + segment
  UI->>API: Multipart image
  API->>Vision: Infer with configured D00/D10/D20/D40 weights
  alt compatible model available
    Vision-->>API: Real boxes and confidences
    API->>Fusion: Vision + latest sensor evidence + repeats
    Fusion-->>API: Component and fused scores + severity
    API->>DB: Store image and detections
  else model unavailable
    Vision-->>API: model_unavailable
    API->>DB: Store image status; no fake detections
  end
  API-->>UI: Image ID, status, detections
  User->>UI: Create maintenance request
  UI->>API: Request linked to prediction
  API->>DB: Persist workflow
  User->>UI: Upload post-repair image
  User->>UI: Submit request ID + both image IDs
  UI->>API: Create repair verification
  API->>DB: Read persisted real detections
  API-->>UI: Verified / partial / damage remains / manual inspection
```

## 6. Database ER diagram

```mermaid
erDiagram
  USER ||--o{ IMAGE_ASSET : uploads
  USER ||--o{ MAINTENANCE_REQUEST : creates
  USER ||--o{ REPAIR_VERIFICATION : verifies
  USER ||--o{ ALERT : acknowledges
  USER ||--o{ ACTIVITY_LOG : performs
  ROAD_SEGMENT ||--o{ DEVICE : contains
  ROAD_SEGMENT ||--o{ TELEMETRY : locates
  ROAD_SEGMENT ||--o{ IMAGE_ASSET : locates
  ROAD_SEGMENT ||--o{ DETECTION : locates
  ROAD_SEGMENT ||--o{ MAINTENANCE_PREDICTION : receives
  ROAD_SEGMENT ||--o{ MAINTENANCE_REQUEST : receives
  DEVICE ||--o{ TELEMETRY : emits
  DEVICE ||--o{ ALERT : raises
  DEVICE ||--o{ ACTIVITY_LOG : performs
  IMAGE_ASSET ||--o{ DETECTION : contains
  MAINTENANCE_PREDICTION o|--o{ MAINTENANCE_REQUEST : supports
  MAINTENANCE_REQUEST ||--o{ REPAIR_VERIFICATION : checked_by
  IMAGE_ASSET o|--o{ REPAIR_VERIFICATION : before_image
  IMAGE_ASSET o|--o{ REPAIR_VERIFICATION : after_image

  USER {
    int id PK
    string username UK
    string password_hash
    string role
    boolean is_active
  }
  ROAD_SEGMENT {
    int id PK
    string name UK
    float start_latitude
    float start_longitude
    float end_latitude
    float end_longitude
    string status
  }
  DEVICE {
    int id PK
    string device_uid UK
    int segment_id FK
    string api_key_hash
    string state
    datetime last_seen_at
  }
  TELEMETRY {
    int id PK
    int device_id FK
    int segment_id FK
    string idempotency_key UK_per_device
    datetime observed_at
    float acceleration_xyz_g
    float gyro_xyz_dps
    float speed_kph
    float local_anomaly_score
    boolean simulated
  }
  IMAGE_ASSET {
    int id PK
    int uploader_id FK
    int segment_id FK
    string original_path
    string annotated_path
    string sha256
    string status
    json model_metadata
  }
  DETECTION {
    int id PK
    int image_id FK
    int segment_id FK
    string class_code
    float confidence
    float vision_score
    float sensor_score
    float fused_score
    string severity
    boolean is_real_model_output
  }
  MAINTENANCE_PREDICTION {
    int id PK
    int segment_id FK
    string method
    float risk_score
    string risk_level
    string model_version
    json input_features
    boolean simulated
  }
  MAINTENANCE_REQUEST {
    int id PK
    int segment_id FK
    int prediction_id FK
    int created_by_id FK
    string priority
    string status
  }
  REPAIR_VERIFICATION {
    int id PK
    int maintenance_request_id FK
    int before_image_id FK
    int after_image_id FK
    string status
    json comparison
  }
  ALERT {
    int id PK
    int segment_id FK
    int device_id FK
    string alert_type
    string severity
    string status
  }
  ACTIVITY_LOG {
    int id PK
    int actor_user_id FK
    int actor_device_id FK
    string action
    string entity_type
    string entity_id
  }
```
