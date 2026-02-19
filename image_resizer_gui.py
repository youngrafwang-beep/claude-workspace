import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from PIL import Image
import os
from pathlib import Path
import threading


class ImageResizerApp:
    def __init__(self, root):
        self.root = root
        self.root.title("이미지 비율 변환기")
        self.root.geometry("700x650")
        self.root.resizable(False, False)

        self.image_files = []
        self.is_converting = False

        # 비율 프리셋
        self.ratio_presets = {
            "1:1 (1000x1000)": (1000, 1000),
            "2:3 (1000x1500)": (1000, 1500),
            "4:5 (1080x1350)": (1080, 1350),
            "9:16 (1080x1920)": (1080, 1920),
            "16:9 (1920x1080)": (1920, 1080)
        }

        self.setup_ui()

    def setup_ui(self):
        # 메인 프레임
        main_frame = tk.Frame(self.root, padx=20, pady=20)
        main_frame.pack(fill=tk.BOTH, expand=True)

        # 제목
        title = tk.Label(main_frame, text="이미지 비율 변환기",
                        font=("맑은 고딕", 18, "bold"))
        title.pack(pady=(0, 20))

        # 1. 파일 선택 영역
        file_frame = tk.LabelFrame(main_frame, text="1. 이미지 파일 선택",
                                   font=("맑은 고딕", 10), padx=10, pady=10)
        file_frame.pack(fill=tk.X, pady=(0, 15))

        self.file_count_label = tk.Label(file_frame, text="선택된 파일: 0개",
                                         fg="gray", anchor="w")
        self.file_count_label.pack(fill=tk.X, pady=(0, 10))

        btn_select = tk.Button(file_frame, text="📁 이미지 선택 (여러 개 가능)",
                              command=self.select_files,
                              font=("맑은 고딕", 10),
                              bg="#4CAF50", fg="white",
                              cursor="hand2", height=2)
        btn_select.pack(fill=tk.X)

        # 2. 비율 선택 영역
        ratio_frame = tk.LabelFrame(main_frame, text="2. 변환 비율 선택",
                                    font=("맑은 고딕", 10), padx=10, pady=10)
        ratio_frame.pack(fill=tk.X, pady=(0, 15))

        self.ratio_var = tk.StringVar(value="1:1 (1000x1000)")
        for ratio_name in self.ratio_presets.keys():
            rb = tk.Radiobutton(ratio_frame, text=ratio_name,
                               variable=self.ratio_var, value=ratio_name,
                               font=("맑은 고딕", 10))
            rb.pack(anchor=tk.W, pady=2)

        # 3. 포맷 선택 영역
        format_frame = tk.LabelFrame(main_frame, text="3. 출력 포맷 선택",
                                     font=("맑은 고딕", 10), padx=10, pady=10)
        format_frame.pack(fill=tk.X, pady=(0, 15))

        self.format_var = tk.StringVar(value="JPG")
        format_options = [("JPG", "JPG"), ("PNG", "PNG")]

        format_row = tk.Frame(format_frame)
        format_row.pack(fill=tk.X)

        for text, value in format_options:
            rb = tk.Radiobutton(format_row, text=text,
                               variable=self.format_var, value=value,
                               font=("맑은 고딕", 10))
            rb.pack(side=tk.LEFT, padx=(0, 20))

        # 4. 압축 품질 영역
        quality_frame = tk.LabelFrame(main_frame, text="4. 압축 품질 (JPG만 해당)",
                                      font=("맑은 고딕", 10), padx=10, pady=10)
        quality_frame.pack(fill=tk.X, pady=(0, 15))

        quality_control = tk.Frame(quality_frame)
        quality_control.pack(fill=tk.X)

        tk.Label(quality_control, text="낮음", font=("맑은 고딕", 9)).pack(side=tk.LEFT)

        self.quality_var = tk.IntVar(value=85)
        self.quality_slider = tk.Scale(quality_control, from_=50, to=95,
                                       orient=tk.HORIZONTAL,
                                       variable=self.quality_var,
                                       showvalue=0)
        self.quality_slider.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=10)

        tk.Label(quality_control, text="높음", font=("맑은 고딕", 9)).pack(side=tk.LEFT)

        self.quality_label = tk.Label(quality_frame,
                                      text=f"현재 품질: {self.quality_var.get()}%",
                                      font=("맑은 고딕", 9), fg="blue")
        self.quality_label.pack(pady=(5, 0))

        # 슬라이더 값 변경 시 레이블 업데이트
        self.quality_var.trace('w', self.update_quality_label)

        # 5. 출력 폴더 선택 영역
        output_frame = tk.LabelFrame(main_frame, text="5. 저장 위치 (선택사항)",
                                     font=("맑은 고딕", 10), padx=10, pady=10)
        output_frame.pack(fill=tk.X, pady=(0, 15))

        self.output_label = tk.Label(output_frame,
                                     text="기본값: 원본 이미지와 같은 폴더에 'resized_images' 생성",
                                     fg="gray", anchor="w", wraplength=600)
        self.output_label.pack(fill=tk.X, pady=(0, 10))

        self.output_dir = None
        btn_output = tk.Button(output_frame, text="📂 폴더 선택",
                              command=self.select_output,
                              font=("맑은 고딕", 10),
                              bg="#2196F3", fg="white",
                              cursor="hand2")
        btn_output.pack(fill=tk.X)

        # 변환 버튼
        self.btn_convert = tk.Button(main_frame, text="🖼️ 변환 시작",
                                     command=self.start_conversion,
                                     font=("맑은 고딕", 14, "bold"),
                                     bg="#FF5722", fg="white",
                                     cursor="hand2", height=2,
                                     state=tk.DISABLED)
        self.btn_convert.pack(fill=tk.X, pady=(0, 15))

        # 진행 상태
        self.progress_label = tk.Label(main_frame, text="",
                                      font=("맑은 고딕", 9), fg="blue")
        self.progress_label.pack()

        self.progress = ttk.Progressbar(main_frame, mode='determinate')
        self.progress.pack(fill=tk.X, pady=(5, 0))

    def update_quality_label(self, *args):
        self.quality_label.config(text=f"현재 품질: {self.quality_var.get()}%")

    def select_files(self):
        filenames = filedialog.askopenfilenames(
            title="이미지 파일 선택",
            filetypes=[
                ("이미지 파일", "*.jpg *.jpeg *.png *.bmp *.gif *.webp"),
                ("All files", "*.*")
            ]
        )

        if filenames:
            self.image_files = list(filenames)
            count = len(self.image_files)
            self.file_count_label.config(text=f"✓ 선택된 파일: {count}개", fg="green")
            self.btn_convert.config(state=tk.NORMAL)

    def select_output(self):
        dirname = filedialog.askdirectory(title="저장 폴더 선택")

        if dirname:
            self.output_dir = dirname
            display_name = dirname
            if len(display_name) > 70:
                display_name = "..." + display_name[-67:]

            self.output_label.config(text=f"✓ {display_name}", fg="green")

    def start_conversion(self):
        if self.is_converting:
            return

        if not self.image_files:
            messagebox.showerror("오류", "이미지 파일을 먼저 선택해주세요!")
            return

        # 출력 디렉토리 결정
        if self.output_dir:
            output_path = self.output_dir
        else:
            # 첫 번째 이미지 파일의 디렉토리에 resized_images 폴더 생성
            first_image_dir = os.path.dirname(self.image_files[0])
            output_path = os.path.join(first_image_dir, "resized_images")

        # 확인 메시지
        ratio_name = self.ratio_var.get()
        target_size = self.ratio_presets[ratio_name]
        format_name = self.format_var.get()
        quality = self.quality_var.get()

        result = messagebox.askyesno(
            "변환 시작",
            f"변환을 시작하시겠습니까?\n\n"
            f"파일 개수: {len(self.image_files)}개\n"
            f"변환 비율: {ratio_name}\n"
            f"출력 포맷: {format_name}\n"
            f"압축 품질: {quality}% (JPG인 경우)\n"
            f"저장 위치: {output_path}"
        )

        if result:
            thread = threading.Thread(
                target=self.convert_images,
                args=(self.image_files, output_path, target_size, format_name, quality)
            )
            thread.daemon = True
            thread.start()

    def crop_center_fit_width(self, image, target_width, target_height):
        """
        이미지를 중앙 기준으로 크롭하고 비율 맞추기
        1) 가로세로의 정중앙을 맞추고
        2) 원사진의 가로를 꽉 차게 정비율로 확대하고 크롭
        """
        orig_width, orig_height = image.size

        # 목표 비율
        target_ratio = target_width / target_height

        # 원본 이미지를 가로 기준으로 확대할 배율 계산
        scale = target_width / orig_width

        # 확대된 새 크기
        new_width = target_width
        new_height = int(orig_height * scale)

        # 리사이즈 (고품질 리샘플링)
        image = image.resize((new_width, new_height), Image.Resampling.LANCZOS)

        # 중앙 기준으로 크롭
        if new_height >= target_height:
            # 세로가 목표보다 크면 상하 크롭
            top = (new_height - target_height) // 2
            bottom = top + target_height
            image = image.crop((0, top, new_width, bottom))
        else:
            # 세로가 목표보다 작으면 원본 비율을 유지하면서 세로 기준으로 재계산
            scale = target_height / orig_height
            new_width = int(orig_width * scale)
            new_height = target_height

            image = Image.open(image.filename) if hasattr(image, 'filename') else image
            image = image.resize((new_width, new_height), Image.Resampling.LANCZOS)

            # 좌우 크롭
            left = (new_width - target_width) // 2
            right = left + target_width
            image = image.crop((left, 0, right, new_height))

        return image

    def convert_images(self, image_files, output_dir, target_size, output_format, quality):
        self.is_converting = True
        self.root.after(0, self.update_ui_converting, True)

        try:
            # 출력 디렉토리 생성
            output_path = Path(output_dir)
            output_path.mkdir(exist_ok=True)

            total = len(image_files)
            success_count = 0
            fail_count = 0

            for idx, image_file in enumerate(image_files, 1):
                try:
                    # 진행률 업데이트
                    progress_percent = (idx / total) * 100
                    self.root.after(0, self.update_progress,
                                   f"처리 중... ({idx}/{total}) - {os.path.basename(image_file)}",
                                   progress_percent)

                    # 이미지 열기
                    img = Image.open(image_file)

                    # RGB로 변환 (RGBA, P 등 다른 모드 처리)
                    if img.mode in ('RGBA', 'LA', 'P'):
                        # 투명 배경을 흰색으로
                        background = Image.new('RGB', img.size, (255, 255, 255))
                        if img.mode == 'P':
                            img = img.convert('RGBA')
                        background.paste(img, mask=img.split()[-1] if img.mode == 'RGBA' else None)
                        img = background
                    elif img.mode != 'RGB':
                        img = img.convert('RGB')

                    # 비율 변환 및 크롭
                    target_width, target_height = target_size
                    img_resized = self.crop_center_fit_width(img, target_width, target_height)

                    # 파일명 생성
                    original_name = Path(image_file).stem
                    extension = output_format.lower()
                    if extension == 'jpg':
                        extension = 'jpeg'

                    output_filename = f"{original_name}_resized.{output_format.lower()}"
                    output_filepath = output_path / output_filename

                    # 저장
                    if output_format == "JPG":
                        img_resized.save(output_filepath, "JPEG", quality=quality, optimize=True)
                    else:  # PNG
                        img_resized.save(output_filepath, "PNG", optimize=True)

                    success_count += 1

                except Exception as e:
                    print(f"오류: {image_file} - {e}")
                    fail_count += 1

            # 완료 메시지
            self.root.after(0, self.show_completion, success_count, fail_count, output_path)

        except Exception as e:
            self.root.after(0, self.show_error, str(e))

        finally:
            self.is_converting = False
            self.root.after(0, self.update_ui_converting, False)

    def update_ui_converting(self, is_converting):
        if is_converting:
            self.btn_convert.config(state=tk.DISABLED)
        else:
            self.btn_convert.config(state=tk.NORMAL)
            self.progress['value'] = 0
            self.progress_label.config(text="")

    def update_progress(self, message, percent):
        self.progress_label.config(text=message)
        self.progress['value'] = percent

    def show_completion(self, success_count, fail_count, output_path):
        message = f"변환 완료!\n\n성공: {success_count}개"
        if fail_count > 0:
            message += f"\n실패: {fail_count}개"
        message += f"\n\n저장 위치:\n{output_path}"

        messagebox.showinfo("변환 완료!", message)

        # 폴더 열기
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
    root = tk.Tk()
    app = ImageResizerApp(root)
    root.mainloop()
