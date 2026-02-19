import json, base64, os, sys

path = r'C:\Users\도슈\Downloads\아웃풋_prediction-model-2026-02-19T03_10_18.988089Z_predictions.jsonl'
file_size = os.path.getsize(path)
print(f'파일 크기: {file_size:,} bytes ({file_size/1024/1024:.2f} MB)')

with open(path, 'r', encoding='utf-8') as f:
    lines = f.readlines()

print(f'총 라인 수: {len(lines)}')

total_image_bytes = 0
image_count = 0

for i, line in enumerate(lines):
    try:
        data = json.loads(line)
        candidates = data.get('response', {}).get('candidates', [])
        if not candidates:
            continue
        parts = candidates[0].get('content', {}).get('parts', [])
        for part in parts:
            if 'inlineData' in part:
                mime = part['inlineData'].get('mimeType', 'unknown')
                raw_b64 = part['inlineData']['data']
                decoded = base64.b64decode(raw_b64)
                size_kb = len(decoded) / 1024
                total_image_bytes += len(decoded)
                image_count += 1
                header_hex = decoded[:4].hex()
                # JPEG = ffd8ff, PNG = 89504e47
                fmt = 'JPEG' if header_hex.startswith('ffd8') else ('PNG' if header_hex.startswith('8950') else 'UNKNOWN')
                if i < 5:
                    print(f'  라인 {i+1}: mimeType={mime}, 실제포맷={fmt}, 디코드크기={size_kb:.1f} KB, 헤더={header_hex}')
    except Exception as e:
        print(f'  라인 {i+1} 오류: {e}')

print(f'\n총 이미지 수: {image_count}')
print(f'총 이미지 데이터: {total_image_bytes:,} bytes ({total_image_bytes/1024/1024:.2f} MB)')
print(f'이미지당 평균: {total_image_bytes/image_count/1024:.1f} KB' if image_count else '')
print(f'나머지(메타데이터 등): {(file_size - total_image_bytes*4//3):,} bytes 정도')
