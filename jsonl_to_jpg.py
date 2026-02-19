import json
import base64
import os
from pathlib import Path

def extract_images_from_jsonl(jsonl_path, output_dir="output_images"):
    """
    JSONL 파일에서 이미지를 추출하여 JPG로 저장

    Args:
        jsonl_path: JSONL 파일 경로
        output_dir: 이미지를 저장할 폴더 경로
    """
    # 출력 디렉토리 생성
    output_path = Path(output_dir)
    output_path.mkdir(exist_ok=True)

    image_count = 0
    total_lines = 0

    print(f"JSONL 파일 처리 중: {jsonl_path}")
    print(f"출력 폴더: {output_path.absolute()}\n")

    with open(jsonl_path, 'r', encoding='utf-8') as f:
        for line_num, line in enumerate(f, 1):
            total_lines += 1

            try:
                # JSON 파싱
                data = json.loads(line)

                # response -> candidates -> content -> parts 경로로 접근
                if 'response' not in data:
                    continue

                candidates = data['response'].get('candidates', [])
                if not candidates:
                    continue

                parts = candidates[0].get('content', {}).get('parts', [])

                # parts에서 inlineData 찾기
                for part in parts:
                    if 'inlineData' in part:
                        inline_data = part['inlineData']

                        # base64 디코딩
                        image_data = base64.b64decode(inline_data['data'])

                        # 파일명 생성 (순차적 번호)
                        image_count += 1
                        filename = f"image_{image_count:04d}.jpg"
                        filepath = output_path / filename

                        # 이미지 저장
                        with open(filepath, 'wb') as img_file:
                            img_file.write(image_data)

                        print(f"[{image_count}] 저장 완료: {filename}")

            except json.JSONDecodeError:
                print(f"경고: {line_num}번째 줄 JSON 파싱 실패")
            except Exception as e:
                print(f"경고: {line_num}번째 줄 처리 중 오류 - {e}")

    print(f"\n{'='*50}")
    print(f"처리 완료!")
    print(f"총 {total_lines}개 라인 처리")
    print(f"총 {image_count}개 이미지 저장")
    print(f"저장 위치: {output_path.absolute()}")
    print(f"{'='*50}")


if __name__ == "__main__":
    # JSONL 파일 경로
    jsonl_file = r"C:\Users\도슈\Downloads\prediction-model-2026-02-14T07_21_41.677637Z_predictions.jsonl"

    # 출력 폴더 (현재 스크립트와 같은 위치에 생성)
    output_folder = "converted_images"

    # 실행
    extract_images_from_jsonl(jsonl_file, output_folder)
