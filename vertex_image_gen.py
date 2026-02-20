import tkinter as tk
from tkinter import ttk, filedialog, scrolledtext, messagebox
import threading
import os
import re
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
def run_generation(project_id: str, ref_images: list,
                   prompts: list, output_dir: Path,
                   log_fn, done_fn):
    """
    ref_images : [A49.jpg, A50.jpg, ...]
    prompts    : [prompt1, prompt2, ...]
    출력 파일명 : A49_1.png, A49_2.png ...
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

    total = len(ref_images) * len(prompts)
    done = 0

    for img_path in ref_images:
        img_stem = img_path.stem
        log_fn(f"\n{'='*50}")
        log_fn(f"[기준이미지] {img_path.name}")
        log_fn(f"{'='*50}")

        try:
            img_bytes = img_path.read_bytes()
            suffix = img_path.suffix.lower()
            mime_map = {".jpg": "image/jpeg", ".jpeg": "image/jpeg",
                        ".png": "image/png", ".webp": "image/webp"}
            mime_type = mime_map.get(suffix, "image/jpeg")
        except Exception as e:
            log_fn(f"  [오류] 이미지 읽기 실패: {e}")
            done += len(prompts)
            continue

        for idx, prompt in enumerate(prompts, start=1):
            log_fn(f"\n  [프롬프트 {idx}/{len(prompts)}] {prompt[:60]}{'...' if len(prompt)>60 else ''}")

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
                        out_name = f"{img_stem}_{idx}.png"
                        out_path = output_dir / out_name
                        image = part.as_image()
                        image.save(str(out_path))
                        log_fn(f"  → 저장 완료: {out_path}")
                        saved = True
                        break

                if not saved:
                    text_parts = [p.text for p in response.candidates[0].content.parts if hasattr(p, "text") and p.text]
                    log_fn(f"  [경고] 이미지 미생성. 모델 응답: {' '.join(text_parts)[:200]}")

            except Exception as e:
                log_fn(f"  [오류] 생성 실패: {e}")

            done += 1
            log_fn(f"  진행: {done}/{total}")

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
        self.minsize(820, 750)

        cfg = load_config()

        # ── 상단 설정 프레임
        top = ttk.LabelFrame(self, text="설정", padding=10)
        top.pack(fill="x", padx=12, pady=(12, 4))

        ttk.Label(top, text="GCP Project ID:").grid(row=0, column=0, sticky="w")
        self.var_project = tk.StringVar(value=cfg.get("project_id", ""))
        ttk.Entry(top, textvariable=self.var_project, width=40).grid(row=0, column=1, sticky="ew", padx=(6,0))

        ttk.Label(top, text="출력 폴더:").grid(row=1, column=0, sticky="w", pady=(6,0))
        self.var_outdir = tk.StringVar(value=cfg.get("output_dir", str(Path.home() / "vertex_output")))
        ttk.Entry(top, textvariable=self.var_outdir, width=40).grid(row=1, column=1, sticky="ew", padx=(6,0), pady=(6,0))
        ttk.Button(top, text="폴더 선택", command=self._pick_outdir).grid(row=1, column=2, padx=6, pady=(6,0))
        top.columnconfigure(1, weight=1)

        # ── 기준 이미지 프레임
        img_frame = ttk.LabelFrame(self, text="기준 이미지 (복수 선택 · 드래그 앤 드롭 가능)", padding=10)
        img_frame.pack(fill="x", padx=12, pady=4)

        self.img_listbox = tk.Listbox(img_frame, height=5, selectmode=tk.EXTENDED)
        self.img_listbox.pack(fill="x", side="left", expand=True)

        img_btn_frame = ttk.Frame(img_frame)
        img_btn_frame.pack(side="left", padx=(8,0))
        ttk.Button(img_btn_frame, text="이미지 추가", command=self._add_images).pack(fill="x", pady=2)
        ttk.Button(img_btn_frame, text="선택 삭제",  command=self._remove_images).pack(fill="x", pady=2)
        ttk.Button(img_btn_frame, text="전체 삭제",  command=self._clear_images).pack(fill="x", pady=2)

        self._img_paths: list = []

        # 드래그 앤 드롭 설정
        if DND_AVAILABLE:
            self.img_listbox.drop_target_register(DND_FILES)
            self.img_listbox.dnd_bind("<<Drop>>", self._on_image_drop)
        else:
            # tkinterdnd2 없을 때 안내 레이블
            ttk.Label(img_frame,
                      text="※ 드래그 앤 드롭: pip install tkinterdnd2",
                      foreground="gray").pack(side="bottom", anchor="w", pady=(4,0))

        # ── 프롬프트 탭 프레임
        pf = ttk.LabelFrame(self, text="프롬프트 목록 (카테고리별)", padding=10)
        pf.pack(fill="both", expand=True, padx=12, pady=4)

        self.notebook = ttk.Notebook(pf)
        self.notebook.pack(fill="both", expand=True)

        # 카테고리별 데이터 저장소
        self._prompts: dict = {cat: [] for cat in CATEGORIES}
        self._prompt_frames: dict = {cat: [] for cat in CATEGORIES}
        self._prompt_canvases: dict = {}
        self._prompt_inners: dict = {}
        self._canvas_windows: dict = {}
        self._prompt_inputs: dict = {}

        saved_prompts_all = cfg.get("prompts", {})
        # 구버전 호환: prompts가 list나 str이면 dict로 변환
        if not isinstance(saved_prompts_all, dict):
            saved_prompts_all = {}

        for cat in CATEGORIES:
            tab = ttk.Frame(self.notebook, padding=6)
            self.notebook.add(tab, text=f"  {cat}  ")
            self._build_prompt_tab(tab, cat)

            # 저장된 프롬프트 복원
            saved = saved_prompts_all.get(cat, [])
            if isinstance(saved, list):
                for p in saved:
                    self._add_prompt_item(cat, p)
            elif isinstance(saved, str) and saved:
                for p in [ln.strip() for ln in saved.splitlines() if ln.strip()]:
                    self._add_prompt_item(cat, p)

        # ── 실행 버튼
        btn_frame = ttk.Frame(self)
        btn_frame.pack(fill="x", padx=12, pady=4)

        self.btn_run = ttk.Button(btn_frame, text="▶  생성 시작", command=self._start,
                                  style="Accent.TButton")
        self.btn_run.pack(side="left", ipadx=20, ipady=4)

        ttk.Button(btn_frame, text="설정 저장", command=self._save_cfg).pack(side="left", padx=8)
        ttk.Button(btn_frame, text="로그 지우기", command=self._clear_log).pack(side="right")

        # ── 로그
        log_frame = ttk.LabelFrame(self, text="실행 로그", padding=10)
        log_frame.pack(fill="both", expand=True, padx=12, pady=(4,12))

        self.log_box = scrolledtext.ScrolledText(log_frame, height=10, state="disabled",
                                                 bg="#1e1e1e", fg="#d4d4d4",
                                                 font=("Consolas", 9))
        self.log_box.pack(fill="both", expand=True)

        self._running = False

    # ── 탭 내부 UI 구성
    def _build_prompt_tab(self, tab, cat):
        # 목록 영역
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
        canvas.bind("<MouseWheel>", lambda e, c=canvas: c.yview_scroll(-1*(e.delta//120), "units"))

        self._prompt_canvases[cat] = canvas
        self._prompt_inners[cat] = inner
        self._canvas_windows[cat] = cw

        # 입력 영역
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

    # ── 현재 선택된 탭 카테고리
    def _current_cat(self):
        idx = self.notebook.index(self.notebook.select())
        return CATEGORIES[idx]

    # ── 프롬프트 추가
    def _add_prompt(self, cat):
        text = self._prompt_inputs[cat].get("1.0", "end-1c").strip()
        if not text:
            return
        self._add_prompt_item(cat, text)
        self._prompt_inputs[cat].delete("1.0", tk.END)

    def _add_prompt_item(self, cat, text: str):
        idx = len(self._prompts[cat])
        self._prompts[cat].append(text)

        inner = self._prompt_inners[cat]
        item_frame = ttk.Frame(inner, relief="groove", padding=6)
        item_frame.pack(fill="x", padx=4, pady=3)
        self._prompt_frames[cat].append(item_frame)

        preview = text[:100] + ("..." if len(text) > 100 else "")
        lbl = ttk.Label(item_frame, text=f"[{idx+1}]  {preview}",
                        wraplength=520, justify="left")
        lbl.pack(side="left", fill="x", expand=True)

        btn = ttk.Button(item_frame, text="삭제",
                         command=lambda f=item_frame, c=cat: self._remove_prompt(c, f))
        btn.pack(side="right")

    def _remove_prompt(self, cat, frame):
        idx = self._prompt_frames[cat].index(frame)
        self._prompts[cat].pop(idx)
        self._prompt_frames[cat].pop(idx)
        frame.destroy()
        self._renumber_prompts(cat)

    def _renumber_prompts(self, cat):
        for i, frame in enumerate(self._prompt_frames[cat]):
            for child in frame.winfo_children():
                if isinstance(child, ttk.Label):
                    text = self._prompts[cat][i]
                    preview = text[:100] + ("..." if len(text) > 100 else "")
                    child.config(text=f"[{i+1}]  {preview}")
                    break

    def _clear_prompts(self, cat):
        for frame in self._prompt_frames[cat]:
            frame.destroy()
        self._prompts[cat].clear()
        self._prompt_frames[cat].clear()

    # ── 이미지 관련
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
        # 드롭된 파일 경로 파싱 (공백 포함 경로는 {} 로 감싸짐)
        raw = event.data
        paths = []
        # {} 로 감싸진 경로 처리
        import re
        bracketed = re.findall(r'\{([^}]+)\}', raw)
        remainder = re.sub(r'\{[^}]+\}', '', raw).split()
        paths = [p for p in bracketed] + remainder
        for p in paths:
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

    # ── 설정 저장
    def _save_cfg(self):
        save_config({
            "project_id": self.var_project.get().strip(),
            "output_dir": self.var_outdir.get().strip(),
            "prompts": {cat: self._prompts[cat] for cat in CATEGORIES},
        })
        messagebox.showinfo("저장 완료", "설정이 저장되었습니다.")

    # ── 로그
    def _log(self, msg: str):
        self.log_box.config(state="normal")
        self.log_box.insert(tk.END, msg + "\n")
        self.log_box.see(tk.END)
        self.log_box.config(state="disabled")

    def _clear_log(self):
        self.log_box.config(state="normal")
        self.log_box.delete("1.0", tk.END)
        self.log_box.config(state="disabled")

    # ── 실행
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
        prompts = [p for p in self._prompts[cat] if p.strip()]
        if not prompts:
            messagebox.showerror("오류", f"[{cat}] 탭에 프롬프트를 하나 이상 추가해주세요.")
            return

        output_dir = Path(self.var_outdir.get().strip())

        self._running = True
        self.btn_run.config(state="disabled", text="⏳ 생성 중...")
        self._log(f"[시작] {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        self._log(f"카테고리: {cat}")
        self._log(f"프로젝트: {project_id}")
        self._log(f"이미지 수: {len(self._img_paths)}장 | 프롬프트 수: {len(prompts)}개")
        self._log(f"총 생성 예정: {len(self._img_paths) * len(prompts)}장")

        def _done(success):
            self._running = False
            self.btn_run.config(state="normal", text="▶  생성 시작")
            if success:
                messagebox.showinfo("완료", f"모든 이미지 생성이 완료되었습니다!\n\n저장 위치:\n{output_dir}")

        thread = threading.Thread(
            target=run_generation,
            args=(project_id, list(self._img_paths), prompts, output_dir,
                  lambda msg: self.after(0, self._log, msg),
                  lambda ok: self.after(0, _done, ok)),
            daemon=True,
        )
        thread.start()


if __name__ == "__main__":
    if not SDK_AVAILABLE:
        print("[경고] google-genai 패키지가 없습니다. 설치 후 실행하세요:")
        print("  pip install google-genai")
    if not DND_AVAILABLE:
        print("[안내] 드래그 앤 드롭을 사용하려면: pip install tkinterdnd2")

    app = App()
    app.mainloop()
