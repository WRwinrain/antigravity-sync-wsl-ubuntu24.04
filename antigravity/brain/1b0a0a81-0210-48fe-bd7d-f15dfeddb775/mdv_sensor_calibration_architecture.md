# MDV 센서 보정 및 다중 조건 비교 아키텍처 설계서

본 문서는 테스트로 검증된 **ToF 센서 기반 절대 깊이 보정 파이프라인**을 `MDV` 메인 프레임워크에 통합하기 위한 모듈 구조, 데이터 스키마(다중 센서 확장 및 촬영 각도 포함), 결과 저장 구조 및 구현 로드맵을 정의합니다.

---

## 1. 핵심 설계 원칙: 4개 직교(Orthogonal) 계층 분리

향후 **센서 추가**, **알고리즘 추가**, **보정 방식 추가**, **거리 계산 방식 비교**가 서로 코드를 건드리지 않고 독립적으로 확장되도록 파이프라인을 4개 계층으로 완전히 분리합니다.

```mermaid
flowchart LR
    IMG["RGB + JSON\n(K, shooting_angle,\nmeasurements,\n1..N sensors)"] --> EST["1. Estimator\nMDV/estimators/\n(이미지당 1회 GPU 추론)"]
    IMG --> SEN["2. Sensor Handler\nMDV/sensors/\n(센서별 3D->2D 투영\n표준 Observation 생성)"]
    EST -->|"D_raw\n(metric / rel / inv_rel)"| CAL["3. Calibrator\nMDV/calibrators/\n(raw / scale / affine\n/ ransac_local / inv_affine)"]
    SEN -->|"SensorObservation\n(ROIs, Z_tof, weights)"| CAL
    CAL -->|"D_cal (meter)"| DIST["4. Distance Evaluator\nMDV/dist.py\n(median / foreground)"]
    DIST --> OUT["Result Writer\nCSV + Summary TXT\n+ 선택 시각화"]
```

> [!IMPORTANT]
> **GPU 추론 1회 → 다중 센서 × 다중 보정 × 다중 거리계산 조합 일괄 평가**
> 무거운 모델 추론(`estimator.predict` / `predict_relative`)은 **이미지당 딱 1회**만 수행하고, 메모리 상의 `D_raw` 위에서 `(센서 × 보정 방식 × 거리 추출 방식)` 조합을 CPU(밀리초 단위)로 순회 평가합니다.

---

## 2. 확장 가능한 모듈 구조 설계

### 2.1 디렉터리 레이아웃
```text
MDV/
├── estimators/                 # [기존] 알고리즘 계층 (DepthAnything, Metric3D, UniDepth, ...)
│   ├── base.py                 #   - AlgorithmOutput, RelativeDepthOutput
│   └── ...
├── sensors/                    # [기존 확장] 센서 계층 (1D ToF, 8x8 ToF, 향후 LiDAR/Radar/Stereo)
│   ├── base.py                 #   - BaseSensorHandler + 신규 extract_calibration_observations()
│   ├── registry.py             #   - 센서 타입별 핸들러 자동 등록/조회
│   ├── tof_1d.py               #   - 1D ToF (VL53L1X)
│   ├── tof_zone.py             #   - Zone ToF (VL53L5CX/L8CX)
│   └── (향후) lidar_2d.py / depth_sparse.py
├── calibrators/                # [신규] 보정 전략 계층 (센서/알고리즘과 완전 분리)
│   ├── __init__.py
│   ├── base.py                 #   - SensorObservation, CalibrationResult, BaseDepthCalibrator
│   ├── registry.py             #   - 보정 전략 레지스트리 ("none", "scale", "affine", "ransac_local_scale", ...)
│   ├── linear.py               #   - ScaleOnly, RobustAffine(Huber-IRLS), RansacLocalWeighted
│   └── inverse.py              #   - 역깊이(DA2 등 relative_inverse) 전용 Z = 1 / (a*d + b) 보정기
├── dist.py                     # [기존 확장 완료] 거리 계산 계층 (depth_extract_mode: median | foreground)
├── io.py                       # [기존 확장] 다중 센서 로더 + shooting_angle CSV/TXT 출력
└── analysis.py                 # [기존 확장] 1회 추론 -> 다중 (센서 × 보정 × 거리추출) 매트릭스 평가
```

### 2.2 계층별 공통 인터페이스 계약

#### (1) 센서 계층 → 보정 계층 표준 데이터 (`SensorObservation`)
어떤 센서(1D ToF, 8×8 ToF, 향후 LiDAR 포인트클라우드, 초음파 등)가 추가되더라도 `BaseSensorHandler`에 아래 메서드 1개만 구현하면 모든 보정기와 자동으로 호환됩니다.

```python
@dataclass
class SensorObservation:
    sensor_id: str                 # 예: "vl53l1x_1d", "vl53l5cx_8x8", "rplidar_a1"
    sensor_type: str               # 예: "tof_1d", "tof_zone", "lidar_2d"
    rois_xyxy: np.ndarray          # (N, 4) 이미지 내 유효 ROI [x1, y1, x2, y2] (포인트 센서는 소형 패치)
    centers_uv: np.ndarray         # (N, 2) 이미지 내 유효 투영 중심좌표 (u, v)
    depths_m: np.ndarray           # (N,)   센서 실측 절대 깊이 Z_cam (m)
    confidences: np.ndarray        # (N,)   센서 신뢰도 가중치 (signal 기반 등, 기본 1.0)
    total_elements: int            # 전체 존/포인트 수
    valid_elements: int            # 유효 존/포인트 수
```

- **신규 센서 추가 시**: `MDV/sensors/`에 `BaseSensorHandler` 상속 클래스 1개 작성 + `registry.py` 등록만으로 모든 알고리즘·모든 보정기와 즉시 연동.

#### (2) 보정 전략 계층 (`BaseDepthCalibrator`)
```python
class BaseDepthCalibrator(ABC):
    calibrator_id: str                                # 예: "scale", "ransac_local_scale"
    supported_depth_types: Tuple[str, ...]            # ("metric", "relative") 또는 ("relative_inverse",)
    min_observations: int = 1                         # 1D 호환=1, Affine=2

    @abstractmethod
    def calibrate(
        self,
        raw_depth: np.ndarray,                        # (H, W) 원시 깊이 맵
        depth_type: str,                              # "metric" | "relative" | "relative_inverse"
        obs: SensorObservation,                       # 센서 표준 관측치
        *,
        image_size: Tuple[int, int],
        target_segments: Optional[List[Tuple[Tuple[float, float], Tuple[float, float]]]] = None,
    ) -> CalibrationResult:
        """보정된 미터 깊이 맵(depth_m)과 파라미터(scale_s, shift_t, inliers, tof_rmse_m 등) 반환."""
```

- **신규 보정 방식 추가 시**: `MDV/calibrators/`에 클래스 1개 추가 + `registry.py` 등록만으로 모든 센서·모든 알고리즘에 즉시 적용.
- **알고리즘 추가 시**: 기존대로 `MDV/estimators/`에 `BaseEstimator` 구현 후 `depth_type`만 올바르게 지정하면 센서 보정 자동 지원.

---

## 3. 단일 센서(v2.0) ↔ 다중 센서(v3.0) 호환 데이터 스키마 설계

현재 `dataset_manager`는 시나리오당 1개 센서(`sensor_calibration` + 이미지별 `sensor_data`)를 저장합니다. 향후 **한 이미지에 1D ToF + 8×8 ToF + LiDAR 등 여러 센서를 동시에 기록해 동일 이미지에서 센서별 보정 성능을 비교**할 수 있도록 하위 호환되는 `v3.0` 확장 규격을 설계합니다.

### 3.1 이미지 JSON 스키마 진화 (v2.0 완벽 하위 호환)
```json
{
  "image_name": "001. Image_20261202192350860.bmp",
  "shooting_angle": {
    "pitch_deg": 0.0,
    "yaw_deg": 15.0,
    "roll_deg": 0.0
  },
  "sensors": {
    "vl53l1x_1d": {
      "sensor_type": "tof_1d",
      "intrinsics": { "...": "..." },
      "extrinsics": { "...": "..." },
      "sensor_data": { "...": "..." }
    },
    "vl53l5cx_8x8": {
      "sensor_type": "tof_zone",
      "intrinsics": { "...": "..." },
      "extrinsics": { "...": "..." },
      "sensor_data": { "...": "..." }
    }
  }
}
```

### 3.2 `MDV/io.py` 통합 로더 (`extract_all_sensors_from_meta`)
- **v3.0 (`img_meta["sensors"]` 존재 시)**: 딕셔너리 내 모든 `sensor_id`를 표준 리스트 `List[SensorBundle]`로 반환.
- **v2.0 (기존 단일 `sensor_data` / `sensor_calibration`만 존재 시)**: 기존 단일 센서를 길이 1의 리스트 `[SensorBundle(...)]`로 자동 래핑해 반환.
- 결과적으로 `MDV/analysis.py`는 **항상 다중 센서 리스트를 순회하는 단일 코드**로 동작하며, 기존 v2.0 데이터셋을 수정 없이 100% 그대로 읽습니다.

---

## 4. 촬영 각도(`shooting_angle`) 추론 결과 파일 저장 설계

추론 결과 파일(`*.csv`, `summary.txt`, `run_meta.json`)만 가지고도 **어느 각도에서 촬영된 사진인지 구분·그룹핑 분석**할 수 있도록 다음 항목을 모든 결과 출력에 추가합니다.

### 4.1 결과 CSV 컬럼 확장 (`MDV/io.py: save_results_csv`)
기존 14개 컬럼을 유지하면서, 아래 컬럼을 추가합니다(`extrasaction="ignore"`로 기존 파서와 완벽 호환):

| 그룹 | 추가 컬럼명 | 설명 / 예시 |
| :--- | :--- | :--- |
| **촬영 각도** | `shooting_pitch_deg`, `shooting_yaw_deg`, `shooting_roll_deg`, `shooting_angle_tag` | 각 축 각도(미입력 시 빈값) 및 자동 그룹핑 라벨(예: `P0_Y15_R0` 또는 `unknown`) |
| **실행 조건** | `depth_mode`, `sensor_id`, `sensor_type`, `calibrator_id`, `depth_extract_mode` | 예: `metric`, `vl53l5cx_8x8`, `tof_zone`, `ransac_local_scale`, `foreground` |
| **보정 진단** | `calib_scale_s`, `calib_shift_t`, `calib_inliers`, `calib_tof_rmse_m` | 보정 계수 및 ToF 정합 RMSE (미보정 시 `1.0`, `0.0`, 빈값) |

### 4.2 요약 리포트 (`summary.txt`) 각도별 자동 집계 섹션 추가
- 기존 `[타깃별 통계]`, `[전체 통합 통계]` 아래에 **`[촬영 각도별 통계 (By Shooting Angle)]`** 섹션을 추가합니다.
- `shooting_angle`이 입력된 시나리오에서는 `P0_Y0_R0`, `P0_Y15_R0`, `P-15_Y0_R0` 등 각도 그룹별 평균 오차율(`%`), 최대 오차율(`%`), 평균 절대오차(`cm`)를 자동 출력합니다.
- 추후 `export_chart_datasets.py`가 원본 `test_dataset/`을 다시 열지 않고 `test_result/`의 CSV만 읽어도 각도별 성능 비교 차트를 바로 생성할 수 있습니다.

---

## 5. 다중 조건(알고리즘 × 센서 × 보정 × 거리추출) 최적화 결과 저장 구조

조건 조합이 늘어날 때 **디스크 용량 폭발(중복 이미지 저장)**과 **파일명 혼란**을 동시에 방지하는 2단 계층 저장 구조를 제안합니다.

```text
test_result/
└── <scenario_name>/
    └── <model_tag>/                                   # 예: DA3_Nested_Giant_Large_metric_GT_K
        ├── run_meta.json                              # 모델, K, 사용된 센서/보정기/추출모드 목록 메타데이터
        ├── comparison_summary.csv                     # ★ 이 모델의 모든 (센서 × 보정 × 추출모드) 한눈에 비교표
        ├── comparison_summary.txt                     # ★ 사람이 바로 읽는 통합 비교 리포트 (각도별 포함)
        │
        ├── _shared_raw/                               # [공유 1회 저장] 중복 방지 영역
        │   └── <image_id>/
        │       ├── depth_raw.png                      #   원시 깊이 시각화 (1회만 저장)
        │       ├── depth_raw.npy                      #   (옵션) 원시 깊이 배열 (1회만 저장)
        │       └── intrinsics_estimated.txt           #   (옵션) 추정 K
        │
        └── conditions/                                # [조건별 결과 분리]
            ├── raw__median/                           # 1) 순수 알고리즘 (미보정, median)
            │   ├── result_<sc>_<tag>_raw__median.csv
            │   ├── summary.txt
            │   └── <image_id>/
            │       └── dist_result.png                #   (선택) 거리 오버레이
            │
            ├── vl53l5cx_8x8__ransac_local_scale__foreground/   # 2) 센서 + 보정 + 추출모드
            │   ├── result_<sc>_<tag>_vl53l5cx_8x8__ransac_local_scale__foreground.csv
            │   ├── summary.txt
            │   └── <image_id>/
            │       ├── dist_result.png                #   절대 거리 추정 결과 단독 이미지
            │       ├── tof_overlay.png                #   (선택) ToF 정합 오버레이
            │       └── calib_fit.png                  #   (선택) ToF 회귀 산점도
            │
            └── vl53l1x_1d__scale__foreground/         # 3) (향후 다중 센서 시) 동일 이미지 다른 센서 결과
                ├── result_<sc>_<tag>_vl53l1x_1d__scale__foreground.csv
                ├── summary.txt
                └── ...
```

### 이 저장 구조의 장점
1. **용량 절감**: 무거운 `depth_raw.npy` / `depth_raw.png`는 `_shared_raw/`에 **이미지당 1회만 저장**하고, `conditions/<cond_id>/`에는 가벼운 CSV·요약 TXT와 필요한 오버레이만 저장합니다.
2. **명확한 조건 식별**: 폴더명 자체가 `<sensor_id>__<calibrator_id>__<extract_mode>` 규칙을 따르므로 파일 탐색기만 봐도 어떤 조건의 결과인지 즉시 구분됩니다.
3. **자동 비교 최적화**: 모델 폴더 최상단에 `comparison_summary.csv` / `.txt`가 자동 생성되어, 동일 시나리오·동일 이미지에서 **미보정 vs 센서 A vs 센서 B / 보정 방식별 / 촬영 각도별** 정확도를 즉시 비교할 수 있습니다.
4. **기존 하위 호환**: 센서 보정을 사용하지 않는 기존 실행(`calibrators=["none"]`, 단일 조건)에서는 기존 `test_result/<sc>/<model_tag>/` 플랫 구조로 그대로 저장하는 호환 모드를 유지할 수 있습니다.

---

## 6. 단계별 MDV 적용 로드맵

| 단계 | 작업 대상 | 핵심 구현 내용 |
| :---: | :--- | :--- |
| **Phase 1** | `MDV/io.py`, `MDV/analysis.py` | `shooting_angle` 컬럼을 CSV·요약 TXT에 추가 + `extract_all_sensors_from_meta()` (v2.0/v3.0 호환) 구현 |
| **Phase 2** | `MDV/sensors/base.py`, `tof_1d.py`, `tof_zone.py` | `extract_calibration_observations()` 표준 메서드 추가 (`SensorObservation` 반환) |
| **Phase 3** | `MDV/calibrators/` *(신규)* | `BaseDepthCalibrator`, `registry.py`, `linear.py` (`none`, `scale`, `affine`, `ransac_local_scale`, `ransac_local_affine`), `inverse.py` (`inv_affine`) 구현 |
| **Phase 4** | `MDV/analysis.py`, `execute_all.py` | 1회 추론 → 다중 `(센서 × 보정 × 추출모드)` 평가 루프, `conditions/` + `comparison_summary` 저장 구조 및 CLI/대화형 옵션 연결 |
| **Phase 5** | `export_chart_datasets.py` | 확장된 CSV의 `shooting_angle_tag`, `sensor_id`, `calibrator_id` 컬럼 기반 비교 차트 내보내기 연동 |

---

### 검토 요청 사항
1. `conditions/<sensor_id>__<calibrator_id>__<extract_mode>/` 폴더 구조와 `comparison_summary.csv` 통합 비교표 구성이 원하시는 분석 워크플로우에 맞는지 확인해 주세요.
2. **Phase 1 (촬영 각도 결과 저장 + 다중 센서 호환 로더)**부터 **Phase 4 (`MDV/calibrators/` 및 `analysis.py`/`execute_all.py` 통합)**까지 바로 순차 구현을 진행할까요?
