import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from tkinterdnd2 import DND_FILES, TkinterDnD
import json
import base64
import os
from pathlib import Path
import threading


class JSONLConverterApp:
    def __init__(self, root):
        self.root = root
        self.root.title("JSONL 이미지 추출기")
        self.root.geometry("600x600")
        self.root.resizable(True, True)
        self.root.minsize(600, 600)

        self.jsonl_path = None
        self.output_dir = None
        self.is_converting = False

        self.setup_ui()

    def setup_ui(self):
        # 메인 프레임
        main_frame = tk.Frame(self.root, padx=20, pady=20)
        main_frame.pack(fill=tk.BOTH, expand=True)

        # 제목
        title = tk.Label(main_frame, text="JSONL 이미지 변환기",
                        font=("맑은 고딕", 18, "bold"))
        title.pack(pady=(0, 20))

        # JSONL 파일 선택 영역
        file_frame = tk.LabelFrame(main_frame, text="1. JSONL 파일 선택",
                                   font=("맑은 고딕", 10), padx=10, pady=10)
        file_frame.pack(fill=tk.X, pady=(0, 15))

        # 드래그 앤 드롭 영역
        self.drop_area = tk.Frame(file_frame, bg="#f0f0f0", relief=tk.SUNKEN, bd=2)
        self.drop_area.pack(fill=tk.BOTH, pady=(0, 10), ipady=20)

        self.drop_label = tk.Label(self.drop_area,
                                   text="여기에 JSONL 파일을 드래그하세요\n또는 아래 버튼으로 선택하세요",
                                   bg="#f0f0f0", fg="gray",
                                   font=("맑은 고딕", 10))
        self.drop_label.pack(expand=True)

        # 드래그 앤 드롭 이벤트 바인딩
        self.drop_area.drop_target_register(DND_FILES)
        self.drop_area.dnd_bind('<<Drop>>', self.on_drop)
        self.drop_area.dnd_bind('<<DragEnter>>', self.on_drag_enter)
        self.drop_area.dnd_bind('<<DragLeave>>', self.on_drag_leave)

        self.file_label = tk.Label(file_frame, text="선택된 파일 없음",
                                   fg="gray", anchor="w")
        self.file_label.pack(fill=tk.X, pady=(0, 10))

        btn_select = tk.Button(file_frame, text="📁 파일 선택",
                              command=self.select_file,
                              font=("맑은 고딕", 10),
                              bg="#4CAF50", fg="white",
                              cursor="hand2", height=2)
        btn_select.pack(fill=tk.X)

        # 출력 폴더 선택 영역
        output_frame = tk.LabelFrame(main_frame, text="2. 저장 위치 선택 (선택사항)",
                                     font=("맑은 고딕", 10), padx=10, pady=10)
        output_frame.pack(fill=tk.X, pady=(0, 15))

        self.output_label = tk.Label(output_frame,
                                     text="기본값: JSONL 파일과 같은 폴더에 'converted_images' 생성",
                                     fg="gray", anchor="w", wraplength=500)
        self.output_label.pack(fill=tk.X, pady=(0, 10))

        btn_output = tk.Button(output_frame, text="📂 폴더 선택",
                              command=self.select_output,
                              font=("맑은 고딕", 10),
                              bg="#2196F3", fg="white",
                              cursor="hand2", height=2)
        btn_output.pack(fill=tk.X)

        # 변환 실행 영역
        convert_frame = tk.LabelFrame(main_frame, text="3. 변환 실행",
                                     font=("맑은 고딕", 10), padx=10, pady=10)
        convert_frame.pack(fill=tk.X, pady=(0, 15))

        # 변환 버튼
        self.btn_convert = tk.Button(convert_frame, text="🖼️ 이미지 변환 시작",
                                     command=self.start_conversion,
                                     font=("맑은 고딕", 14, "bold"),
                                     bg="#FF5722", fg="white",
                                     cursor="hand2", height=2,
                                     state=tk.DISABLED)
        self.btn_convert.pack(fill=tk.X)

        # 진행 상태 표시
        self.progress_label = tk.Label(main_frame, text="",
                                      font=("맑은 고딕", 9), fg="blue")
        self.progress_label.pack()

        self.progress = ttk.Progressbar(main_frame, mode='indeterminate')
        self.progress.pack(fill=tk.X, pady=(5, 0))

    def on_drag_enter(self, event):
        """드래그가 영역에 들어왔을 때"""
        self.drop_area.config(bg="#e8f5e9")
        self.drop_label.config(bg="#e8f5e9", fg="#4CAF50", text="파일을 여기에 놓으세요")

    def on_drag_leave(self, event):
        """드래그가 영역을 벗어났을 때"""
        self.drop_area.config(bg="#f0f0f0")
        self.drop_label.config(bg="#f0f0f0", fg="gray",
                              text="여기에 JSONL 파일을 드래그하세요\n또는 아래 버튼으로 선택하세요")

    def on_drop(self, event):
        """파일이 드롭되었을 때"""
        self.drop_area.config(bg="#f0f0f0")
        self.drop_label.config(bg="#f0f0f0", fg="gray",
                              text="여기에 JSONL 파일을 드래그하세요\n또는 아래 버튼으로 선택하세요")

        # 드롭된 파일 경로 가져오기 (중괄호 제거)
        files = self.root.tk.splitlist(event.data)
        if files:
            filepath = files[0]
            # 확장자 확인
            if filepath.lower().endswith('.jsonl'):
                self.set_file(filepath)
            else:
                messagebox.showwarning("경고", "JSONL 파일만 선택할 수 있습니다.")

    def set_file(self, filepath):
        """파일 설정 (공통 함수)"""
        self.jsonl_path = filepath
        # 파일명만 표시 (경로가 너무 길면 줄임)
        display_name = os.path.basename(filepath)
        if len(display_name) > 50:
            display_name = display_name[:47] + "..."

        self.file_label.config(text=f"✓ {display_name}", fg="green")
        self.btn_convert.config(state=tk.NORMAL)

    def select_file(self):
        filename = filedialog.askopenfilename(
            title="JSONL 파일 선택",
            filetypes=[("JSONL files", "*.jsonl"), ("All files", "*.*")]
        )

        if filename:
            self.set_file(filename)

    def select_output(self):
        dirname = filedialog.askdirectory(title="저장 폴더 선택")

        if dirname:
            self.output_dir = dirname
            display_name = dirname
            if len(display_name) > 60:
                display_name = "..." + display_name[-57:]

            self.output_label.config(text=f"✓ {display_name}", fg="green")

    def start_conversion(self):
        if self.is_converting:
            return

        if not self.jsonl_path:
            messagebox.showerror("오류", "JSONL 파일을 먼저 선택해주세요!")
            return

        # 출력 디렉토리 결정
        if self.output_dir:
            output_path = self.output_dir
        else:
            # 기본값: JSONL 파일과 같은 위치에 converted_images 폴더 생성
            jsonl_dir = os.path.dirname(self.jsonl_path)
            output_path = os.path.join(jsonl_dir, "converted_images")

        # 확인 메시지
        result = messagebox.askyesno(
            "변환 시작",
            f"변환을 시작하시겠습니까?\n\n"
            f"입력: {os.path.basename(self.jsonl_path)}\n"
            f"출력: {output_path}"
        )

        if result:
            # 별도 스레드에서 변환 실행 (UI 블로킹 방지)
            thread = threading.Thread(
                target=self.convert_images,
                args=(self.jsonl_path, output_path)
            )
            thread.daemon = True
            thread.start()

    def convert_images(self, jsonl_path, output_dir):
        self.is_converting = True

        # UI 업데이트
        self.root.after(0, self.update_ui_converting, True)

        try:
            # 출력 디렉토리 생성
            output_path = Path(output_dir)
            output_path.mkdir(exist_ok=True)

            image_count = 0
            total_lines = 0

            with open(jsonl_path, 'r', encoding='utf-8') as f:
                for line_num, line in enumerate(f, 1):
                    total_lines += 1

                    # 진행 상태 업데이트
                    self.root.after(0, self.update_progress,
                                   f"처리 중... ({total_lines}번째 줄)")

                    try:
                        data = json.loads(line)

                        if 'response' not in data:
                            continue

                        candidates = data['response'].get('candidates', [])
                        if not candidates:
                            continue

                        parts = candidates[0].get('content', {}).get('parts', [])

                        for part in parts:
                            if 'inlineData' in part:
                                inline_data = part['inlineData']
                                image_data = base64.b64decode(inline_data['data'])

                                # MIME 타입에서 확장자 추출
                                mime_type = inline_data.get('mimeType', 'image/jpeg')
                                extension = self.get_extension_from_mime(mime_type)

                                image_count += 1
                                filename = f"image_{image_count:04d}{extension}"
                                filepath = output_path / filename

                                with open(filepath, 'wb') as img_file:
                                    img_file.write(image_data)

                    except Exception as e:
                        print(f"경고: {line_num}번째 줄 처리 중 오류 - {e}")

            # 완료 메시지
            self.root.after(0, self.show_completion, image_count, output_path)

        except Exception as e:
            self.root.after(0, self.show_error, str(e))

        finally:
            self.is_converting = False
            self.root.after(0, self.update_ui_converting, False)

    def get_extension_from_mime(self, mime_type):
        """MIME 타입에서 파일 확장자 추출"""
        mime_map = {
            'image/jpeg': '.jpg',
            'image/jpg': '.jpg',
            'image/png': '.png',
            'image/gif': '.gif',
            'image/webp': '.webp',
            'image/bmp': '.bmp',
            'image/tiff': '.tiff',
            'image/svg+xml': '.svg'
        }
        return mime_map.get(mime_type.lower(), '.jpg')

    def update_ui_converting(self, is_converting):
        if is_converting:
            self.btn_convert.config(state=tk.DISABLED, text="🔄 변환 중...")
            self.progress.start(10)
        else:
            if self.jsonl_path:
                self.btn_convert.config(state=tk.NORMAL, text="🖼️ 이미지 변환 시작")
            else:
                self.btn_convert.config(state=tk.DISABLED, text="🖼️ 이미지 변환 시작")
            self.progress.stop()
            self.progress_label.config(text="")

    def update_progress(self, message):
        self.progress_label.config(text=message)

    def show_completion(self, count, output_path):
        messagebox.showinfo(
            "변환 완료!",
            f"총 {count}개의 이미지가 변환되었습니다!\n\n"
            f"저장 위치:\n{output_path}"
        )

        # 폴더 열기 여부 확인
        result = messagebox.askyesno(
            "폴더 열기",
            "변환된 이미지가 있는 폴더를 여시겠습니까?"
        )

        if result:
            os.startfile(output_path)

    def show_error(self, error_message):
        messagebox.showerror(
            "오류 발생",
            f"변환 중 오류가 발생했습니다:\n\n{error_message}"
        )


if __name__ == "__main__":
    root = TkinterDnD.Tk()
    app = JSONLConverterApp(root)
    root.mainloop()
