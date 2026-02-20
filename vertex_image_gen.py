import tkinter as tk
from tkinter import ttk, filedialog, scrolledtext, messagebox
import threading
import os
import re
import random
from pathlib import Path
from datetime import datetime
import json

# 드래그 앤 드롭 지원
try:
    from tkinterdnd2 import DND_FILES, TkinterDnD
    DND_AVAILABLE = True
except ImportError:
    DND_AVAILABLE = False

# google-genai SDK
try:
    from google import genai
    from google.genai import types
    SDK_AVAILABLE = True
except ImportError:
    SDK_AVAILABLE = False

# 주얼리 유사도 (mediapipe + opencv + PIL)
try:
    import cv2
    import numpy as np
    import mediapipe as mp
    from PIL import Image as PILImage
    JEWELRY_CHECK_AVAILABLE = True
except ImportError:
    JEWELRY_CHECK_AVAILABLE = False


# ──────────────────────────────────────────────
#  주얼리 영역 크롭 (mediapipe 랜드마크 기반)
# ──────────────────────────────────────────────

# mediapipe 솔루션 (lazy init)
_mp_pose = None
_mp_face = None
_mp_hands = None

def _get_mp_pose():
    global _mp_pose
    if _mp_pose is None:
        _mp_pose = mp.solutions.pose.Pose(static_image_mode=True, min_detection_confidence=0.3)
    return _mp_pose

def _get_mp_face():
    global _mp_face
    if _mp_face is None:
        _mp_face = mp.solutions.face_mesh.FaceMesh(static_image_mode=True, min_detection_confidence=0.3)
    return _mp_face

def _get_mp_hands():
    global _mp_hands
    if _mp_hands is None:
        _mp_hands = mp.solutions.hands.Hands(static_image_mode=True, min_detection_confidence=0.3)
    return _mp_hands


def _load_cv2(path: Path):
    """경로에서 BGR numpy 배열로 로드"""
    img = cv2.imdecode(np.frombuffer(path.read_bytes(), np.uint8), cv2.IMREAD_COLOR)
    return img


def _crop_jewelry_region(img_bgr, category: str):
    """
    카테고리에 따라 mediapipe 랜드마크를 찾아 주얼리 영역을 크롭.
    반환: (crop_bgr, ratio) — crop_bgr은 크롭된 BGR, ratio는 주얼리영역/전체이미지 비율
    실패 시 (None, None)
    """
    h, w = img_bgr.shape[:2]
    img_rgb = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB)

    def _box_from_points(pts, pad_ratio=0.08):
        """랜드마크 포인트 리스트 [(x,y), ...] → (x1,y1,x2,y2) 바운딩박스 + 패딩"""
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        pad_x = int((max(xs) - min(xs) + 1) * pad_ratio) + 20
        pad_y = int((max(ys) - min(ys) + 1) * pad_ratio) + 20
        x1 = max(0, min(xs) - pad_x)
        y1 = max(0, min(ys) - pad_y)
        x2 = min(w, max(xs) + pad_x)
        y2 = min(h, max(ys) + pad_y)
        return x1, y1, x2, y2

    def _crop(x1, y1, x2, y2):
        crop = img_bgr[y1:y2, x1:x2]
        ratio = ((x2 - x1) * (y2 - y1)) / (w * h)
        return crop, ratio

    if category == "귀걸이":
        # FaceMesh: 왼쪽 귀 주변 (랜드마크 234, 227, 137, 177 등)
        face = _get_mp_face()
        res = face.process(img_rgb)
        if res.multi_face_landmarks:
            lm = res.multi_face_landmarks[0].landmark
            # 왼쪽 귀 주변 인덱스
            ear_ids = [234, 227, 137, 177, 215, 138, 136, 172, 58, 132]
            pts = [(int(lm[i].x * w), int(lm[i].y * h)) for i in ear_ids if 0 <= lm[i].x <= 1]
            if pts:
                return _crop(*_box_from_points(pts, pad_ratio=0.5))
        return None, None

    elif category == "목걸이":
        # Pose: 왼쪽어깨(11), 오른쪽어깨(12), 왼쪽귀(7), 오른쪽귀(8) 사이 목 영역
        pose = _get_mp_pose()
        res = pose.process(img_rgb)
        if res.pose_landmarks:
            lm = res.pose_landmarks.landmark
            ids = [11, 12, 7, 8]
            pts = [(int(lm[i].x * w), int(lm[i].y * h)) for i in ids
                   if lm[i].visibility > 0.3 and 0 <= lm[i].x <= 1]
            if pts:
                return _crop(*_box_from_points(pts, pad_ratio=0.2))
        return None, None

    elif category == "반지":
        # Hands: 손가락 마디 전체
        hands = _get_mp_hands()
        res = hands.process(img_rgb)
        if res.multi_hand_landmarks:
            lm = res.multi_hand_landmarks[0].landmark
            pts = [(int(l.x * w), int(l.y * h)) for l in lm if 0 <= l.x <= 1]
            if pts:
                return _crop(*_box_from_points(pts, pad_ratio=0.1))
        return None, None

    elif category == "팔찌":
        # Pose: 손목(15=왼, 16=오른) 주변
        pose = _get_mp_pose()
        res = pose.process(img_rgb)
        if res.pose_landmarks:
            lm = res.pose_landmarks.landmark
            pts = []
            for i in [15, 16]:
                if lm[i].visibility > 0.3 and 0 <= lm[i].x <= 1:
                    pts.append((int(lm[i].x * w), int(lm[i].y * h)))
            if pts:
                return _crop(*_box_from_points(pts, pad_ratio=0.4))
        return None, None

    return None, None


# ──────────────────────────────────────────────
#  유사도 3항목 계산
# ──────────────────────────────────────────────

def _score_color(crop_ref, crop_gen) -> float:
    """HSV 색상 히스토그램 비교 (배경/피부 이미 제거된 크롭에서)"""
    def hist(img):
        hsv = cv2.cvtColor(img, cv2.COLOR_BGR2HSV)
        h = cv2.calcHist([hsv], [0, 1], None, [36, 32], [0, 180, 0, 256])
        cv2.normalize(h, h)
        return h
    h1 = hist(cv2.resize(crop_ref, (128, 128)))
    h2 = hist(cv2.resize(crop_gen, (128, 128)))
    score = cv2.compareHist(h1, h2, cv2.HISTCMP_CORREL)  # -1~1
    return max(0.0, float(score))


def _score_finish(crop_ref, crop_gen) -> float:
    """
    유광/무광 판별: 밝기 채널의 표준편차 비교
    유광 → 강한 하이라이트 → 높은 분산
    무광 → 균일한 밝기    → 낮은 분산
    두 이미지의 분산 차이가 작을수록 유사
    """
    def brightness_std(img):
        gray = cv2.cvtColor(cv2.resize(img, (128, 128)), cv2.COLOR_BGR2GRAY)
        return float(np.std(gray))

    std_ref = brightness_std(crop_ref)
    std_gen = brightness_std(crop_gen)

    if std_ref < 1e-6 and std_gen < 1e-6:
        return 1.0

    diff = abs(std_ref - std_gen) / (max(std_ref, std_gen) + 1e-6)
    return max(0.0, 1.0 - diff)


def _score_size(ratio_ref: float, ratio_gen: float) -> float:
    """
    주얼리 영역 / 전체 이미지 비율 비교
    (신체 대비 상대 크기)
    """
    if ratio_ref < 1e-6 and ratio_gen < 1e-6:
        return 1.0
    diff = abs(ratio_ref - ratio_gen) / (max(ratio_ref, ratio_gen) + 1e-6)
    return max(0.0, 1.0 - diff)


def compute_jewelry_similarity(ref_path: Path, gen_path: Path,
                                category: str) -> dict:
    """
    반환:
      {
        "color":  0.0~1.0,
        "finish": 0.0~1.0,   # 유광/무광
        "size":   0.0~1.0,
        "overall": 0.0~1.0,
        "region_found": bool  # 주얼리 영역 감지 성공 여부
      }
    """
    if not JEWELRY_CHECK_AVAILABLE:
        return {"color": 1.0, "finish": 1.0, "size": 1.0,
                "overall": 1.0, "region_found": False}

    try:
        img_ref = _load_cv2(ref_path)
        img_gen = _load_cv2(gen_path)
        if img_ref is None or img_gen is None:
            raise ValueError("이미지 로드 실패")

        crop_ref, ratio_ref = _crop_jewelry_region(img_ref, category)
        crop_gen, ratio_gen = _crop_jewelry_region(img_gen, category)

        region_found = (crop_ref is not None and crop_gen is not None)

        if region_found:
            color  = _score_color(crop_ref, crop_gen)
            finish = _score_finish(crop_ref, crop_gen)
            size   = _score_size(ratio_ref, ratio_gen)
        else:
            # 랜드마크 감지 실패 → 전체 이미지로 fallback (색상만)
            color  = _score_color(img_ref, img_gen)
            finish = _score_finish(img_ref, img_gen)
            size   = 1.0  # 크기 비교 불가 → 중립

        # 유광/무광은 필수 → 가중치 높게
        # 색상 40%, 유광무광 45%, 크기 15%
        overall = color * 0.40 + finish * 0.45 + size * 0.15

        return {
            "color":  round(color,  4),
            "finish": round(finish, 4),
            "size":   round(size,   4),
            "overall": round(overall, 4),
            "region_found": region_found,
        }

    except Exception:
        return {"color": 1.0, "finish": 1.0, "size": 1.0,
                "overall": 1.0, "region_found": False}


# ──────────────────────────────────────────────
#  설정 저장/불러오기
# ──────────────────────────────────────────────
CONFIG_FILE = Path(__file__).parent / "vertex_config.json"

CATEGORIES = ["귀걸이", "반지", "팔찌", "목걸이"]

def load_config():
    if CONFIG_FILE.exists():
        try:
            return json.loads(CONFIG_FILE.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {}

def save_config(data: dict):
    CONFIG_FILE.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


# ──────────────────────────────────────────────
#  이미지 생성 로직
# ──────────────────────────────────────────────
def _pick_prompts(all_prompts: list, macro_flags: list):
    if len(all_prompts) <= 10:
        return (
            [p for _, p in all_prompts],
            [i + 1 for i, _ in all_prompts],
            None,
        )

    macro_pool = [(i, p) for (i, p), f in zip(all_prompts, macro_flags) if f]
    if not macro_pool:
        return None, None, None

    macro_pick = random.choice(macro_pool)
    rest_pool  = [(i, p) for i, p in all_prompts if i != macro_pick[0]]
    rest_pick  = random.sample(rest_pool, min(9, len(rest_pool)))

    selected = sorted([macro_pick] + rest_pick, key=lambda x: x[0])
    return (
        [p for _, p in selected],
        [i + 1 for i, _ in selected],
        macro_pick[0] + 1,
    )


def run_generation(project_id: str, ref_images: list,
                   all_prompts: list, output_dir: Path,
                   log_fn, done_fn,
                   macro_flags: list = None,
                   similarity_threshold: float = 0.80,
                   use_jewelry_check: bool = True,
                   category: str = "귀걸이"):
    """
    ref_images  : [Path, ...]
    all_prompts : [(orig_idx, text), ...]
    → 기준이미지마다 output_dir/{img_stem}/ 서브폴더에 저장
    → 유사도 미달 파일은 이름 앞에 _X_ 접두사
    """
    if not SDK_AVAILABLE:
        log_fn("[오류] google-genai 패키지가 설치되지 않았습니다.\n  pip install google-genai")
        done_fn(False)
        return

    try:
        client = genai.Client(
            vertexai=True,
            project=project_id,
            location="global",
        )
    except Exception as e:
        log_fn(f"[오류] Vertex AI 클라이언트 초기화 실패: {e}")
        done_fn(False)
        return

    model_id = "gemini-3-pro-image-preview"
    output_dir.mkdir(parents=True, exist_ok=True)

    total_imgs = len(ref_images)

    for img_no, img_path in enumerate(ref_images, start=1):
        img_stem = img_path.stem
        log_fn(f"\n{'='*50}")
        log_fn(f"[기준이미지 {img_no}/{total_imgs}] {img_path.name}")

        # ── 기준이미지 이름으로 서브폴더 생성
        save_dir = output_dir / img_stem
        save_dir.mkdir(parents=True, exist_ok=True)
        log_fn(f"  저장 폴더: {save_dir}")

        prompts, indices, macro_num = _pick_prompts(
            all_prompts, macro_flags or [False] * len(all_prompts)
        )
        if prompts is None:
            log_fn("  [오류] Macro 필수 체크 항목이 없어 이 이미지를 건너뜁니다.")
            continue
        log_fn(f"  선택된 프롬프트 번호: {indices}")
        if macro_num:
            log_fn(f"  ✔ Macro 필수: #{macro_num}")
        log_fn(f"{'='*50}")

        try:
            img_bytes = img_path.read_bytes()
            suffix = img_path.suffix.lower()
            mime_map = {".jpg": "image/jpeg", ".jpeg": "image/jpeg",
                        ".png": "image/png", ".webp": "image/webp"}
            mime_type = mime_map.get(suffix, "image/jpeg")
        except Exception as e:
            log_fn(f"  [오류] 이미지 읽기 실패: {e}")
            continue

        for idx, prompt in enumerate(prompts, start=1):
            orig_num = indices[idx - 1]
            log_fn(f"\n  [프롬프트 {idx}/{len(prompts)}  ← 원본#{orig_num}] "
                   f"{prompt[:60]}{'...' if len(prompt) > 60 else ''}")

            try:
                response = client.models.generate_content(
                    model=model_id,
                    contents=[
                        types.Part.from_bytes(data=img_bytes, mime_type=mime_type),
                        prompt,
                    ],
                    config=types.GenerateContentConfig(
                        response_modalities=["IMAGE", "TEXT"],
                        image_config=types.ImageConfig(
                            aspect_ratio="2:3",
                            image_size="2K",
                        ),
                    ),
                )

                saved = False
                for part in response.candidates[0].content.parts:
                    if part.inline_data:
                        # 임시 저장
                        tmp_path = save_dir / f"{img_stem}_{idx}_tmp.png"
                        part.as_image().save(str(tmp_path))

                        # 주얼리 유사도 검사
                        if use_jewelry_check and JEWELRY_CHECK_AVAILABLE:
                            scores = compute_jewelry_similarity(img_path, tmp_path, category)
                            overall_pct = round(scores["overall"] * 100, 1)
                            color_pct   = round(scores["color"]   * 100, 1)
                            finish_pct  = round(scores["finish"]  * 100, 1)
                            size_pct    = round(scores["size"]    * 100, 1)
                            region_tag  = "영역감지✓" if scores["region_found"] else "전체이미지(fallback)"
                            passed = scores["overall"] >= similarity_threshold

                            tag = "✅ PASS" if passed else "❌ FAIL"
                            log_fn(f"  → [{region_tag}] 색상:{color_pct}%  유광무광:{finish_pct}%  "
                                   f"크기:{size_pct}%  │  종합:{overall_pct}%  {tag}")

                            out_name = (f"{img_stem}_{idx}.png" if passed
                                        else f"_X_{img_stem}_{idx}.png")
                        else:
                            out_name = f"{img_stem}_{idx}.png"

                        out_path = save_dir / out_name
                        tmp_path.rename(out_path)
                        log_fn(f"  → 저장 완료: {out_path.name}")
                        saved = True
                        break

                if not saved:
                    text_parts = [p.text for p in response.candidates[0].content.parts
                                  if hasattr(p, "text") and p.text]
                    log_fn(f"  [경고] 이미지 미생성. 모델 응답: {' '.join(text_parts)[:200]}")

            except Exception as e:
                log_fn(f"  [오류] 생성 실패: {e}")

            log_fn(f"  진행: {idx}/{len(prompts)}")

    log_fn(f"\n\n✓ 모든 작업 완료! 결과물 위치: {output_dir}")
    done_fn(True)


# ──────────────────────────────────────────────
#  GUI
# ──────────────────────────────────────────────
class App(TkinterDnD.Tk if DND_AVAILABLE else tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Vertex AI 이미지 자동 생성기  |  Nano Banana Pro")
        self.resizable(True, True)
        self.minsize(820, 780)

        cfg = load_config()

        style = ttk.Style(self)
        style.configure("Macro.TCheckbutton", foreground="#2a8c2a", font=("Malgun Gothic", 8, "bold"))

        # ── 상단 설정 프레임
        top = ttk.LabelFrame(self, text="설정", padding=10)
        top.pack(fill="x", padx=12, pady=(12, 4))

        ttk.Label(top, text="GCP Project ID:").grid(row=0, column=0, sticky="w")
        self.var_project = tk.StringVar(value=cfg.get("project_id", ""))
        ttk.Entry(top, textvariable=self.var_project, width=40).grid(row=0, column=1, sticky="ew", padx=(6, 0))

        ttk.Label(top, text="출력 폴더:").grid(row=1, column=0, sticky="w", pady=(6, 0))
        self.var_outdir = tk.StringVar(value=cfg.get("output_dir", str(Path.home() / "vertex_output")))
        ttk.Entry(top, textvariable=self.var_outdir, width=40).grid(row=1, column=1, sticky="ew", padx=(6, 0), pady=(6, 0))
        ttk.Button(top, text="폴더 선택", command=self._pick_outdir).grid(row=1, column=2, padx=6, pady=(6, 0))

        # ── 주얼리 유사도 검수 옵션
        check_row = ttk.Frame(top)
        check_row.grid(row=2, column=0, columnspan=3, sticky="w", pady=(8, 0))

        self.var_use_check = tk.BooleanVar(value=cfg.get("use_jewelry_check", True))
        check_status = "사용 가능" if JEWELRY_CHECK_AVAILABLE else "미설치 (pip install opencv-python mediapipe)"
        chk = ttk.Checkbutton(check_row, text=f"주얼리 유사도 검수  [{check_status}]",
                               variable=self.var_use_check)
        chk.pack(side="left")
        if not JEWELRY_CHECK_AVAILABLE:
            chk.config(state="disabled")
            self.var_use_check.set(False)

        ttk.Label(check_row, text="   임계값:").pack(side="left")
        self.var_threshold = tk.IntVar(value=cfg.get("similarity_threshold", 80))
        self._threshold_label = ttk.Label(check_row, text=f"{self.var_threshold.get()}%", width=4)
        slider = ttk.Scale(check_row, from_=50, to=99, orient="horizontal",
                           variable=self.var_threshold, length=160,
                           command=lambda v: self._threshold_label.config(text=f"{int(float(v))}%"))
        slider.pack(side="left", padx=(4, 2))
        self._threshold_label.pack(side="left")
        ttk.Label(check_row, text="  ※ 미만 파일은 _X_ 접두사로 저장",
                  foreground="gray").pack(side="left")

        top.columnconfigure(1, weight=1)

        # ── 기준 이미지 프레임
        img_frame = ttk.LabelFrame(self, text="기준 이미지 (복수 선택 · 드래그 앤 드롭 가능)", padding=10)
        img_frame.pack(fill="x", padx=12, pady=4)

        self.img_listbox = tk.Listbox(img_frame, height=5, selectmode=tk.EXTENDED)
        self.img_listbox.pack(fill="x", side="left", expand=True)

        img_btn_frame = ttk.Frame(img_frame)
        img_btn_frame.pack(side="left", padx=(8, 0))
        ttk.Button(img_btn_frame, text="이미지 추가", command=self._add_images).pack(fill="x", pady=2)
        ttk.Button(img_btn_frame, text="선택 삭제",   command=self._remove_images).pack(fill="x", pady=2)
        ttk.Button(img_btn_frame, text="전체 삭제",   command=self._clear_images).pack(fill="x", pady=2)

        self._img_paths: list = []

        if DND_AVAILABLE:
            self.img_listbox.drop_target_register(DND_FILES)
            self.img_listbox.dnd_bind("<<Drop>>", self._on_image_drop)
        else:
            ttk.Label(img_frame, text="※ 드래그 앤 드롭: pip install tkinterdnd2",
                      foreground="gray").pack(side="bottom", anchor="w", pady=(4, 0))

        # ── 프롬프트 탭 프레임
        pf = ttk.LabelFrame(self, text="프롬프트 목록 (카테고리별)", padding=10)
        pf.pack(fill="both", expand=True, padx=12, pady=4)

        self.notebook = ttk.Notebook(pf)
        self.notebook.pack(fill="both", expand=True)

        self._prompts: dict = {cat: [] for cat in CATEGORIES}
        self._prompt_frames: dict = {cat: [] for cat in CATEGORIES}
        self._prompt_canvases: dict = {}
        self._prompt_inners: dict = {}
        self._canvas_windows: dict = {}
        self._prompt_inputs: dict = {}
        self._prompt_macro_flags: dict = {cat: [] for cat in CATEGORIES}

        saved_prompts_all = cfg.get("prompts", {})
        if not isinstance(saved_prompts_all, dict):
            saved_prompts_all = {}

        for cat in CATEGORIES:
            tab = ttk.Frame(self.notebook, padding=6)
            self.notebook.add(tab, text=f"  {cat}  ")
            self._build_prompt_tab(tab, cat)

            saved = saved_prompts_all.get(cat, [])
            if isinstance(saved, list):
                for item in saved:
                    if isinstance(item, dict):
                        self._add_prompt_item(cat, item.get("text", ""), item.get("macro", False))
                    else:
                        self._add_prompt_item(cat, item)
            elif isinstance(saved, str) and saved:
                for p in [ln.strip() for ln in saved.splitlines() if ln.strip()]:
                    self._add_prompt_item(cat, p)

        # ── 실행 버튼
        btn_frame = ttk.Frame(self)
        btn_frame.pack(fill="x", padx=12, pady=4)

        self.btn_run = ttk.Button(btn_frame, text="▶  생성 시작", command=self._start,
                                  style="Accent.TButton")
        self.btn_run.pack(side="left", ipadx=20, ipady=4)

        ttk.Button(btn_frame, text="설정 저장",  command=self._save_cfg).pack(side="left", padx=8)
        ttk.Button(btn_frame, text="로그 지우기", command=self._clear_log).pack(side="right")

        # ── 로그
        log_frame = ttk.LabelFrame(self, text="실행 로그", padding=10)
        log_frame.pack(fill="both", expand=True, padx=12, pady=(4, 12))

        self.log_box = scrolledtext.ScrolledText(log_frame, height=10, state="disabled",
                                                  bg="#1e1e1e", fg="#d4d4d4",
                                                  font=("Consolas", 9))
        self.log_box.pack(fill="both", expand=True)

        self._running = False

    # ── 탭 내부 UI 구성
    def _build_prompt_tab(self, tab, cat):
        list_container = ttk.Frame(tab)
        list_container.pack(fill="both", expand=True)

        canvas = tk.Canvas(list_container, highlightthickness=0, height=130)
        scrollbar = ttk.Scrollbar(list_container, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=scrollbar.set)

        scrollbar.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)

        inner = ttk.Frame(canvas)
        cw = canvas.create_window((0, 0), window=inner, anchor="nw")

        inner.bind("<Configure>", lambda e, c=canvas: c.configure(scrollregion=c.bbox("all")))
        canvas.bind("<Configure>", lambda e, c=canvas, w=cw: c.itemconfig(w, width=e.width))
        canvas.bind("<MouseWheel>", lambda e, c=canvas: c.yview_scroll(-1 * (e.delta // 120), "units"))

        self._prompt_canvases[cat] = canvas
        self._prompt_inners[cat] = inner
        self._canvas_windows[cat] = cw

        input_frame = ttk.Frame(tab)
        input_frame.pack(fill="x", pady=(6, 0))

        ttk.Label(input_frame, text="새 프롬프트 입력:").pack(anchor="w")
        prompt_input = scrolledtext.ScrolledText(
            input_frame, height=4, wrap="word", font=("Malgun Gothic", 10)
        )
        prompt_input.pack(fill="x")
        self._prompt_inputs[cat] = prompt_input

        btn_row = ttk.Frame(input_frame)
        btn_row.pack(fill="x", pady=(4, 0))
        ttk.Button(btn_row, text="+ 추가",
                   command=lambda c=cat: self._add_prompt(c)).pack(side="left", ipadx=10)
        ttk.Button(btn_row, text="전체 삭제",
                   command=lambda c=cat: self._clear_prompts(c)).pack(side="left", padx=8)

    def _current_cat(self):
        idx = self.notebook.index(self.notebook.select())
        return CATEGORIES[idx]

    def _add_prompt(self, cat):
        text = self._prompt_inputs[cat].get("1.0", "end-1c").strip()
        if not text:
            return
        self._add_prompt_item(cat, text)
        self._prompt_inputs[cat].delete("1.0", tk.END)

    def _add_prompt_item(self, cat, text: str, macro: bool = False):
        idx = len(self._prompts[cat])
        self._prompts[cat].append(text)

        inner = self._prompt_inners[cat]
        item_frame = ttk.Frame(inner, relief="groove", padding=6)
        item_frame.pack(fill="x", padx=4, pady=3)
        self._prompt_frames[cat].append(item_frame)

        macro_var = tk.BooleanVar(value=macro)
        self._prompt_macro_flags[cat].append(macro_var)
        chk = ttk.Checkbutton(item_frame, text="Macro\n필수",
                               variable=macro_var,
                               style="Macro.TCheckbutton")
        chk.pack(side="right", padx=(6, 0))

        btn = ttk.Button(item_frame, text="삭제",
                         command=lambda f=item_frame, c=cat: self._remove_prompt(c, f))
        btn.pack(side="right")

        preview = text[:100] + ("..." if len(text) > 100 else "")
        lbl = ttk.Label(item_frame, text=f"[{idx + 1}]  {preview}",
                        wraplength=480, justify="left")
        lbl.pack(side="left", fill="x", expand=True)

    def _remove_prompt(self, cat, frame):
        idx = self._prompt_frames[cat].index(frame)
        self._prompts[cat].pop(idx)
        self._prompt_frames[cat].pop(idx)
        self._prompt_macro_flags[cat].pop(idx)
        frame.destroy()
        self._renumber_prompts(cat)

    def _renumber_prompts(self, cat):
        for i, frame in enumerate(self._prompt_frames[cat]):
            for child in frame.winfo_children():
                if isinstance(child, ttk.Label):
                    text = self._prompts[cat][i]
                    preview = text[:100] + ("..." if len(text) > 100 else "")
                    child.config(text=f"[{i + 1}]  {preview}")
                    break

    def _clear_prompts(self, cat):
        for frame in self._prompt_frames[cat]:
            frame.destroy()
        self._prompts[cat].clear()
        self._prompt_frames[cat].clear()
        self._prompt_macro_flags[cat].clear()

    def _add_images(self):
        files = filedialog.askopenfilenames(
            title="기준 이미지 선택",
            filetypes=[("이미지", "*.jpg *.jpeg *.png *.webp"), ("모든 파일", "*.*")]
        )
        for f in files:
            self._add_image_path(Path(f))

    def _add_image_path(self, p: Path):
        if p not in self._img_paths and p.suffix.lower() in (".jpg", ".jpeg", ".png", ".webp"):
            self._img_paths.append(p)
            self.img_listbox.insert(tk.END, p.name)

    def _on_image_drop(self, event):
        raw = event.data
        bracketed = re.findall(r'\{([^}]+)\}', raw)
        remainder = re.sub(r'\{[^}]+\}', '', raw).split()
        for p in bracketed + remainder:
            self._add_image_path(Path(p.strip()))

    def _remove_images(self):
        for i in reversed(self.img_listbox.curselection()):
            self.img_listbox.delete(i)
            self._img_paths.pop(i)

    def _clear_images(self):
        self.img_listbox.delete(0, tk.END)
        self._img_paths.clear()

    def _pick_outdir(self):
        d = filedialog.askdirectory(title="출력 폴더 선택")
        if d:
            self.var_outdir.set(d)

    def _save_cfg(self):
        prompts_data = {}
        for cat in CATEGORIES:
            prompts_data[cat] = [
                {"text": text, "macro": self._prompt_macro_flags[cat][i].get()}
                for i, text in enumerate(self._prompts[cat])
            ]
        save_config({
            "project_id":         self.var_project.get().strip(),
            "output_dir":         self.var_outdir.get().strip(),
            "prompts":            prompts_data,
            "use_jewelry_check":  self.var_use_check.get(),
            "similarity_threshold": self.var_threshold.get(),
        })
        messagebox.showinfo("저장 완료", "설정이 저장되었습니다.")

    def _log(self, msg: str):
        self.log_box.config(state="normal")
        self.log_box.insert(tk.END, msg + "\n")
        self.log_box.see(tk.END)
        self.log_box.config(state="disabled")

    def _clear_log(self):
        self.log_box.config(state="normal")
        self.log_box.delete("1.0", tk.END)
        self.log_box.config(state="disabled")

    def _start(self):
        if self._running:
            return

        project_id = self.var_project.get().strip()
        if not project_id:
            messagebox.showerror("오류", "GCP Project ID를 입력해주세요.")
            return

        if not self._img_paths:
            messagebox.showerror("오류", "기준 이미지를 하나 이상 추가해주세요.")
            return

        cat = self._current_cat()
        all_prompts = [(i, p) for i, p in enumerate(self._prompts[cat]) if p.strip()]
        if not all_prompts:
            messagebox.showerror("오류", f"[{cat}] 탭에 프롬프트를 하나 이상 추가해주세요.")
            return

        macro_flags = [self._prompt_macro_flags[cat][i].get() for i, _ in all_prompts]

        if len(all_prompts) > 10 and not any(macro_flags):
            messagebox.showerror(
                "오류",
                "Macro 필수로 체크된 프롬프트가 없습니다.\n"
                "최소 1개 이상의 프롬프트에 'Macro 필수'를 체크해주세요."
            )
            return

        pick_count     = min(10, len(all_prompts))
        output_dir     = Path(self.var_outdir.get().strip())
        use_check      = self.var_use_check.get() and JEWELRY_CHECK_AVAILABLE
        threshold      = self.var_threshold.get() / 100.0

        self._running = True
        self.btn_run.config(state="disabled", text="⏳ 생성 중...")
        self._log(f"[시작] {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        self._log(f"카테고리: {cat}")
        self._log(f"프로젝트: {project_id}")
        self._log(f"전체 프롬프트: {len(all_prompts)}개  →  이미지마다 {pick_count}개 랜덤 선별")
        self._log(f"이미지 수: {len(self._img_paths)}장 | 기준이미지별 서브폴더 저장")
        if use_check:
            self._log(f"주얼리 유사도 검수: 활성화  (임계값 {int(threshold * 100)}%  |  미만 → _X_ 접두사)")
            self._log(f"  항목: 색상 40%  +  유광/무광 45%  +  크기 15%")
        else:
            self._log("주얼리 유사도 검수: 비활성화")

        def _done(success):
            self._running = False
            self.btn_run.config(state="normal", text="▶  생성 시작")
            if success:
                messagebox.showinfo("완료", f"모든 이미지 생성이 완료되었습니다!\n\n저장 위치:\n{output_dir}")

        thread = threading.Thread(
            target=run_generation,
            args=(project_id, list(self._img_paths), all_prompts, output_dir,
                  lambda msg: self.after(0, self._log, msg),
                  lambda ok:  self.after(0, _done, ok)),
            kwargs={
                "macro_flags":        macro_flags,
                "similarity_threshold": threshold,
                "use_jewelry_check":  use_check,
                "category":           cat,
            },
            daemon=True,
        )
        thread.start()


if __name__ == "__main__":
    if not SDK_AVAILABLE:
        print("[경고] google-genai 패키지가 없습니다. 설치 후 실행하세요:")
        print("  pip install google-genai")
    if not DND_AVAILABLE:
        print("[안내] 드래그 앤 드롭을 사용하려면: pip install tkinterdnd2")
    if not JEWELRY_CHECK_AVAILABLE:
        print("[안내] 주얼리 유사도 검수를 사용하려면:")
        print("  pip install opencv-python mediapipe")

    app = App()
    app.mainloop()
