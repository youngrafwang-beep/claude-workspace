import tkinter as tk
from tkinter import filedialog, messagebox, ttk, scrolledtext
from tkinterdnd2 import TkinterDnD
import json
import os
from pathlib import Path


class JSONLCreatorApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Vertex AI JSONL 생성기")
        self.root.geometry("900x700")

        # 데이터 저장
        self.models = []  # 모델명 리스트 (예: ["A49", "B23"])
        self.prompt_templates = {
            "A": [],  # 귀걸이 프롬프트 리스트
            "B": [],  # 반지 프롬프트 리스트
            "C": [],  # 팔찌 프롬프트 리스트
            "D": []   # 목걸이 프롬프트 리스트
        }

        self.setup_ui()

    def setup_ui(self):
        # 메인 컨테이너 (좌우 분할)
        main_container = tk.PanedWindow(self.root, orient=tk.HORIZONTAL)
        main_container.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # === 왼쪽 영역: 모델명 관리 ===
        left_frame = tk.Frame(main_container)
        main_container.add(left_frame, width=350)

        tk.Label(left_frame, text="모델명 관리",
                font=("맑은 고딕", 14, "bold")).pack(pady=(0, 10))

        # 모델명 입력 영역
        model_input_frame = tk.LabelFrame(left_frame, text="모델명 추가",
                                         font=("맑은 고딕", 10), padx=10, pady=10)
        model_input_frame.pack(fill=tk.X, pady=(0, 10))

        tk.Label(model_input_frame, text="형식: A00~A99, B00~B99, C00~C99, D00~D99",
                fg="gray", font=("맑은 고딕", 8)).pack(anchor=tk.W)

        input_row = tk.Frame(model_input_frame)
        input_row.pack(fill=tk.X, pady=(5, 0))

        self.model_entry = tk.Entry(input_row, font=("맑은 고딕", 11))
        self.model_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 5))
        self.model_entry.bind('<Return>', lambda e: self.add_model())

        tk.Button(input_row, text="➕ 추가", command=self.add_model,
                 bg="#4CAF50", fg="white", cursor="hand2").pack(side=tk.LEFT)

        # 모델명 리스트 영역
        list_frame = tk.LabelFrame(left_frame, text="등록된 모델명",
                                   font=("맑은 고딕", 10), padx=10, pady=10)
        list_frame.pack(fill=tk.BOTH, expand=True)

        # 리스트박스 + 스크롤바
        list_container = tk.Frame(list_frame)
        list_container.pack(fill=tk.BOTH, expand=True)

        scrollbar = tk.Scrollbar(list_container)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        self.model_listbox = tk.Listbox(list_container,
                                        yscrollcommand=scrollbar.set,
                                        font=("맑은 고딕", 11))
        self.model_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.config(command=self.model_listbox.yview)

        # 삭제 버튼
        tk.Button(list_frame, text="➖ 선택 삭제", command=self.remove_model,
                 bg="#f44336", fg="white", cursor="hand2").pack(fill=tk.X, pady=(5, 0))

        # === 오른쪽 영역: 프롬프트 템플릿 관리 ===
        right_frame = tk.Frame(main_container)
        main_container.add(right_frame)

        tk.Label(right_frame, text="프롬프트 템플릿 관리",
                font=("맑은 고딕", 14, "bold")).pack(pady=(0, 10))

        # 탭 생성
        self.notebook = ttk.Notebook(right_frame)
        self.notebook.pack(fill=tk.BOTH, expand=True)

        # A, B, C, D 탭 생성
        self.prompt_tabs = {}
        for category, name in [("A", "귀걸이"), ("B", "반지"),
                              ("C", "팔찌"), ("D", "목걸이")]:
            tab = self.create_prompt_tab(category, name)
            self.prompt_tabs[category] = tab
            self.notebook.add(tab, text=f"{category} - {name}")

        # === 하단: JSONL 생성 버튼 ===
        bottom_frame = tk.Frame(self.root, padx=10, pady=10)
        bottom_frame.pack(fill=tk.X, side=tk.BOTTOM)

        tk.Button(bottom_frame, text="📄 JSONL 파일 생성",
                 command=self.generate_jsonl,
                 font=("맑은 고딕", 14, "bold"),
                 bg="#FF5722", fg="white",
                 cursor="hand2", height=2).pack(fill=tk.X)

    def create_prompt_tab(self, category, name):
        """프롬프트 관리 탭 생성"""
        tab_frame = tk.Frame(self.notebook)

        # 프롬프트 추가 버튼
        btn_frame = tk.Frame(tab_frame)
        btn_frame.pack(fill=tk.X, padx=10, pady=10)

        tk.Button(btn_frame, text="➕ 프롬프트 추가",
                 command=lambda: self.add_prompt(category),
                 bg="#2196F3", fg="white", cursor="hand2").pack(side=tk.LEFT, padx=(0, 5))

        tk.Button(btn_frame, text="✏️ 선택 수정",
                 command=lambda: self.edit_prompt(category),
                 bg="#FF9800", fg="white", cursor="hand2").pack(side=tk.LEFT, padx=(0, 5))

        tk.Button(btn_frame, text="➖ 선택 삭제",
                 command=lambda: self.delete_prompt(category),
                 bg="#f44336", fg="white", cursor="hand2").pack(side=tk.LEFT)

        # 프롬프트 리스트
        list_container = tk.Frame(tab_frame)
        list_container.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 10))

        scrollbar = tk.Scrollbar(list_container)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        listbox = tk.Listbox(list_container,
                            yscrollcommand=scrollbar.set,
                            font=("맑은 고딕", 10))
        listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.config(command=listbox.yview)

        # 리스트박스 저장
        tab_frame.listbox = listbox

        return tab_frame

    def add_model(self):
        """모델명 추가"""
        model = self.model_entry.get().strip().upper()

        if not model:
            messagebox.showwarning("경고", "모델명을 입력하세요.")
            return

        # 형식 검증 (A00~D99)
        if len(model) != 3:
            messagebox.showerror("오류", "모델명은 3자리여야 합니다. (예: A49, B23)")
            return

        if model[0] not in ['A', 'B', 'C', 'D']:
            messagebox.showerror("오류", "모델명은 A, B, C, D로 시작해야 합니다.")
            return

        if not model[1:].isdigit() or int(model[1:]) > 99:
            messagebox.showerror("오류", "숫자는 00~99 범위여야 합니다.")
            return

        # 중복 체크
        if model in self.models:
            messagebox.showwarning("경고", "이미 등록된 모델명입니다.")
            return

        # 추가
        self.models.append(model)
        self.model_listbox.insert(tk.END, model)
        self.model_entry.delete(0, tk.END)

    def remove_model(self):
        """선택된 모델명 삭제"""
        selection = self.model_listbox.curselection()
        if not selection:
            messagebox.showwarning("경고", "삭제할 모델을 선택하세요.")
            return

        idx = selection[0]
        model = self.models[idx]

        # 확인
        if messagebox.askyesno("확인", f"'{model}'을(를) 삭제하시겠습니까?"):
            del self.models[idx]
            self.model_listbox.delete(idx)

    def add_prompt(self, category):
        """프롬프트 추가"""
        # 입력 창
        dialog = tk.Toplevel(self.root)
        dialog.title(f"프롬프트 추가 - {category}")
        dialog.geometry("700x500")
        dialog.transient(self.root)
        dialog.grab_set()

        tk.Label(dialog, text="프롬프트 텍스트를 입력하세요:",
                font=("맑은 고딕", 11, "bold")).pack(padx=10, pady=(10, 5))

        text_area = scrolledtext.ScrolledText(dialog,
                                              font=("맑은 고딕", 10),
                                              wrap=tk.WORD)
        text_area.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 10))

        def save_prompt():
            prompt_text = text_area.get("1.0", tk.END).strip()
            if not prompt_text:
                messagebox.showwarning("경고", "프롬프트를 입력하세요.")
                return

            self.prompt_templates[category].append(prompt_text)
            listbox = self.prompt_tabs[category].listbox

            # 미리보기 (첫 50자)
            preview = prompt_text[:50] + "..." if len(prompt_text) > 50 else prompt_text
            listbox.insert(tk.END, f"[{len(self.prompt_templates[category])}] {preview}")

            dialog.destroy()

        tk.Button(dialog, text="💾 저장", command=save_prompt,
                 bg="#4CAF50", fg="white", font=("맑은 고딕", 11),
                 cursor="hand2").pack(fill=tk.X, padx=10, pady=(0, 10))

    def edit_prompt(self, category):
        """선택된 프롬프트 수정"""
        listbox = self.prompt_tabs[category].listbox
        selection = listbox.curselection()

        if not selection:
            messagebox.showwarning("경고", "수정할 프롬프트를 선택하세요.")
            return

        idx = selection[0]
        current_prompt = self.prompt_templates[category][idx]

        # 수정 창
        dialog = tk.Toplevel(self.root)
        dialog.title(f"프롬프트 수정 - {category}")
        dialog.geometry("700x500")
        dialog.transient(self.root)
        dialog.grab_set()

        tk.Label(dialog, text="프롬프트 텍스트를 수정하세요:",
                font=("맑은 고딕", 11, "bold")).pack(padx=10, pady=(10, 5))

        text_area = scrolledtext.ScrolledText(dialog,
                                              font=("맑은 고딕", 10),
                                              wrap=tk.WORD)
        text_area.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 10))
        text_area.insert("1.0", current_prompt)

        def save_edit():
            new_prompt = text_area.get("1.0", tk.END).strip()
            if not new_prompt:
                messagebox.showwarning("경고", "프롬프트를 입력하세요.")
                return

            self.prompt_templates[category][idx] = new_prompt

            # 리스트박스 업데이트
            preview = new_prompt[:50] + "..." if len(new_prompt) > 50 else new_prompt
            listbox.delete(idx)
            listbox.insert(idx, f"[{idx + 1}] {preview}")
            listbox.selection_set(idx)

            dialog.destroy()

        tk.Button(dialog, text="💾 저장", command=save_edit,
                 bg="#4CAF50", fg="white", font=("맑은 고딕", 11),
                 cursor="hand2").pack(fill=tk.X, padx=10, pady=(0, 10))

    def delete_prompt(self, category):
        """선택된 프롬프트 삭제"""
        listbox = self.prompt_tabs[category].listbox
        selection = listbox.curselection()

        if not selection:
            messagebox.showwarning("경고", "삭제할 프롬프트를 선택하세요.")
            return

        idx = selection[0]

        if messagebox.askyesno("확인", "선택한 프롬프트를 삭제하시겠습니까?"):
            del self.prompt_templates[category][idx]
            listbox.delete(idx)

            # 리스트 번호 재정렬
            listbox.delete(0, tk.END)
            for i, prompt in enumerate(self.prompt_templates[category], 1):
                preview = prompt[:50] + "..." if len(prompt) > 50 else prompt
                listbox.insert(tk.END, f"[{i}] {preview}")

    def generate_jsonl(self):
        """JSONL 파일 생성"""
        if not self.models:
            messagebox.showwarning("경고", "최소 1개 이상의 모델명을 추가하세요.")
            return

        # 모델별로 해당하는 프롬프트 확인
        total_lines = 0
        for model in self.models:
            category = model[0]
            prompts = self.prompt_templates[category]

            if not prompts:
                messagebox.showerror("오류",
                    f"모델 '{model}'에 해당하는 카테고리 '{category}'의 프롬프트가 없습니다.\n"
                    f"프롬프트를 추가해주세요.")
                return

            total_lines += len(prompts)

        # 저장 위치 선택
        filename = filedialog.asksaveasfilename(
            title="JSONL 파일 저장",
            defaultextension=".jsonl",
            filetypes=[("JSONL files", "*.jsonl"), ("All files", "*.*")]
        )

        if not filename:
            return

        try:
            with open(filename, 'w', encoding='utf-8') as f:
                for model in self.models:
                    category = model[0]
                    prompts = self.prompt_templates[category]

                    for prompt in prompts:
                        # JSONL 라인 생성
                        jsonl_entry = {
                            "request": {
                                "contents": [{
                                    "role": "user",
                                    "parts": [
                                        {
                                            "text": prompt
                                        },
                                        {
                                            "fileData": {
                                                "fileUri": f"gs://tiink/Model1photo/{model}.jpg",
                                                "mimeType": "image/jpeg"
                                            }
                                        }
                                    ]
                                }]
                            }
                        }

                        # 한 줄로 쓰기
                        f.write(json.dumps(jsonl_entry, ensure_ascii=False) + '\n')

            messagebox.showinfo("완료",
                f"JSONL 파일이 생성되었습니다!\n\n"
                f"모델 개수: {len(self.models)}개\n"
                f"총 라인 수: {total_lines}개\n"
                f"저장 위치: {filename}")

            # 파일 열기
            if messagebox.askyesno("파일 열기", "생성된 파일이 있는 폴더를 여시겠습니까?"):
                os.startfile(os.path.dirname(filename))

        except Exception as e:
            messagebox.showerror("오류", f"파일 생성 중 오류가 발생했습니다:\n\n{e}")


if __name__ == "__main__":
    root = TkinterDnD.Tk()
    app = JSONLCreatorApp(root)
    root.mainloop()
