import tkinter as tk
from tkinter import filedialog, messagebox, ttk, scrolledtext
from tkinterdnd2 import TkinterDnD
import json
import os
from pathlib import Path
import pickle


class JSONLCreatorApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Vertex AI JSONL 생성기")
        self.root.geometry("900x700")

        # 데이터 저장
        self.models = []  # 모델명 리스트
        self.prompt_templates = {
            "A": [],  # 귀걸이 프롬프트 리스트
            "B": [],  # 반지 프롬프트 리스트
            "C": [],  # 팔찌 프롬프트 리스트
            "D": []   # 목걸이 프롬프트 리스트
        }

        # 설정 파일 경로
        self.config_file = Path.home() / ".claude" / "jsonl_creator_config.pkl"

        # 이전 데이터 로드
        self.load_config()

        self.setup_ui()

    def load_config(self):
        """저장된 프롬프트 템플릿 불러오기"""
        if self.config_file.exists():
            try:
                with open(self.config_file, 'rb') as f:
                    saved_data = pickle.load(f)
                    self.prompt_templates = saved_data.get('prompt_templates', {
                        "A": [], "B": [], "C": [], "D": []
                    })
                print(f"이전 프롬프트 로드 완료: A={len(self.prompt_templates['A'])}, "
                      f"B={len(self.prompt_templates['B'])}, "
                      f"C={len(self.prompt_templates['C'])}, "
                      f"D={len(self.prompt_templates['D'])}")
            except Exception as e:
                print(f"설정 로드 실패: {e}")

    def save_config(self):
        """프롬프트 템플릿 저장"""
        try:
            self.config_file.parent.mkdir(parents=True, exist_ok=True)
            with open(self.config_file, 'wb') as f:
                pickle.dump({
                    'prompt_templates': self.prompt_templates
                }, f)
            print("프롬프트 저장 완료")
        except Exception as e:
            print(f"설정 저장 실패: {e}")

    def setup_ui(self):
        # 메인 컨테이너
        main_container = tk.PanedWindow(self.root, orient=tk.HORIZONTAL)
        main_container.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)

        # === 왼쪽: 모델명 관리 ===
        left_frame = tk.Frame(main_container)
        main_container.add(left_frame, width=350)

        tk.Label(left_frame, text="모델명 관리",
                font=("맑은 고딕", 14, "bold")).pack(pady=(0, 10))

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

        list_frame = tk.LabelFrame(left_frame, text="등록된 모델명",
                                   font=("맑은 고딕", 10), padx=10, pady=10)
        list_frame.pack(fill=tk.BOTH, expand=True)

        list_container = tk.Frame(list_frame)
        list_container.pack(fill=tk.BOTH, expand=True)

        scrollbar = tk.Scrollbar(list_container)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        self.model_listbox = tk.Listbox(list_container,
                                        yscrollcommand=scrollbar.set,
                                        font=("맑은 고딕", 11))
        self.model_listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.config(command=self.model_listbox.yview)

        tk.Button(list_frame, text="➖ 선택 삭제", command=self.remove_model,
                 bg="#f44336", fg="white", cursor="hand2").pack(fill=tk.X, pady=(5, 0))

        # === 오른쪽: 프롬프트 템플릿 관리 ===
        right_frame = tk.Frame(main_container)
        main_container.add(right_frame)

        tk.Label(right_frame, text="프롬프트 템플릿 관리",
                font=("맑은 고딕", 14, "bold")).pack(pady=(0, 10))

        self.notebook = ttk.Notebook(right_frame)
        self.notebook.pack(fill=tk.BOTH, expand=True)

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

        list_container = tk.Frame(tab_frame)
        list_container.pack(fill=tk.BOTH, expand=True, padx=10, pady=(0, 10))

        scrollbar = tk.Scrollbar(list_container)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        listbox = tk.Listbox(list_container,
                            yscrollcommand=scrollbar.set,
                            font=("맑은 고딕", 10))
        listbox.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.config(command=listbox.yview)

        tab_frame.listbox = listbox

        # 저장된 프롬프트를 리스트박스에 표시
        for i, prompt in enumerate(self.prompt_templates[category], 1):
            preview = prompt[:50] + "..." if len(prompt) > 50 else prompt
            listbox.insert(tk.END, f"[{i}] {preview}")

        return tab_frame

    def refresh_prompt_list(self, category):
        """프롬프트 리스트 새로고침"""
        listbox = self.prompt_tabs[category].listbox
        listbox.delete(0, tk.END)

        for i, prompt in enumerate(self.prompt_templates[category], 1):
            preview = prompt[:50] + "..." if len(prompt) > 50 else prompt
            listbox.insert(tk.END, f"[{i}] {preview}")

    def add_model(self):
        """모델명 추가"""
        model = self.model_entry.get().strip().upper()

        if not model:
            messagebox.showwarning("경고", "모델명을 입력하세요.")
            return

        if len(model) != 3:
            messagebox.showerror("오류", "모델명은 3자리여야 합니다. (예: A49, B23)")
            return

        if model[0] not in ['A', 'B', 'C', 'D']:
            messagebox.showerror("오류", "모델명은 A, B, C, D로 시작해야 합니다.")
            return

        if not model[1:].isdigit() or int(model[1:]) > 99:
            messagebox.showerror("오류", "숫자는 00~99 범위여야 합니다.")
            return

        if model in self.models:
            messagebox.showwarning("경고", "이미 등록된 모델명입니다.")
            return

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

        if messagebox.askyesno("확인", f"'{model}'을(를) 삭제하시겠습니까?"):
            del self.models[idx]
            self.model_listbox.delete(idx)

    def add_prompt(self, category):
        """프롬프트 추가"""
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
            self.refresh_prompt_list(category)
            self.save_config()  # 저장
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
            self.refresh_prompt_list(category)
            listbox.selection_set(idx)
            self.save_config()  # 저장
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
            self.refresh_prompt_list(category)
            self.save_config()  # 저장

    def generate_jsonl(self):
        """JSONL 파일 생성 - 각 프롬프트를 별도 라인으로"""
        if not self.models:
            messagebox.showwarning("경고", "최소 1개 이상의 모델명을 추가하세요.")
            return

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

        filename = filedialog.asksaveasfilename(
            title="JSONL 파일 저장",
            defaultextension=".jsonl",
            filetypes=[("JSONL files", "*.jsonl"), ("All files", "*.*")]
        )

        if not filename:
            return

        try:
            lines = []
            for model in self.models:
                category = model[0]
                prompts = self.prompt_templates[category]

                # 각 프롬프트를 별도의 JSONL 라인으로 생성
                for prompt in prompts:
                    jsonl_entry = {
                        "request": {
                            "contents": [{
                                "role": "user",
                                "parts": [
                                    {
                                        "fileData": {
                                            "fileUri": f"gs://tiink/Model1photo/{model}.png",
                                            "mimeType": "image/png"
                                        }
                                    },
                                    {
                                        "text": prompt  # 각 프롬프트를 개별적으로
                                    }
                                ]
                            }],
                            "generationConfig": {
                                "responseModalities": ["IMAGE"],
                                "imageGenerationConfig": {
                                    "aspectRatio": "2:3",
                                    "negativePrompt": "",
                                    "numberOfImages": 1,
                                    "personGeneration": "allow_all",
                                    "safetySetting": "block_some",
                                    "outputOptions": {
                                        "mimeType": "image/png"
                                    }
                                }
                            }
                        }
                    }
                    lines.append(json.dumps(jsonl_entry, ensure_ascii=False))

            with open(filename, 'w', encoding='utf-8') as f:
                f.write('\n'.join(lines))  # 마지막 줄 뒤 빈 줄 없음

            messagebox.showinfo("완료",
                f"JSONL 파일이 생성되었습니다!\n\n"
                f"모델 개수: {len(self.models)}개\n"
                f"총 라인 수: {total_lines}개\n"
                f"저장 위치: {filename}")

            if messagebox.askyesno("파일 열기", "생성된 파일이 있는 폴더를 여시겠습니까?"):
                os.startfile(os.path.dirname(filename))

        except Exception as e:
            messagebox.showerror("오류", f"파일 생성 중 오류가 발생했습니다:\n\n{e}")


if __name__ == "__main__":
    root = TkinterDnD.Tk()
    app = JSONLCreatorApp(root)
    root.mainloop()
