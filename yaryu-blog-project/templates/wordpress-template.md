# 워드프레스 포스팅 템플릿

---

## 📌 글 설정 (Post Settings)

**제목**: [SEO 최적화된 제목, 60자 이하]

**퍼머링크**: /korean-folk-painting-meaning/

**카테고리**:
- [ ] 전통문화
- [ ] 지역문화
- [ ] 브랜드 스토리
- [ ] 스타일링 팁

**태그**: 민화, 전통문화, 한국민화, 까치호랑이, 야류, 하와이안셔츠

**대표 이미지**: [업로드할 이미지 파일명]

**발행 상태**:
- [ ] 발행
- [ ] 비공개
- [ ] 예약 발행

---

## 📝 본문 (Gutenberg 블록 에디터)

### Block 1: Cover Block (커버 이미지)
```
[대표 이미지 + 제목 오버레이]
이미지: 전체 너비
높이: 500px
오버레이: 어두운 그라데이션 (50% opacity)
제목: 포스팅 제목 (H1, 흰색)
```

---

### Block 2: Paragraph (도입부)
```
[첫 문단]
- Drop Cap (첫 글자 크게) 적용
- 핵심 키워드 포함
- 독자 관심 유발

[두 번째 문단]
- 공감 유도
- 주제 명확화
```

---

### Block 3: Heading (H2)
```
소제목 1: [키워드 포함]
```

### Block 4: Paragraph
```
[본문 내용]
```

### Block 5: Columns (2단 구성)
```
왼쪽 칼럼:
- 텍스트 내용

오른쪽 칼럼:
- 관련 이미지
```

---

### Block 6: Quote (인용구)
```
💡 알아두면 좋아요!

[강조할 내용이나 팁]
```

---

### Block 7: Image
```
이미지 업로드
- Alt Text: "민화 까치호랑이 의미와 상징"
- Caption: "조선시대 까치호랑이 민화 (국립민속박물관 소장)"
- 크기: 전체 너비
```

---

### Block 8: Heading (H2)
```
소제목 2
```

### Block 9: List (리스트)
```
주요 포인트:
• 포인트 1
• 포인트 2
• 포인트 3
```

### Block 10: Image Gallery
```
[이미지 갤러리 - 2~3장]
레이아웃: Grid
칼럼 수: 3
간격: Medium
```

---

### Block 11: Table
```
| 항목 | 설명 |
|------|------|
| 항목1 | 설명1 |
| 항목2 | 설명2 |
| 항목3 | 설명3 |

스타일: Striped
```

---

### Block 12: Separator (구분선)
```
스타일: Wide Line
```

---

### Block 13: Heading (H2)
```
마치며
```

### Block 14: Paragraph
```
[핵심 요약]
[행동 유도 또는 질문]
```

---

### Block 15: Buttons (버튼)
```
[관련 제품 보기] 버튼
- 스타일: Fill
- 색상: 브랜드 컬러
- 링크: 제품 페이지
```

---

### Block 16: Latest Posts (최근 글)
```
표시 개수: 3개
레이아웃: Grid
표시 항목: 썸네일, 제목, 날짜
```

---

## 🎯 Yoast SEO 설정

### Focus Keyword
```
메인 키워드: 민화 의미
```

### SEO Title
```
[60자 이하]
민화의 숨은 의미 7가지 - 전통 그림으로 읽는 조상의 지혜 | 야류
```

### Meta Description
```
[155자 이하]
조선시대 민화에 담긴 깊은 의미와 상징을 알아보세요. 까치호랑이, 십장생도 등 전통 그림의 숨겨진 이야기를 현대적 감각으로 재해석한 야류 블로그.
```

### URL Slug
```
korean-folk-painting-meaning
```

### SEO 분석 (Yoast 기준)
목표:
- [ ] SEO 점수: 녹색 (Good)
- [ ] 가독성 점수: 녹색 (Good)

체크 항목:
- [ ] Focus Keyword가 제목에 포함
- [ ] Focus Keyword가 첫 단락에 포함
- [ ] Focus Keyword 밀도 1~2%
- [ ] Meta Description에 Focus Keyword 포함
- [ ] 이미지에 Alt 태그
- [ ] 내부 링크 2개 이상
- [ ] 외부 링크 1개 이상
- [ ] 본문 300단어 이상
- [ ] H2, H3 헤딩 사용

---

## 🔗 소셜 미디어 설정 (Yoast SEO Social)

### Facebook / Open Graph
```
제목: [포스팅 제목]
설명: [Meta Description과 동일]
이미지: [1200x630px 이미지]
```

### Twitter Card
```
제목: [포스팅 제목]
설명: [Meta Description과 동일]
이미지: [1200x675px 이미지]
카드 타입: Summary Large Image
```

### Pinterest
```
설명: [Meta Description과 동일]
이미지: [세로형 이미지, 1000x1500px]
```

---

## 📊 필수 플러그인 설정

### 1. Yoast SEO
- [ ] Focus Keyword 설정
- [ ] SEO Title 최적화
- [ ] Meta Description 작성
- [ ] Schema.org 마크업 (Article)
- [ ] Breadcrumbs 활성화

### 2. Smush (이미지 최적화)
- [ ] 모든 이미지 압축
- [ ] Lazy Load 활성화
- [ ] WebP 변환 (지원 시)

### 3. WP Super Cache / W3 Total Cache
- [ ] 페이지 캐싱 활성화
- [ ] Gzip 압축 활성화

### 4. Akismet (스팸 방지)
- [ ] 스팸 댓글 필터링 활성화

### 5. UpdraftPlus (백업)
- [ ] 자동 백업 설정

---

## 🎨 커스텀 CSS (Appearance > Customize > Additional CSS)

```css
/* 인용구 스타일 */
.wp-block-quote {
  background: #f0f8ff;
  border-left: 5px solid #4CAF50;
  padding: 20px;
  margin: 30px 0;
  font-size: 1.1em;
}

/* 이미지 캡션 */
.wp-block-image figcaption {
  text-align: center;
  font-size: 0.9em;
  color: #666;
  margin-top: 10px;
  font-style: italic;
}

/* 버튼 스타일 */
.wp-block-button__link {
  background-color: #4CAF50;
  border-radius: 5px;
  padding: 15px 30px;
  font-weight: bold;
  transition: background-color 0.3s;
}

.wp-block-button__link:hover {
  background-color: #45a049;
}

/* 표 스타일 */
.wp-block-table table {
  border-collapse: collapse;
  width: 100%;
}

.wp-block-table th {
  background-color: #4CAF50;
  color: white;
  padding: 12px;
  text-align: left;
}

.wp-block-table td {
  border: 1px solid #ddd;
  padding: 10px;
}

.wp-block-table tr:nth-child(even) {
  background-color: #f2f2f2;
}

/* 반응형 이미지 */
img {
  max-width: 100%;
  height: auto;
}

/* 모바일 최적화 */
@media (max-width: 768px) {
  .wp-block-columns {
    flex-direction: column;
  }

  .wp-block-quote {
    font-size: 1em;
    padding: 15px;
  }
}
```

---

## 📱 모바일 최적화

### 반응형 체크리스트
- [ ] 모바일에서 레이아웃 확인
- [ ] 폰트 크기 적절한지 확인 (최소 16px)
- [ ] 이미지가 화면에 맞게 조정되는지 확인
- [ ] 버튼 터치 영역 충분한지 확인 (최소 44x44px)
- [ ] 메뉴 네비게이션 모바일에서 작동하는지 확인

---

## 🚀 Core Web Vitals 최적화

### LCP (Largest Contentful Paint)
목표: 2.5초 이하
- [ ] 대표 이미지 최적화
- [ ] 서버 응답 시간 개선
- [ ] 렌더링 차단 리소스 제거

### FID (First Input Delay)
목표: 100ms 이하
- [ ] JavaScript 실행 시간 최소화
- [ ] 불필요한 플러그인 비활성화

### CLS (Cumulative Layout Shift)
목표: 0.1 이하
- [ ] 이미지에 width, height 속성 지정
- [ ] 광고/임베드 영역 크기 예약

---

## 📌 발행 전 최종 체크리스트

### 콘텐츠
- [ ] 맞춤법 및 문법 확인
- [ ] 사실 관계 검증
- [ ] 이미지 저작권 확인
- [ ] 링크 작동 확인

### SEO
- [ ] Yoast SEO 녹색 점수
- [ ] 모든 이미지에 Alt 태그
- [ ] 내부/외부 링크 확인
- [ ] Schema Markup 확인

### 기술
- [ ] 모바일 반응형 확인
- [ ] 페이지 로딩 속도 확인 (Google PageSpeed Insights)
- [ ] 브라우저 호환성 확인

### 소셜
- [ ] Open Graph 이미지 설정
- [ ] Twitter Card 설정
- [ ] Pinterest 이미지 설정

---

## 🔄 발행 후 작업

### 즉시
- [ ] 소셜 미디어에 공유
- [ ] 이메일 뉴스레터 발송
- [ ] Google Search Console에 URL 제출
- [ ] 네이버 서치어드바이저 색인 요청

### 24시간 내
- [ ] 인덱싱 상태 확인
- [ ] 소셜 공유 상태 확인

### 1주일 후
- [ ] Google Analytics 확인
- [ ] Search Console 성과 확인
- [ ] 댓글 확인 및 답변

### 1개월 후
- [ ] 성과 분석
- [ ] 콘텐츠 업데이트 필요 여부 검토
- [ ] 관련 포스팅 추가 작성 계획

---

## 🛠️ 추천 플러그인 전체 목록

### SEO
- Yoast SEO / Rank Math
- All in One SEO Pack

### 속도 최적화
- WP Super Cache / W3 Total Cache
- Smush / ShortPixel (이미지 최적화)
- Autoptimize (CSS/JS 최적화)

### 보안
- Wordfence Security
- Sucuri Security

### 백업
- UpdraftPlus
- BackWPup

### 기타 유용한 플러그인
- Contact Form 7 (문의 양식)
- Table of Contents Plus (목차 자동 생성)
- Pretty Links (링크 단축)
- MonsterInsights (Google Analytics 연동)

---

**템플릿 버전**: 1.0
**최종 수정일**: 2026-02-16
**WordPress 버전**: 6.0 이상 권장
