import json

# JSONL 파일 구조 확인 - parts 전체 탐색
jsonl_path = r"C:\Users\도슈\Downloads\prediction-model-2026-02-14T07_21_41.677637Z_predictions.jsonl"

with open(jsonl_path, 'r', encoding='utf-8') as f:
    line = f.readline()
    data = json.loads(line)

    parts = data['response']['candidates'][0]['content']['parts']

    print(f"총 parts 개수: {len(parts)}\n")

    for i, part in enumerate(parts):
        print(f"--- part[{i}] ---")
        print(f"키: {list(part.keys())}")

        # 각 키의 값 타입과 간단한 정보
        for key, value in part.items():
            if isinstance(value, dict):
                print(f"  {key}: dict with keys {list(value.keys())}")
            elif isinstance(value, str):
                preview = value[:100] if len(value) > 100 else value
                print(f"  {key}: str (length={len(value)}, preview='{preview}')")
            else:
                print(f"  {key}: {type(value).__name__}")
        print()
