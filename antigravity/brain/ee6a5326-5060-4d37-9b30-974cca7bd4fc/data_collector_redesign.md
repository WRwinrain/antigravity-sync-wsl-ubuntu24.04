# MDV Data Collector 개선 및 Dataset Manager 통합/분리 재구현 설계서

> **작성 기준**: 현재 `dataset_manager/` (v3.5) 및 `data_collector/` (v4.0) 코드베이스 정밀 분석 기반  
> **목적**: 구현 착수 전 아키텍처·화면 흐름·API·데이터 스키마 설계안 확립 및 핵심 논의사항 정리

---

## 1. 현황(As-Is) 진단 및 개선 방향

현재 코드베이스 비교(`dataset_manager/` vs `data_collector/`) 결과 확인된 구조적 문제와 개선 포인트는 다음과 같습니다.

| 항목 | 현재 상태 (As-Is) | 개선 목표 (To-Be) |
|---|---|---|
| **코드 중복** | `data_collector/`가 `dataset_manager/`의 라우터·서비스·스키마·정적 파일을 통째로 복제(3개 파일의 import 1줄 + HTML/JS 일부만 상이) | 단일 코어 공유 구조로 이중 유지보수 제거 + **통합/분리 2가지 실행·배포 방식** 지원 |
| **진입 & 하드웨어 감지** | 별도 앱으로 실행, 물리 장치 유무와 무관하게 수집 UI 상시 노출 | 기본 `Dataset Manager` 화면 진입, 헤더 버전 옆 **Data Collector 바로가기** 조건부 노출(카메라 미인식 시 숨김·비활성) |
| **화면 구조** | 단일 `collectorWorkspaceOverlay`에 장치연결·정합·캘리브레이션·데이터셋 수집이 혼재, 좌측 탐색기가 뷰어 공간 점유 | **(1) 실시간 뷰어/Raw 저장 전용 화면**과 **(2) Dataset Manager 통합 구축 화면** 2단계로 역할 명확 분리 |
| **수집 UX** | 캘리브레이션·데이터셋 작업 중 별도 전체 화면으로 이탈해 시나리오/그룹을 다시 선택해야 함 | (2)번 화면에서 각 기능(카메라 캘리브레이션, 센서 캘리브레이션, 데이터 관리) 내부에 **인라인 통합 수집 UI** 제공 |
| **Raw 저장** | 개별 센서 `.txt`와 동영상(`.mp4`)만 분리 지원, 저장 폴더 분산 | `rawdata/<타임스탬프>/` 통합 구조 + 5종 저장(센서/이미지/동시/영상/영상+센서CSV) + 확장자 지정 |
| **센서 연동** | 시나리오 센서 슬롯 생성 시 매번 프리셋 선택 → 내부 파라미터 수동 계산 필요 | 1번 화면 연결 센서를 선택해 슬롯 생성 시 **내부 파라미터 자동 계산 + 물리 버스 바인딩**, 외부 파라미터만 입력 |
| **수집 유연성** | 카메라+센서 동시 수집만 지원 | 센서 캘리브레이션 활성 여부에 따른 UI 분기 + **2개 이상 다중 센서** + **전체 동시 / 카메라·센서별 개별 수집** 지원 |

---

## 2. 통합 방식 vs 분리 방식 2가지 아키텍처 설계

코드 중복 없이 **완전 통합 방식**과 **분리 방식**을 모두 지원하기 위해, 계층을 3개로 분리합니다.

```mermaid
flowchart TB
    subgraph Core["1. 공용 도메인 코어 (중복 0%)"]
        MDV_S["MDV/sensors & MDV/io<br/>(단독 배포 시 compat/vendored_mdv 자동 폴백)"]
        MDV_HW["MDV/hardware/ (신규 승격)<br/>• capability_detector.py<br/>• camera_driver.py / sensor_hub.py<br/>• sync_capture.py / video_sensor_recorder.py"]
    end

    subgraph DM["2. 통합 앱 — dataset_manager/ (통합 방식)"]
        DM_APP["dataset_manager/app.py<br/>• 기본: Dataset Manager 라우터/UI<br/>• 조건부: Collector 플러그인 라우터/UI 로드"]
    end

    subgraph DC["3. 분리 실행/배포 — data_collector/ (분리 방식)"]
        DC_APP["data_collector/app.py<br/>• dataset_manager 코어 재사용 또는 독립 실행<br/>• CLI 옵션(--collector-only / --mock / --port)"]
        DC_PKG["build_standalone.py<br/>• 라즈베리파이 단독 배포 번들 자동 생성<br/>  (MDV 없이 단일 폴더 실행)"]
    end

    MDV_S --> DM_APP
    MDV_HW --> DM_APP
    MDV_HW --> DC_APP
    DM_APP -. "라우터/서비스/정적자산 공유" .-> DC_APP
    DM_APP -. "번들링 소스" .-> DC_PKG
    MDV_HW -. "번들링 소스" .-> DC_PKG
```

### 두 가지 구현 방식 비교

| 구분 | 방식 A: 완전 통합 (`dataset_manager/`) | 방식 B: 분리 실행/배포 (`data_collector/`) |
|---|---|---|
| **실행 명령** | `python3 dataset_manager/app.py` | `python3 data_collector/app.py` (또는 라즈베리파이 단독 번들) |
| **기본 동작** | 항상 Dataset Manager로 접속. 하드웨어(카메라) 인식 시 상단 버전 옆 `Data Collector` 버튼 자동 활성화 | **선택지 B-1**: 통합 UI와 동일 코드를 공유하되 단독 배포(`MDV/` 비의존) 가능한 엔트리/번들 제공<br>**선택지 B-2**: 하드웨어 제어/실시간 뷰어/Raw 수집만 분리 실행하거나 원격 Agent로 동작 |
| **코드 관리** | `dataset_manager/`에 `routers/collector_*.py`, `services/collector_*.py`, `static/js/collector_*.js`를 **옵셔널 플러그인** 형태로 통합 | `dataset_manager` 코드를 복제하지 않고 import 재사용(개발 시) + 필요 시 빌드 스크립트로 단독 배포 폴더 생성 |
| **장점** | 코드 중복 0%, PC(관리 전용)와 라즈베리파이(수집+관리)에서 단일 앱 경험 | 라즈베리파이 경량 배포, `MDV` 추론 의존성 완전 격리, 수집 전용 실행 옵션 제공 가능 |

> [!TIP]
> **권장 구현 전략**:
> 1. 하드웨어 드라이버는 `MDV/hardware/`로 이동(향후 실시간 추론 파이프라인과 공용화).
> 2. 웹 백엔드·프론트엔드 코드는 `dataset_manager/` 한 곳에서만 유지보수하되, Collector 모듈을 **조건부 플러그인 구조**로 깔끔하게 분리(`routers/hardware_*.py`, `routers/collector.py`, `static/js/collector_*.js`).
> 3. `data_collector/`는 **분리 실행 엔트리포인트(`app.py` — 단독 실행·모드 지정·`compat` 브리지)** + **라즈베리파이 단독 배포 패키지 생성기(`build_standalone.py`)**로 재구성하여, 통합 방식과 분리 방식을 **코드 중복 없이** 동시에 유지합니다.

---

## 3. 하드웨어 인식 및 기능 활성화/숨김 설계

### 3.1 활성화 진리표 (사용자 확정 규칙)

| 카메라 인식 | 센서 인식 | `collector_enabled` | UI / API 동작 |
| :---: | :---: | :---: |---|
| ❌ 없음 | ❌ 없음 | **`false`** | 헤더 `Data Collector` 버튼 **숨김**, Collector API/WS 차단, 하드웨어 컨텍스트 미초기화 |
| ❌ 없음 | ✅ 있음 | **`false`** | **비허용** — 버튼 **숨김**, Collector API/WS 차단 |
| ✅ 있음 | ❌ 없음 | **`true`** | 버튼 **표시** (`camera_only` 모드), 센서 연결/저장 UI는 미감지 안내 또는 비활성 |
| ✅ 있음 | ✅ 있음 | **`true`** | 버튼 **표시** (`camera_and_sensor` 모드), 전체 기능 활성 |

### 3.2 `capability_detector.py` 다계층 인식 설계

하드웨어 환경 판별은 오탐·지연·권한 문제를 고려해 **3단계 계층**으로 나누어 점검합니다.

| 단계 | 카메라 점검 항목 | 센서 점검 항목 | 소요 시간 | 특징 / 한계 |
|---|---|---|---|---|
| **L1. 패키지·SDK** | `harvesters` import 가능 여부 + GenTL `.cti` 파일 존재 여부(`.camera_cti_config.json` → `MDV_CTI_PATH` → `FALLBACK_CTI_CANDIDATES`) | `smbus2`, `qwiic_i2c`, `qwiic_vl53l1x`, `qwiic_vl53l5cx` import 가능 여부 + `/dev/i2c-*` 존재 여부 | < 30ms | 매우 빠르고 안전. 단, SDK만 깔려 있고 카메라 미연결 PC에서도 감지될 수 있음 |
| **L2. 물리 프로브** | `Harvester` 생성 → `add_file(cti)` → `update()` → `len(device_info_list) > 0` | `/dev/i2c-*` 순회 → `0x29` ACK 확인(`check_i2c_device_present`) | 1 ~ 3s | 실제 연결 여부 정확. 단, 서버 시작 후 카메라 전원을 켜는 경우 미감지 위험 |
| **L3. 명시적 오버라이드** | `--mock`, `--collector=auto\|on\|off`, 환경변수 `MDV_COLLECTOR_MODE` | 동일 | 0ms | 개발 PC/WSL 테스트 및 현장 트러블슈팅 필수 |

### 3.3 상태 조회 API (`GET /api/system/capabilities`)

```json
{
  "collector_enabled": true,
  "capability_mode": "camera_and_sensor",
  "camera": {
    "package_ok": true,
    "cti_ok": true,
    "cti_path": "/opt/MVS/lib/aarch64/MvProducerGEV.cti",
    "detected_count": 1,
    "available": true
  },
  "sensor": {
    "package_ok": true,
    "i2c_buses": [1, 2],
    "detected_0x29_buses": [1, 2],
    "available": true
  },
  "session": {
    "camera_connected_once": false,
    "sensor_connected_once": false,
    "can_enter_dataset_mode": false
  }
}
```

- **프론트엔드 차단**: 최초 로드 시 `/api/system/capabilities` 호출 → `collector_enabled === false`이면 헤더의 `Data Collector` 버튼을 DOM에서 숨김 유지하고, WebSocket(`/ws/hw/live`) 연결 자체를 시도하지 않음.
- **백엔드 차단**: FastAPI `Depends(require_collector_enabled)` 가드를 모든 `/api/hw/*`, `/api/collector/*` 엔드포인트에 적용하고, 비활성 시 WebSocket도 즉시 `close(1008)` 처리.

---

## 4. 전체 화면 흐름 및 네비게이션 설계

```mermaid
flowchart LR
    ROOT["기본 접속 (/)<br/>기존 MDV Dataset Manager"]
    BTN{"하드웨어 인식?<br/>(카메라 필수)"}
    HIDE["Data Collector 버튼 숨김<br/>(순수 Dataset Manager 동작)"]
    SHOW["헤더 버전 옆 버튼 표시<br/>[🎥 Data Collector]"]

    DC1["Data Collector (1번 화면)<br/>실시간 뷰어 & 장치 연결 & Raw 저장"]
    GATE{"1번 화면에서<br/>최소 1회 연결 완료?"}
    LOCK["(2) 데이터셋 구축 탭 잠금<br/>(툴팁: 먼저 장치 연결 필요)"]
    DC2["Data Collector (2번 화면)<br/>데이터셋 구축 (Dataset Manager 통합)"]

    DC2_CAL["카메라 캘리브레이션<br/>(보라색 사진 촬영 전용 화면)"]
    DC2_SEN["센서 캘리브레이션<br/>(1번 연결 센서 선택 → 내부 자동구성 → 외부 입력)"]
    DC2_DATA["데이터셋 내부 데이터 관리<br/>(센서캘리 여부에 따라 사진만 / 다중센서 동시·개별 수집)"]

    ROOT --> BTN
    BTN -- "아니오" --> HIDE
    BTN -- "예" --> SHOW
    SHOW -- "클릭" --> DC1
    DC1 --> GATE
    GATE -- "미연결" --> LOCK
    GATE -- "연결 이력 있음" --> DC2
    DC2 --> DC2_CAL
    DC2 --> DC2_SEN
    DC2 --> DC2_DATA
    DC1 -. "[← Dataset Manager]" .-> ROOT
    DC2 -. "[← Dataset Manager]" .-> ROOT
```

### 상단 글로벌 헤더 구성 변화

1. **기본 화면 (`appMode = 'dataset_manager'`)**:
   - `MDV Dataset Manager` `[v3.6]` + (조건부) **`[🎥 Data Collector]`** (버전 배지 바로 우측 배치)
   - 나머지 우측 요소(데이터셋 루트 경로, 로드/새로고침, 다국어 셀렉터)는 기존과 100% 동일.
2. **Data Collector 화면 (`appMode = 'collector_viewer'` / `'collector_dataset'`)**:
   - 타이틀: `MDV Dataset Manager` **`: Data Collector`**
   - 2-화면 전환 세그먼트 탭:
     - **`(1) 📡 실시간 뷰어`** (진입 시 기본 선택)
     - **`(2) 📂 데이터셋 구축`** (연결 게이트 미충족 시 `disabled` + 잠금 아이콘 표시)
   - 실시간 상태 요약 배지: `📷 Cam`, `📡 ToF`, `● REC`
   - 복귀 버튼: **`[← Dataset Manager]`** (기본 화면으로 복귀; 하드웨어 연결은 백그라운드 유지할지 해제할지 논의 가능)

---

## 5. 화면 (1) 상세 설계 — 실시간 뷰어 & 장치 관리 & Raw Data 저장

### 5.1 레이아웃 구성
- **좌측 시나리오 탐색기 숨김**: 데이터셋과 무관한 순수 실시간 뷰어/장치관리 화면이므로 좌측 288px를 숨겨 라이브 영상 뷰포트를 최대한 넓게 확보.
- **중앙 영역**:
  - 상단 상태 스트립: 실시간 정합 상태, 왜곡 보정 토글(`왜곡 보정`), 정합 오버레이 토글(`🎯 정합 오버레이`), 센서 필터(`전체 / 개별 버스`).
  - 메인 라이브 뷰포트: MJPEG 스트림 + 셔터 플래시 + 녹화 중 `● REC 00:12` HUD.
  - 하단 실시간 ToF 센서 모니터링 스트립: 연결된 1D(컬러 박스) / 8×8(컬러 히트맵) 카드 실시간 표시.
- **우측 제어 패널 (3탭)**:
  1. **`🔌 장치 연결`**:
     - 카메라 제어: CTI 경로, 스캔, 장치 선택, PixelFormat, 연결/해제, 노출(us), R/B 반전.
     - 센서 제어: `⚡ 센서 자동 인식 연결`, 수동 버스 연결 폴백(버스 번호, 1D/8×8, 8×8 스케일, Flip X/Y), 연결된 센서 목록 및 개별/전체 해제.
     - *(제거)*: 기존 시나리오 슬롯 매핑 UI는 (2)번 화면으로 이전.
  2. **`🎯 정합 미리보기`**:
     - 카메라 K/D 입력 (직접 입력 / `MV-CA050 참고 K 로드` / `비우기(보정 OFF)`).
     - 연결된 센서별 내부/외부 파라미터 미리보기 설정 (`test_input 기본값 로드`, 버스별 `dx/dy/dz/pitch/yaw/roll` 미세 조정).
     - *(제거)*: 시나리오 K 로드 등 특정 시나리오 의존 요소 제거(또는 선택적 보조로만 검토).
  3. **`💾 Raw 데이터 저장`**:
     - **저장 루트 경로**: 기본값 `<PROJECT_ROOT>/rawdata` (표시 및 선택적 수정 가능).
     - **확장자 지정**:
       - 이미지 확장자: `.bmp` (기본) / `.png` / `.jpg` / `.tiff`
       - 동영상 확장자: `.mp4` (기본) / `.avi` / `.mkv` + 해상도 배율(`0.5×` / `0.75×` / `1.0×`)
     - **저장 대상 센서 체크박스**: 연결된 물리 센서(`bus1`, `bus2` 등) 중 저장 대상 선택(기본 전체 선택).
     - **5종 저장 버튼** (클릭 시 `<rawdata>/<YYYYMMDD_HHMMSS[_mmm]>/` 폴더 자동 생성):
       1. `📄 센서만 저장 (.txt)`
       2. `🖼️ 이미지만 저장`
       3. `📸 센서(.txt) + 이미지 동시 저장`
       4. `🎬 동영상만 저장` (시작 / ⏹ 중지 토글)
       5. `🎥 동영상 + 센서(.csv) 동시 저장` (시작 / ⏹ 중지 토글)
     - 최근 저장 결과 로그(생성된 폴더명, 파일 목록, 동기화 오차 `Δt ms`, 녹화 프레임/CSV 행 수).

### 5.2 Raw Data 저장 디렉터리 및 CSV 구조 설계

```text
<PROJECT_ROOT>/rawdata/
├── 20261216_110530/                          # (예) 센서 + 이미지 동시 저장
│   ├── Image_20261216_110530.bmp             # 지정된 이미지 확장자
│   ├── tof_1d_bus1_20261216_110530.txt       # MDV 표준 섹션형 .txt
│   ├── tof_8x8_bus2_20261216_110530.txt
│   └── capture_meta.json                     # (선택) skew_ms, resolution, pixel_format
└── 20261216_110812/                          # (예) 동영상 + 센서 동시 저장
    ├── Video_20261216_110812.mp4             # 지정된 영상 확장자
    ├── sensor_bus1_vl53l1x_1d.csv            # 1D 센서 시계열 CSV
    ├── sensor_bus2_vl53l5cx_8x8.csv          # 8x8 센서 시계열 CSV
    └── recording_meta.json                   # fps, frame_count, dropped, sensors
```

- **신규 백엔드 클래스 `SyncVideoSensorRecorder` (`video_sensor_recorder.py`)**:
  - 기존 `AsyncVideoRecorder`를 확장하여 확장자별 FourCC 매핑(`.mp4`→`mp4v`/`avc1`, `.avi`→`MJPG`/`XVID`, `.mkv`→`MJPG`/`mp4v`)과 **비동기 CSV 로거 스레드**를 결합.
  - 카메라 획득 스레드를 블로킹하지 않도록 별도 `queue.Queue`로 `(frame_idx, cam_ts_wall, cam_ts_mono, sensor_snapshots)`를 전달해 디스크에 기록.
  - CSV 컬럼 설계안(프레임 기준 동기 기록 예시):
    - 공통 헤더: `frame_idx, cam_ts_wall, cam_ts_mono, sensor_ts_wall, sensor_ts_mono, skew_ms, valid_zones`
    - 1D 센서(`1x1`): `d0_mm, st0, sig0`
    - 8×8 센서(`8x8`): `d0_mm..d63_mm, st0..st63, sig0..sig63` (row-major `r*8+c`)

---

## 6. 화면 (2) 상세 설계 — 데이터셋 구축 중심 화면 (Dataset Manager 통합)

> **전제 조건**: (1)번 화면에서 장치 연결이 최소 1회 완료되어야 진입 가능.  
> **기본 구조**: 기존 `dataset_manager`의 3분할 레이아웃(좌: 탐색기, 중: 뷰어, 우: 컨텍스트 패널)을 그대로 유지하며, **별도 창 이동 없이** 작업 맥락에 따라 중앙/우측 영역에 수집 UI가 자연스럽게 통합됩니다.

### 6.1 카메라 캘리브레이션 화면 통합 (보라색 `purple` 테마)

> 기존 `dataset_manager` 색상 체계 확인 결과:
> - **카메라 캘리브레이션**: **보라색 (`purple-*`)** ✓
> - **센서 캘리브레이션**: **청록색 (`teal-*`)**
> - **데이터셋 / GT 측정**: **파란색 (`blue-*`) / 에메랄드색 (`emerald-*`)**

- **진입 버튼**: `panelCalibration` 상단 액션 영역(및 `🖼️ 그룹 & 이미지` 탭)에 보라색 버튼 **`📸 캘리브레이션 사진 촬영`** 추가 (다른 시나리오 링크 참조 중일 때는 읽기 전용 정책에 따라 숨김).
- **전용 사진 촬영 화면 (`calibCaptureWorkspace`)**:
  - **사진 촬영 모드만 지원** (동영상 녹화·센서 모니터링 UI 완전 배제).
  - **색상 통일**: `border-purple-500/70`, `bg-purple-950/80`, 버튼 `bg-purple-600 hover:bg-purple-500`, 코너 검출 배지 `purple`/`emerald`.
  - **자동 연동**: 현재 선택된 시나리오(`state.currentScenario`)와 활성 그룹(`state.currentCalibGroupId`)의 체커보드 규격(`pattern_w × pattern_h`, `square_size_mm`)을 자동으로 `LiveOverlayService`에 주입 → 별도 입력 없이 즉시 실시간 코너 검출 가이드 작동!
  - **화면 구성**:
    - 중앙 상단 보라색 바: `[📐 카메라 캘리브레이션 촬영]` · 대상 그룹명 & 규격 배지 · 코너 검출 상태(`✅ CORNERS OK` / `SEARCHING`) · `[✕ 촬영 종료]` 버튼.
    - 중앙 뷰포트: 라이브 MJPEG 스트림(체커보드 코너 오버레이) + 셔터 플래시.
    - 우측 촬영 제어 패널(보라색 강조):
      - 촬영 대상 그룹 드롭다운 (다중 그룹 시 즉시 전환)
      - 사진 저장 확장자 (`bmp` / `png` / `jpg`)
      - 대형 보라색 촬영 버튼: **`📸 체커보드 촬영 (Space)`**
      - 이번 세션 촬영 리스트 (파일명, 코너 검출 ✅/⚠️ 배지, 오촬영 시 원클릭 `🗑 삭제` 버튼) + 그룹 누적 장수.
  - **종료 흐름**: `[촬영 종료]` 클릭 시 즉시 기존 카메라 캘리브레이션 화면으로 복귀하며 이미지 목록이 갱신되어 바로 `⚙️ 수동 K·왜곡 계산 실행` 가능.

### 6.2 센서 캘리브레이션 화면 통합 (1번 화면 연결 센서 자동 연동)

- **테마**: 기존 청록색(`teal`) 유지.
- **시나리오 센서 슬롯 추가(`+ 센서 추가`) 개선**:
  - (2)번 화면에서 `openSensorSlotCreateModal('scenario')` 호출 시, **1번 화면에 연결(또는 설정)된 물리 센서 목록**을 직접 선택하도록 구성:
    - 표시 예시: `📡 [bus1] 1D ToF (VL53L1X) — /dev/i2c-1 (0x29) · CONNECTED`
    - 표시 예시: `📡 [bus2] 8×8 Zone ToF (VL53L5CX) — /dev/i2c-2 (0x29) · CONNECTED`
    - 이미 시나리오 슬롯에 매핑된 물리 버스는 `[매핑됨]` 배지 표시.
  - **자동 내부 파라미터 구성 파이프라인**:
    1. 사용자가 연결 센서를 선택하고 슬롯 별칭을 입력 후 생성.
    2. 백엔드가 해당 물리 센서의 `sensor_id`, `sensor_type`, 1번 화면 물리 옵션(`flip_x`, `flip_y`, `distance_scale`) + `MDV/sensors/presets.json` 기본 스펙으로 `handler.compute_intrinsics(spec)`를 **즉시 자동 실행하여 `intrinsics` 저장**!
    3. 슬롯 JSON에 `hardware_binding: { bus_key, bus_num, i2c_addr, distance_scale }`를 기록하고 `sensor_hub.bind_slot(slot_id, bus_key)` 자동 연결.
    4. 생성 직후 UI가 자동으로 **`🧭 외부 파라미터` 탭**으로 전환 → 사용자는 **`dx, dy, dz, pitch, yaw, roll`만 입력하고 저장**하면 센서 캘리브레이션 완료! (필요 시 `⚙️ 내부 파라미터` 탭에서 세부 수치 수동 조정도 그대로 가능)
- **연계 편의 기능 (제안)**:
  - 1번 화면에서 정합 미리보기 시 이미 조정해둔 외부 파라미터가 있다면 `[1번 화면 외부 파라미터 불러오기]` 원클릭 버튼 제공.
  - `📊 정합 프리뷰` 탭에서 기존 정적 이미지 프리뷰 외에 **`🎥 라이브 정합 프리뷰`** 토글을 지원해 실시간 영상을 보며 외부 파라미터를 정밀 튜닝.

> [!IMPORTANT]
> **코드 수정 필수 확인 포인트**: 현재 `dataset_manager/services/sensor_service.py`의 `_normalize_single_slot_entry()`가 고정된 키 목록만 반환하므로, 슬롯별 `hardware_binding` 필드가 유실되지 않도록 정규화 함수에 명시적으로 보존 처리해야 합니다.

### 6.3 데이터셋 내부 데이터 관리 화면 통합 수집

- **진입 버튼 위치**:
  - 좌측 탐색기(Level 2 시나리오 내부) 상단의 `📤 이미지 업로드` 버튼 옆/하단에 **`📸 데이터 수집`** 버튼 배치.
  - (보조) 시나리오 요약 패널 상단에도 동일한 `[📸 데이터 수집]` 진입 버튼 배치.
- **인라인 수집 워크스페이스 구성**:
  - 좌측 시나리오 탐색기는 그대로 유지 → 수집할 때마다 새 이미지 엔트리(`00N. Image_...`, `SEN 2/2` 배지 등)가 실시간으로 목록에 추가되고, 기존 이미지를 클릭해 대상 이미지로 지정 가능.
  - 중앙 영역이 **인라인 데이터 수집 뷰**로, 우측 패널이 **데이터 수집 제어 패널**로 전환되며 `[✕ 수집 종료]` 버튼으로 즉시 일반 조회/GT 편집 화면으로 복귀.

#### 조건별 UI 분기

| 시나리오 조건 | 노출되는 UI 및 수집 기능 |
|---|---|
| **센서 캘리브레이션 미활성** (`use_sensor_calibration == false`)<br>또는 등록된 센서 슬롯 0개 | • **센서 관련 메뉴/모니터링 영역 전부 숨김**<br>• 라이브 카메라 프리뷰 + 이미지 확장자(`bmp`/`png`/`jpg`) + 저장 시 왜곡보정 체크박스(K 존재 시)<br>• **`📸 사진 촬영 (Space)`** 단독 수집 |
| **센서 캘리브레이션 활성** (`use_sensor_calibration == true`)<br>및 센서 슬롯 1개 이상 **(2개 이상 다중 센서 지원)** | • 중앙 상단: 라이브 카메라 + 다중 센서 실시간 정합 오버레이 토글 + 왜곡보정 토글 + 슬롯 필터<br>• 중앙 하단: 시나리오 슬롯별 실시간 1D / 8×8 모니터링 카드<br>• 우측 제어 패널:<br>&nbsp;&nbsp;1. **모두 동시 수집 (`📸 전체 동시 수집 (Space)`)**: 카메라 + 선택된 모든 센서 슬롯(2개 이상 포함)을 동기화 캡처해 새 이미지 엔트리로 저장<br>&nbsp;&nbsp;2. **카메라 개별 수집 (`📷 카메라만 수집`)**: 센서 없이 카메라 이미지만 새 엔트리로 추가<br>&nbsp;&nbsp;3. **센서별 개별 수집 (각 슬롯별 `[📡 이 센서만 수집]`)**: 현재 대상 이미지(방금 촬영한 이미지 또는 탐색기에서 선택한 이미지)의 해당 슬롯 `sensor_data`만 캡처·갱신<br>&nbsp;&nbsp;4. 저장 옵션: 이미지 확장자, 왜곡보정 자동적용, 원본 센서 `.txt` 동시 보관 체크박스 |

- **추가 연동**: 개별 이미지 상세 패널(`panelMeasurements` → `📡 센서` 탭)에도 (2)번 화면 모드일 때 `[📡 현재 센서 1회 수집]` 버튼을 배치하면, 기존 이미지에 누락된 센서 데이터만 골라 채우거나 재측정할 수 있습니다.

---

## 7. 백엔드 API 및 파일 구조 개편안

### 7.1 목표 디렉터리 구조 (단일 코어 + 통합/분리 지원)

```text
MonoDistVision/
├── MDV/
│   ├── hardware/                         # [승격] 웹 비의존 공용 하드웨어 패키지
│   │   ├── __init__.py
│   │   ├── capability_detector.py        # [신규] 카메라/센서 가용성 판별
│   │   ├── types.py                      # CameraFrame, SensorReading, SyncCaptureBundle
│   │   ├── camera_driver.py              # Hikrobot Harvesters 드라이버
│   │   ├── i2c_scanner.py                # /dev/i2c-* 탐색 및 0x29 프로브
│   │   ├── tof_1d_driver.py              # VL53L1X 워커
│   │   ├── tof_8x8_driver.py             # VL53L5CX 워커
│   │   ├── sensor_hub.py                 # 다중 버스 허브 + 연결 이력 + 세션 설정 보관
│   │   ├── sync_capture.py               # 카메라+다중센서 동기화 / 개별 스냅샷
│   │   └── video_sensor_recorder.py      # [신규] 비동기 영상 + 센서 CSV 동시 녹화기
│   └── sensors/                          # 기존 공용 센서 보정 코어
├── dataset_manager/                      # [통합 방식 메인 앱]
│   ├── app.py                            # 조건부 Collector 플러그인 자동 등록
│   ├── routers/
│   │   ├── scenarios.py / calibration.py / sensor_calibration.py / images.py
│   │   ├── system.py                     # [신규] /api/system/capabilities
│   │   ├── hardware_camera.py            # [통합] 카메라 스캔/연결/파라미터/스트림
│   │   ├── hardware_sensors.py           # [통합] 센서 자동·수동연결/바인딩/WS
│   │   ├── raw_collector.py              # [신규] (1)번 화면 rawdata 5종 저장 API
│   │   └── dataset_collector.py          # [개편] (2)번 화면 캘리브레이션·데이터셋 동시/개별 수집 API
│   ├── services/
│   │   ├── hardware_context.py           # [개편] 싱글톤 컨텍스트 + 연결 이력 게이트
│   │   ├── live_overlay_service.py       # [통합] 실시간 정합 오버레이 + 체커보드 가이드
│   │   ├── raw_storage_service.py        # [신규] rawdata/<ts>/ 저장 & CSV 관리
│   │   └── (기존 4개 서비스 — sensor_service.py에 hardware_binding 보존 추가)
│   └── static/
│       ├── index.html                    # 기존 UI + 조건부 버튼 + (1)뷰어 + (2)인라인 수집 오버레이
│       └── js/
│           ├── collector_core.js         # [신규] capabilities 체크, WS, 헤더/모드 전환, 게이트 제어
│           ├── collector_viewer.js       # [신규] (1)번 화면: 장치연결, 정합 미리보기, Raw 5종 저장
│           ├── collector_calib.js        # [신규] (2-A) 보라색 카메라 캘리브레이션 전용 촬영 UI
│           ├── collector_sensor_setup.js # [신규] (2-B) 1번 연결 센서 → 시나리오 슬롯 자동 생성 연동
│           └── collector_dataset.js      # [신규] (2-C) 데이터 관리 인라인 동시/개별 수집 UI
└── data_collector/                       # [분리 방식 엔트리 및 단독 배포 도구]
    ├── app.py                            # 경량 분리 런처 (통합 코어 재사용 + 단독/전용 옵션)
    ├── compat/                           # MDV 미설치 환경용 vendored_mdv 브리지
    ├── build_standalone.py               # [신규] 라즈베리파이 단독 배포 번들 생성 스크립트
    └── requirements.txt
```

### 7.2 신규 / 개편 주요 API 요약

| 영역 | 메서드 & 경로 | 설명 |
|---|---|---|
| **시스템** | `GET /api/system/capabilities` | 카메라/센서 가용성, `collector_enabled`, 1번→2번 진입 게이트 상태 반환 |
| **시스템** | `POST /api/system/capabilities/refresh` | (옵션) 하드웨어 상태 재탐색 |
| **(1) Raw 저장** | `POST /api/raw/save-sensors` | `rawdata/<ts>/`에 선택된 센서 `.txt`만 저장 |
| **(1) Raw 저장** | `POST /api/raw/save-image` | `rawdata/<ts>/`에 이미지만 지정 확장자로 저장 |
| **(1) Raw 저장** | `POST /api/raw/save-sync` | `rawdata/<ts>/`에 이미지 + 센서 `.txt` 동시 동기화 저장 |
| **(1) Raw 저장** | `POST /api/raw/record/start` | 동영상만 또는 동영상 + 센서 `.csv` 동시 녹화 시작 (`include_sensors`, `video_ext`, `video_scale`, `selected_buses`) |
| **(1) Raw 저장** | `POST /api/raw/record/stop` | 녹화 중지 및 영상·CSV 안전 마감 후 결과 반환 |
| **(2) 캘리브레이션** | `POST /api/collector/capture-calibration` | 활성 그룹에 체커보드 사진 저장(확장자 지정) + 즉시 코너 검출 결과 반환 |
| **(2) 센서 슬롯** | `POST /api/collector/sensor-slot/create-from-hw` | 1번 연결 센서(`bus_key`) 기반으로 시나리오 슬롯 생성 + 내부 파라미터 자동 계산·저장 + 버스 자동 바인딩 |
| **(2) 데이터 수집** | `POST /api/collector/capture-dataset` | 전체 동시 수집 또는 카메라 단독 수집 (신규 이미지 폴더 생성, `max_idx + 1` 안전 채번) |
| **(2) 개별 센서** | `POST /api/collector/capture-sensor-slot` | 특정 이미지(`img_id`)의 지정 센서 슬롯(`slot_id`)에 현재 센서 측정값 1회 캡처·저장/갱신 |

### 7.3 기존 코드에서 함께 보완할 안정성 포인트
1. **이미지/캘리브레이션 인덱스 채번 버그 방지**: 기존 `next_idx = len(existing) + 1`은 중간 이미지 삭제 시 기존 폴더명과 충돌할 수 있으므로, 기존 번호 접두사 최대값 기준 `max_idx + 1`로 개선.
2. **불필요한 폴링 제거**: 기존 `collector_live.js`의 `setInterval(syncCollectorScenarioDropdown, 1200)` 대신 `loadScenarioList()` 완료 훅 이벤트로 동기화.
3. **`sensor_service.py` 슬롯 메타 보존**: `_normalize_single_slot_entry()`에서 `hardware_binding` 필드를 유지하도록 수정.
4. **Raw 타임스탬프 폴더 충돌 방지**: 1초 내 연속 클릭 시 `YYYYMMDD_HHMMSS_mmm`(밀리초) 또는 접미사(`_01`) 처리로 파일 덮어쓰기 방지.

---

## 8. 최종 확정 스펙 총정리

| # | 영역 | 확정된 설계 스펙 |
|---|---|---|
| 1 | **백업 & 코드 구조** | 기존 `dataset_manager/` → **`backup/dataset_manager_v3.5/`** 백업 보관.<br>**단일 코드베이스 + 듀얼 실행/배포**: `MDV/hardware/` 승격 + `dataset_manager/` 통합 코어 + `data_collector/` 경량 런처·단독 번들 생성기(`build_standalone.py`), 기존 중복 파일 제거 |
| 2 | **초기 진입 화면** | `dataset_manager/app.py`, `data_collector/app.py` 모두 동일하게 **기존 Dataset Manager 화면**으로 시작, 헤더 버전 옆 `Data Collector` 버튼으로 진입 |
| 3 | **하드웨어 인식** | **L1+L2 하이브리드 인식**, **Hikrobot(GenTL) 메인 타겟 + USB/UVC 웹캠(OpenCV V4L2 필터링) 지원** (CSI 카메라 제외), **브라우저 새로고침 시 재탐지**(연결 중인 장치는 간섭 없이 유지), `--mock` / `--force-collector` 지원 |
| 4 | **카메라 전용 환경** | 1번 화면 센서 기능 비활성화, 카메라 1회 연결로 2번 진입 허용, 2번 화면 센서 캘리브레이션은 기존 수동 방식 유지 |
| 5 | **화면 (1) Raw 저장** | 기본 상대경로 `rawdata` (UI 경로 변경 허용), 타임스탬프 폴더 생성, 확장자 `.bmp/.png/.jpg` & `.mp4/.avi`, **순수 원본 영상만 녹화**, 단일 스냅샷은 **센서별 `.txt`**, 동영상 동시 녹화는 **카메라 프레임 기록 시점마다 센서별 `.csv`** (가용 모든 필드 최대 기록) |
| 6 | **화면 (2) 데이터셋 구축** | • 카메라 캘리브레이션: **보라색(`purple`)** 사진 촬영 전용 인라인 화면<br>• 센서 캘리브레이션: 1번 연결 센서 선택(내부 자동계산 + 버스 바인딩 → 외부 입력) + **수동 프리셋 보조 옵션**, 1번 파라미터 불러오기 + **라이브 정합 프리뷰**<br>• 데이터 관리: 센서 캘리브레이션 여부에 따라 분기, 2+ 다중 센서 전체 동시 / 카메라·센서 개별 수집<br>• **센서 파일 병행 저장**: Data Collector 수집 및 **수동 업로드·직접 입력 모두** `{img_id}/` 폴더에 JSON + 표준 `.txt` 병행 저장(삭제/교체 시 정리)<br>• **덮어쓰기 / 추가 / 미선택 팝업**: 동일 캘리브레이션 센서 덮어쓰기 시 **확인 팝업**, 이미지 미선택 상태에서 센서 개별 수집 시 **대상 이미지 선택 팝업**, 다른 센서 슬롯은 **추가** |
| 7 | **복귀·예외 & UI/다국어** | • **`[← Dataset Manager]` 복귀 시 (안 B)**: 진행 중 녹화 안전 종료 후 현재 연결 설정(카메라/센서 목록·옵션)을 세션에 저장하고 하드웨어 연결 해제 → `Data Collector` 재진입 시 저장된 설정으로 **자동 재연결** (사용자가 수동 해제한 장치는 제외)<br>• 2번 화면 작업 중 케이블 분리 시 강제 이탈 없이 경고 배너 + `[1번 화면에서 재연결]` 버튼<br>• **SPA 전환**(URL 해시), 헤더 버전 **`v4.0`**, **한/영(`i18n.js`) 동시 지원 필수** |

---

## 9. 구현 단계 계획 (확정 완료)

추가 논의사항 없이 아래 순서대로 단계별 구현 및 검증을 진행합니다.

1. **Phase 1 — 백업 및 `MDV/hardware/` 공용 계층 구축**
   - `dataset_manager/` → `backup/dataset_manager_v3.5/` 백업
   - `MDV/hardware/` 승격 및 신규 모듈 구현 (`capability_detector.py`, `UnifiedCameraManager` [Hikrobot GenTL 메인 + USB/UVC], `tof_1d_driver.py`, `tof_8x8_driver.py`, `sensor_hub.py`, `sync_capture.py`, `video_sensor_recorder.py`)
2. **Phase 2 — `dataset_manager/` 통합 백엔드 구축**
   - `sensor_service.py` (`hardware_binding` 보존 + 수동 업로드/입력 시 `.txt` 병행 저장/정리)
   - `hardware_context.py` (연결 이력 게이트 + 복귀 해제/재진입 자동 재연결 상태 스냅샷)
   - 라우터 추가/개편 (`system.py`, `hardware_camera.py`, `hardware_sensors.py`, `raw_collector.py`, `dataset_collector.py`)
   - `dataset_manager/app.py` (v4.0, 조건부 Collector 활성/차단 가드, CLI 옵션)
3. **Phase 3 — `dataset_manager/static/` 통합 프론트엔드 & 한/영 `i18n.js`**
   - 헤더 `v4.0` 옆 조건부 `Data Collector` 버튼 + SPA 라우팅 + 복귀/재진입 자동 재연결
   - 화면 (1) 실시간 뷰어·장치연결(Hikrobot/USB + ToF)·정합 미리보기·Raw 5종 저장(`rawdata/` 상대경로, 확장자 지정)
   - 화면 (2) 카메라 캘리브레이션(보라색 사진 전용), 센서 캘리브레이션(1번 연결 센서 자동 내부구성 + 수동 보조 + 라이브 프리뷰), 데이터 관리(조건부 분기 + 2+ 다중 센서 전체/개별 수집 + 덮어쓰기/대상 이미지 선택 팝업)
   - 전체 신규 UI 한/영 `i18n.js` 키 100% 반영
4. **Phase 4 — `data_collector/` 경량 런처 & 단독 배포 번들러 정리**
   - 중복 파일 제거 후 `data_collector/app.py` (코어 재사용), `compat/`, `build_standalone.py` 구현
5. **Phase 5 — 통합 검증**
   - Mock 모드 및 비활성(하드웨어 없음) 모드 API·UI·파일 생성(Raw txt/csv/video, Dataset json+txt, Calibration) 및 단독 번들 빌드 검증
