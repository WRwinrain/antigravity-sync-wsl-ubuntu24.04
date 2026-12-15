# `data_collector/` 통합 데이터 수집·캘리브레이션 웹 애플리케이션 설계서

> [!IMPORTANT]
> 본 설계는 **1단계 단독 실행(`data_collector/` 폴더만 복사해도 라즈베리파이 5 / Python 3.10 환경에서 독립 실행)**을 목표로 하되, 테스트 완료 후 최소한의 파일 이동·import 변경만으로 **`MDV/hardware/` 분리(추후 실시간 추론 공용)** 및 **`dataset_manager/` 정식 통합**이 가능하도록 경계를 명확히 설계했습니다.

---

## 1. 시스템 목표 및 검증된 하드웨어 전제

1단계 하드웨어 테스트(`test/data_collection/`)에서 실제 라즈베리파이 5(ARM64, **Python 3.10.22**)로 검증 완료된 드라이버 스택을 그대로 표준화합니다.

| 항목 | 확정 사양 / 드라이버 | 검증 결과 |
| :--- | :--- | :--- |
| **기준 런타임** | Raspberry Pi 5 (ARM64), **Python 3.10** | 3개 장치 모두 오류/경고 0건 동작 |
| **산업용 카메라** | Hikrobot `MV-CA050-12GC` (2448×2048 Color GigE) | `harvesters 1.4.2` 순정(우회 패치 불필요), `MvProducerGEV.cti`, `BayerRG8`, **19.3 FPS**, `.bmp` 무손실 사진 + `.mp4` 비동기 녹화(드롭 0) |
| **1D ToF 센서** | `VL53L1X` (`0x29`) | `sparkfun-qwiic-vl53l1x`, 10.6 Hz, 핫플러그 복구, `MDV.sensors` 호환 `.txt` |
| **8×8 Zone ToF** | `VL53L5CX` (`0x29`) | `sparkfun-qwiic-vl53l5cx` (**`× 0.25` 보정 필수**), 4초 초기화, 16.1 Hz, 30cm 실측 일치 |
| **센서 버스 탐색** | **자동 인식 우선 → 실패/미탐색 시 수동 버스 입력 폴백** | 핫플러그 분리/재연결 시 자동 복구 유지 |

---

## 2. 전체 아키텍처

```mermaid
flowchart LR
    subgraph Browser["Web UI (FastAPI Static / Tailwind + Vanilla JS)"]
        M1["모드 A: 데이터셋 관리<br/>(dataset_manager v3.5 전체 기능)"]
        M2["모드 B: 실시간 수집 & 정합<br/>(카메라/센서 제어 · 라이브 정합 · 촬영)"]
        M3["실시간 캘리브레이션 촬영<br/>(라이브 체커보드 코너 + 커버리지)"]
    end

    subgraph FastAPI["data_collector/ FastAPI Server (app.py)"]
        R_EXIST["기존 4개 라우터 (100% 유지)<br/>scenarios · calibration · sensor_calibration · images"]
        R_NEW["신규 3개 라우터<br/>hardware_camera · hardware_sensors · collector"]
        WS["WebSocket /ws/hw/live<br/>(센서 히트맵 · 정합 지표 · 장치 상태 10~15Hz)"]
        MJPEG["MJPEG /api/hw/camera/stream<br/>(실시간 영상 + 정합 오버레이 / 체커보드 가이드)"]
    end

    subgraph Services["Services & Compat Layer"]
        SVC_DM["기존 서비스 (storage · image · calibration · sensor)"]
        SVC_OV["live_overlay_service.py<br/>(remap 왜곡보정 캐시 + MDV/sensors 투영)"]
        COMPAT["compat/mdv_bridge.py<br/>(MDV 존재 시 직접 import, 단독 실행 시 내장 폴백)"]
    end

    subgraph Hardware["data_collector/hardware/ (추후 MDV/hardware/로 승격)"]
        CAM["HikrobotCameraManager<br/>(Harvesters · AsyncVideoRecorder)"]
        HUB["ToFSensorHub<br/>(자동스캔 + 수동버스 폴백 · 핫플러그)"]
        SYNC["SyncCaptureEngine<br/>(카메라+다중센서 동시 스냅샷 · Δt 스큐)"]
    end

    Browser <-->|REST API| R_EXIST
    Browser <-->|REST API| R_NEW
    Browser <-->|WebSocket| WS
    Browser <---|MJPEG| MJPEG

    R_EXIST --> SVC_DM
    R_NEW --> SVC_DM
    R_NEW --> Hardware
    MJPEG --> CAM
    MJPEG --> HUB
    MJPEG --> SVC_OV
    WS --> HUB
    WS --> CAM
    SYNC --> CAM
    SYNC --> HUB
    SVC_OV --> COMPAT
    SVC_DM --> COMPAT
```

---

## 3. 폴더 및 모듈 구조

`dataset_manager/`의 기존 모듈 구조를 그대로 승계하면서, **하드웨어 계층(`hardware/`)**과 **신규 라우터/프론트엔드 모듈**만 cleanly 추가합니다.

```text
data_collector/
├── app.py                          # FastAPI 엔트리포인트 (CLI: --host, --port, --mock, --root-dir)
├── requirements.txt                # RPi Python 3.10 통합 의존성 (FastAPI, uvicorn, websockets, harvesters, qwiic 등)
├── README.md                       # 단독 실행 및 라즈베리파이 배포 가이드
│
├── compat/                         # 단독 실행 보장 브리지 (프로젝트 통합 시 1줄 import로 대체)
│   ├── __init__.py
│   ├── mdv_bridge.py               # MDV.io / MDV.sensors 우선 import -> 미존재 시 아래 내장 사본 자동 로드
│   ├── default_params/             # test/sensor_calibration/test_input/ 1D·8x8 기본 파라미터 JSON 사본
│   └── vendored_mdv/               # 단독 복사 배포 시 사용할 MDV/sensors & io 경량 미러
│
├── hardware/                       # ★ 추후 그대로 MDV/hardware/로 이동 (FastAPI 비의존 순수 파이썬)
│   ├── __init__.py
│   ├── types.py                    # CameraFrame, SensorReading, DeviceStatus, SyncCaptureBundle
│   ├── camera_driver.py            # HikrobotCameraManager (Harvesters 1.4+ 순정, CTI 설정, 노출/포맷, 녹화, Mock)
│   ├── i2c_scanner.py              # /dev/i2c-* 탐색, 0x29 응답 스캔, VL53L1X/VL53L5CX 자동 판별 프로브
│   ├── tof_1d_driver.py            # VL53L1XWorker (sparkfun-qwiic-vl53l1x, 핫플러그 자동 재연결, Mock)
│   ├── tof_8x8_driver.py           # VL53L5CXWorker (sparkfun-qwiic-vl53l5cx, ×0.25 보정, 핫플러그, Mock)
│   ├── sensor_hub.py               # ToFSensorHub (자동인식 우선 + 수동버스 폴백 + 다중센서 동시 폴링 + TXT 직렬화)
│   └── sync_capture.py             # SyncCaptureEngine (카메라+선택/전체 센서 동시 캡처 및 타임스탬프 스큐 계산)
│
├── schemas/
│   ├── models.py                   # 기존 dataset_manager 스키마 전체
│   └── collector_models.py         # 카메라/센서 연결, 실시간 정합 설정, 동기화 촬영 요청/응답 스키마
│
├── services/
│   ├── storage_service.py          # 기존 유지 (원자적 JSON 쓰기/잠금)
│   ├── image_service.py            # 기존 유지 (EXIF, raw_backup, undistort)
│   ├── calibration_service.py      # 기존 유지 (체커보드 그룹, 병렬 K/D) + 단일 프레임 실시간 코너/커버리지 헬퍼 추가
│   ├── sensor_service.py           # 기존 유지 (시나리오·이미지 다중 센서 슬롯 정규화/동기화)
│   └── live_overlay_service.py     # 신규: 실시간 MJPEG용 고속 undistort 맵 캐시 + MDV/sensors 투영 오버레이 렌더러
│
├── routers/
│   ├── scenarios.py                # 기존 100% 유지
│   ├── calibration.py              # 기존 100% 유지
│   ├── sensor_calibration.py       # 기존 100% 유지
│   ├── images.py                   # 기존 100% 유지
│   ├── hardware_camera.py          # 신규: 카메라 스캔/연결/해제/파라미터/녹화/MJPEG 스트림
│   ├── hardware_sensors.py         # 신규: 센서 자동연결/수동버스연결/슬롯바인딩/WebSocket 실시간 상태
│   └── collector.py                # 신규: 데이터셋 동기화 촬영, 캘리브레이션 라이브 촬영, 기본 파라미터 로드, 정합 설정
│
└── static/
    ├── index.html                  # dataset_manager UI 기반 + [실시간 수집] 워크스페이스 & 상단 HW 상태바 추가
    ├── css/style.css
    └── js/
        ├── state.js, api.js, i18n.js, explorer.js, canvas.js, measurements.js, calibration.js, sensor_calibration.js, main.js
        ├── hw_control.js           # 신규: 카메라 CTI/연결/노출/녹화 & 센서 자동/수동 버스 연결 UI
        ├── live_collector.js       # 신규: 실시간 정합 뷰어, 1D/8x8 캔버스 위젯, WebSocket 수신, 동기화 촬영
        └── live_calib.js           # 신규: 실시간 체커보드 코너 검출 & 커버리지 가이드 촬영 UI
```

---

## 4. 핵심 기능별 상세 설계

### 4.1 기존 `dataset_manager` 기능 100% 계승
- 좌측 탐색기(시나리오 목록 · Level 2 드릴다운 · 검색 · 다중 선택 삭제 · 복제/스케일 · 파일 드롭 업로드) 그대로 유지.
- **측정 GT & 개별 이미지 패널**(10× 돋보기 픽킹, 0.1px 미세이동, 왜곡보정/무손실 원본 복원, 블렌드 비교, 센서 파일 업로드/수동 입력/정적 오버레이) 그대로 유지.
- **카메라 캘리브레이션 패널**(다중 체커보드 그룹, 코너 프리뷰, 병렬 K/D 계산, 시나리오 간 복사/링크) 그대로 유지 + **라이브 촬영 버튼** 통합.
- **센서 캘리브레이션 패널**(다중 센서 슬롯, 내부 파라미터 계산/수동 테이블 편집, 외부 파라미터, 일괄 적용) 그대로 유지 + **물리 I2C 버스 바인딩 & 실시간 정합 연동** 추가.

### 4.2 센서 자동 인식 + 수동 버스 폴백 (`ToFSensorHub`)
이전에 요청하신 **자동 인식 우선 → 실패 시 수동 입력 폴백** 흐름을 API와 UI에 명확히 반영합니다.

```mermaid
flowchart TD
    A["[센서 자동 탐색] 클릭"] --> B["/dev/i2c-* 중 0x29 응답 버스 스캔"]
    B --> C{"0x29 응답 버스 존재?"}
    C -- "아니오" --> M["수동 연결 UI 강조<br/>(시스템 버스 목록 표시 + 버스 번호/센서 타입 직접 선택)"]
    C -- "예" --> D["각 버스별 VL53L1X / VL53L5CX 자동 판별 프로브"]
    D --> E{"자동 판별 성공?"}
    E -- "성공" --> F["해당 드라이버 워커 자동 시작<br/>(VL53L1X / VL53L5CX ×0.25)"]
    E -- "판별 실패/미확인 버스 존재" --> G["탐색된 0x29 버스 번호 표시 +<br/>수동 버스/센서 타입 지정 모달(패널) 안내"]
    F --> H["시나리오 센서 슬롯과 sensor_type 기준 자동 바인딩<br/>(다중 동종 센서 시 드롭다운 변경 가능)"]
    G --> H
```

- **핫플러그 복구**: 워커 스레드가 I2C `OSError` / 연속 타임아웃 감지 시 크래시 없이 `DISCONNECTED` 상태로 전환하고, 주기적으로 재초기화하여 물리 재연결 시 자동 복구합니다.
- **8×8 스케일 보정**: `sparkfun-qwiic-vl53l5cx`의 `distance_scale = 0.25`를 기본값으로 적용하되 UI 고급 옵션에서 조정 가능하도록 둡니다.

### 4.3 실시간 카메라 + 센서 정합 모니터링 (`live_overlay_service.py`)
사용자가 **센서 내부 캘리브레이션 + 외부 캘리브레이션** 입력을 완료하면(또는 기본 샘플을 불러오면), 실시간 카메라 영상 위에 센서의 투영 영역과 실시간 거리값을 겹쳐서 모니터링할 수 있습니다.

1. **파라미터 바인딩 규칙**
   - **카메라 내부 파라미터 (`K`, `dist`)**:
     - 기본값은 **비워둠(왜곡 보정 OFF)**.
     - 현재 선택 시나리오에 `calibrated_intrinsics` / `distortion`이 있으면 자동 연동되며, UI에서 직접 입력·수정하거나 *"왜곡 보정 적용"* 체크박스로 ON/OFF 할 수 있습니다.
     - > [!NOTE]
       > **투영 정합과 `K` 행렬의 관계**: 렌즈 왜곡 보정(`dist`)은 OFF 상태로 둘 수 있지만, 3D 센서 점 → 2D 이미지 픽셀 투영 자체에는 `K`(`fx, fy, cx, cy`)가 수학적으로 필요합니다. 따라서 시나리오 `K`와 사용자 입력 `K`가 모두 비어 있을 때는:
       > - 왜곡 보정은 OFF 유지, 센서 1D/8×8 히트맵 위젯은 실시간 표시
       > - 라이브 정합 오버레이 영역에는 *"투영 정합을 위해 카메라 K 입력(또는 시나리오 캘리브레이션 완료 / MV-CA050-12GC 기본 K 불러오기)"* 버튼과 안내를 표시해 임의의 잘못된 `K`로 조용히 왜곡 표시되는 것을 방지합니다.
   - **센서 내부·외부 파라미터**:
     - **자동 연동**: 시나리오의 센서 캘리브레이션 탭에서 내부 파라미터 + 외부 파라미터가 저장(`intrinsics != None && extrinsics_saved == True`)되면 실시간 수집 화면에서 즉시 **[🎯 실시간 정합 오버레이]** 토글이 활성화됩니다.
     - **기본값 불러오기**: `test/sensor_calibration/test_input/01_1DToF_sample` 및 `02_8x8ToF_sample`의 검증된 센서 내부·외부 파라미터를 1클릭으로 불러오거나, 수집 화면 우측 드로어에서 `dx/dy/dz/pitch/yaw/roll`을 미세 조정하면서 라이브 화면으로 정합 결과를 즉시 확인할 수 있습니다.

2. **라즈베리파이 5 실시간 성능 최적화 (목표: 12~15 FPS)**
   - **프리뷰 경로 (MJPEG 스트림, 기본 폭 `1224px` 또는 `960px`)**:
     - `K`/`dist`/프리뷰 해상도가 바뀔 때만 `cv2.initUndistortRectifyMap()`을 1회 계산해 캐시 → 프레임당 `cv2.remap()` ~4ms.
     - 프리뷰 스케일에 맞춘 `K_preview`로 기존 `MDV/sensors`의 `handler.project_to_image()`를 그대로 호출(NumPy 연산 <1ms)하여 **정적 `dataset_manager` 오버레이와 픽셀 단위 100% 일치**하는 실시간 투영을 렌더링.
     - **다중 센서 동시 표시**: 1D(원형 풋프린트 + 거리 `m`)와 8×8(격자 히트맵 + 유효 존 거리)을 단일 선택 또는 **전체 센서 동시(`__all__`)** 모드로 색상 구분해 오버레이.
   - **원본 저장 경로 (Capture)**:
     - 프리뷰 리사이즈와 무관하게 항상 **원본 `2448×2048` 프레임**을 저장합니다.

### 4.4 두 가지 실시간 촬영 워크플로우

#### A. 카메라 캘리브레이션 이미지 촬영 (`POST /api/collector/capture-calibration`)
- 카메라 캘리브레이션 패널 또는 실시간 수집 탭에서 **[📐 체커보드 촬영 모드]** 활성화:
  - 라이브 MJPEG 영상 위에 실시간 체커보드 코너 검출 결과(검출 시 초록 코너선 + *"검출됨"*, 미검출 시 *"패턴 대기"*)를 오버레이(CPU 절약을 위해 3~4 FPS 주기로 저해상도 코너 프리뷰 체크).
  - 촬영 버튼(또는 `Space`) 클릭 시 원본 해상도 이미지를 활성 캘리브레이션 그룹 폴더(`calibration/` 또는 `calibration/groups/{gid}/`)에 `NNN. Image_YYYYMMDDHHMMSSmmm.bmp` 형식으로 저장.
  - 저장 후 즉시 기존 `calibration_service`로 코너 검증 결과를 반환해, 촬영이 끝나는 즉시 기존 **[캘리브레이션 계산]** 버튼으로 `K`, `dist`를 산출하고 곧바로 실시간 정합에 반영할 수 있습니다.

#### B. 데이터셋 동기화 수집 (`POST /api/collector/capture-dataset`)
- 대상 시나리오 선택 + 저장할 센서 체크박스 선택(**단일 센서 선택** 또는 **연결된 전체 센서 동시 저장**).
- 촬영 버튼(또는 `Space`) 클릭 시 `SyncCaptureEngine`이 동작:
  1. 최신 `CameraFrame`(원본 `2448×2048`)과 선택된 각 센서의 최신 `SensorReading`을 락으로 동시 스냅샷하고, 카메라-센서 간 시간차 `Δt_ms = |t_cam - t_sensor| * 1000`을 기록(예: 150ms 초과 시 경고 표시).
  2. `dataset_manager` 표준 폴더 구조(`{root_dir}/{scenario}/{NNN}. Image_{ts}/`)에 저장:
     - `{base}.bmp` (원본 이미지; 시나리오 설정 + 왜곡보정 적용 옵션 ON 시 보정본 저장)
     - `{base}.raw_backup` (무손실 원본 백업 — 기존 복원/재보정 기능 100% 호환)
     - `{base}.json` (`dataset_manager` v3.0 표준 스키마: `camera_intrinsics`, `sensors[slot_id].sensor_data`, `capture_sync_meta`)
     - *(선택 옵션)* `{base}_{slot_id}.txt` (`MDV/sensors` 표준 텍스트 파일 동시 보관)
  3. 저장 즉시 좌측 탐색기 이미지 목록이 갱신되어 클릭 한 번으로 GT 측정·정합 검수가 가능합니다.

---

## 5. 신규 API 엔드포인트 요약

| 그룹 | 메서드 & 경로 | 역할 |
| :--- | :--- | :--- |
| **카메라** | `GET /api/hw/camera/status` | 카메라 상태, CTI 경로, 모델/SN, FPS, 녹화 상태, 노출값 |
| | `POST /api/hw/camera/scan` | 지정 CTI 경로의 연결된 GenTL 카메라 목록 조회 |
| | `POST /api/hw/camera/connect` | CTI 저장 + 선택 장치 연결 (`device_index`, `pixel_format`, `mock`) |
| | `POST /api/hw/camera/disconnect` | 스트리밍 중지 및 장치 해제 |
| | `POST /api/hw/camera/params` | `exposure_us`, `exposure_auto`, `pixel_format`, `swap_rb` 변경 |
| | `POST /api/hw/camera/record/start` / `stop` | 비동기 `.mp4`/`.avi` 동영상 녹화 시작/중지 |
| | `GET /api/hw/camera/stream` | MJPEG 실시간 스트림 (오버레이/왜곡보정/체커보드 가이드 파라미터 지원) |
| **센서** | `GET /api/hw/sensors/status` | `/dev/i2c-*` 목록, `0x29` 응답 버스, 연결된 워커 상태/바인딩 정보 |
| | `POST /api/hw/sensors/auto-connect` | **자동 인식 우선 연결** (실패/미식별 시 `needs_manual_selection` + 탐색 버스 반환) |
| | `POST /api/hw/sensors/manual-connect` | 수동 버스 번호 + `sensor_type`(`tof_1d`/`tof_zone`) + `distance_scale` 연결 |
| | `POST /api/hw/sensors/disconnect` | 특정 버스 또는 전체 센서 해제 |
| | `POST /api/hw/sensors/bind-slot` | 물리 I2C 버스 ↔ 시나리오 센서 슬롯(`slot_id`) 매핑 |
| | `WS /ws/hw/live` | 실시간 센서 1D/8×8 데이터, 정합 지표, 카메라/녹화 상태 푸시 (10~15Hz) |
| **수집** | `POST /api/collector/live-overlay-config` | 실시간 정합 표시 ON/OFF, 대상 슬롯(`__all__` 또는 개별), K/dist/센서 파라미터 오버라이드 |
| | `GET /api/collector/default-params` | `test_input` 기반 1D/8×8 기본 파라미터(및 선택적 참고 K) 반환 |
| | `POST /api/collector/capture-calibration` | 라이브 카메라 → 시나리오 `calibration/` 그룹에 저장 + 코너 검출 요약 반환 |
| | `POST /api/collector/capture-dataset` | 카메라 + 선택/전체 센서 동시 캡처 → 시나리오 데이터셋 표준 구조로 저장 |
| | `POST /api/collector/export-sensor-txt` | 실시간 센서 프레임 단독 `.txt` 저장 |

---

## 6. UI 레이아웃 설계

기존 `dataset_manager`의 3분할(좌측 탐색기 · 중앙 뷰어 · 우측 패널) 디자인 언어(Tailwind Dark 테마)를 그대로 유지하면서 상단 헤더에 **2개 모드 스위치 + 실시간 HW 상태바**를 추가합니다.

1. **상단 헤더 확장**
   - `[📂 데이터셋 관리]` ↔ `[🎥 실시간 수집]` 모드 전환 탭
   - 실시간 HW 상태 칩: `📷 MV-CA050-12GC (19.3 FPS)` · `📡 ToF 2대 (1D:i2c-1, 8x8:i2c-2)` · `● REC 00:12`
2. **`[🎥 실시간 수집]` 모드 화면 구성**
   - **좌측 패널 (기존 탐색기 유지)**: 현재 수집 대상 시나리오 선택 및 방금 촬영된 이미지 실시간 누적 확인.
   - **중앙 워크스페이스**:
     - 상단 툴바: 촬영 목적 전환(`데이터셋 수집` / `체커보드 캘리브레이션`), `[🎯 정합 오버레이 ON/OFF]`, `[왜곡 보정 ON/OFF]`, 표시 슬롯 선택(`전체` / 개별 센서), `[📸 촬영 (Space)]`, `[⏺ 녹화]`.
     - 메인 뷰어: 라이브 MJPEG 카메라 영상(정합 오버레이 또는 체커보드 코너 가이드 포함).
     - 하단 실시간 센서 스트립: 연결된 각 센서의 **1D 컬러 네모 카드 / 8×8 컬러 격자 히트맵** + 거리 통계 + 정합 지표(`in_bounds`, `valid_ratio`, `Δt ms`) 실시간 표시.
   - **우측 제어 패널 (3개 서브탭)**:
     - **① 장치 연결**: 카메라 CTI 경로·장치 스캔·선택 연결·노출/포맷 제어 + 센서 **[자동 탐색 연결]** 및 미인식 시 **수동 버스/타입 선택** 폼 + 시나리오 슬롯 바인딩.
     - **② 정합 파라미터**: 카메라 K/D(기본 빈값, 시나리오 불러오기/직접 입력), 센서 내부·외부 파라미터(시나리오 연동 / `test_input` 기본값 로드 / 직접 미세조정 후 시나리오에 저장).
     - **③ 촬영 설정**: 저장 시나리오, 동시 저장할 센서 체크박스(개별/전체), 사진 포맷(`bmp`/`png`/`jpg`), `.txt` 동시 백업 여부, 동영상 녹화 배율.

---

## 7. 추후 정식 프로젝트 통합 로드맵

`data_collector/` 단독 테스트가 끝나면 아래 3단계로 최소한의 복사만 거쳐 프로젝트에 통합할 수 있습니다.

1. `data_collector/hardware/` → `MDV/hardware/`로 그대로 이동 (실시간 추론 모듈과 공용 드라이버로 활용).
2. `data_collector/compat/mdv_bridge.py`의 import를 `from MDV.sensors ...` / `from MDV.hardware ...`로 직결하고 `vendored_mdv/` 제거.
3. `data_collector/routers/{hardware_camera,hardware_sensors,collector}.py`, `services/live_overlay_service.py`, `static/js/{hw_control,live_collector,live_calib}.js`를 `dataset_manager/`에 병합.

---

## 8. 구현 전 확인이 필요한 설계 결정 사항

구현에 들어가기 전에 아래 3가지만 방향을 확정해 주시면 바로 착수하겠습니다.

1. **카메라 내부 파라미터(`K`)가 비어 있을 때의 실시간 정합 동작**:
   - 왜곡 보정은 기본 OFF로 두고, 시나리오에 `K`가 없는 상태에서는 ① *"K 미입력(히트맵만 표시)"*으로 대기하다가 사용자가 `K`를 직접 입력하거나 **1클릭으로 MV-CA050-12GC 참고 `K`를 불러오면** 정합 오버레이가 켜지게 하는 방식이 괜찮으실까요?
2. **데이터셋 촬영 시 센서 `.txt` 파일 병행 저장 여부**:
   - `dataset_manager` 표준에 따라 `{img_id}.json` 내부(`sensors[slot_id].sensor_data`)에 자동 저장하는 것은 기본으로 하되, 같은 이미지 폴더 안에 원본 `.txt` 파일도 **기본으로 함께 저장**할까요, 아니면 **체크박스 선택 옵션(기본 OFF)**으로 둘까요?
3. **기존 `test/data_collection/test_camera.py` 정리**:
   - `data_collector/` 구현과 별개로, 검증이 끝난 `test_camera_nopatch.py`를 `test_camera.py`로 승격(우회 패치 파일 정리)해 둘까요, 아니면 테스트 폴더는 지금 상태 그대로 둘까요?
