import json

# JSONL 파일 구조 확인
jsonl_path = r"C:\Users\도슈\Downloads\prediction-model-2026-02-14T07_21_41.677637Z_predictions.jsonl"

with open(jsonl_path, 'r', encoding='utf-8') as f:
    line = f.readline()
    data = json.loads(line)

    print("=== 최상위 키 ===")
    print(list(data.keys()))

    if 'response' in data:
        resp = data['response']
        print("\n=== response 키 ===")
        print(list(resp.keys()))

        if 'candidates' in resp:
            cands = resp['candidates']
            print(f"\n=== candidates 개수: {len(cands)} ===")
            if cands:
                print("첫 번째 candidate 키:", list(cands[0].keys()))

                if 'content' in cands[0]:
                    content = cands[0]['content']
                    print("\ncontent 키:", list(content.keys()))

                    if 'parts' in content:
                        parts = content['parts']
                        print(f"\nparts 개수: {len(parts)}")
                        if parts:
                            print("첫 번째 part 키:", list(parts[0].keys()))

                            # 이미지 데이터가 있는지 확인
                            for i, part in enumerate(parts):
                                if 'inline_data' in part:
                                    print(f"\npart[{i}]에 inline_data 발견!")
                                    print("inline_data 키:", list(part['inline_data'].keys()))
                                    break
