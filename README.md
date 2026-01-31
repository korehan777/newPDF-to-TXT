# PDF to TXT Converter

대용량 스캔 PDF를 고품질 텍스트로 변환하는 Python 도구입니다.

## 🎯 주요 기능

- ✅ **대용량 처리**: 300~500 페이지 PDF도 안정적으로 처리
- ✅ **고급 이미지 전처리**: 노이즈 제거, 대비/선명도 향상, 기울어짐 보정
- ✅ **정밀한 OCR**: Tesseract OCR을 활용한 한글/영문 인식
- ✅ **스마트 텍스트 후처리**: 머리말/꼬리말 제거, 페이지 번호 제거
- ✅ **자연스러운 줄바꿈 병합**: 한글 띄어쓰기 규정에 맞는 자동 병합
- ✅ **메모리 최적화**: 배치 처리로 메모리 효율적 운영

## 📁 프로젝트 구조

```
newPDF to TXT/
├── src/
│   ├── config.py               # 설정 파일
│   ├── pdf_to_text.py          # 메인 스크립트
│   ├── image_preprocessor.py   # 이미지 전처리 모듈
│   └── text_postprocessor.py   # 텍스트 후처리 모듈
├── input/                      # PDF 파일 입력 폴더
├── output/                     # TXT 파일 출력 폴더
└── temp/                       # 임시 파일 폴더
```

## 🚀 사용 방법

### 1. 기본 사용

```bash
# 가상환경 활성화 (Windows)
.venv\Scripts\activate

# PDF 파일을 input 폴더에 넣고 실행
python src/pdf_to_text.py input/your_file.pdf
```

### 2. 출력 경로 지정

```bash
python src/pdf_to_text.py input/sample.pdf -o output/result.txt
```

### 3. 고급 옵션

```bash
# 고품질 변환 (DPI 500)
python src/pdf_to_text.py input/sample.pdf --dpi 500

# OCR 언어 지정 (한글만)
python src/pdf_to_text.py input/sample.pdf --lang kor

# 진행 표시줄 숨기기
python src/pdf_to_text.py input/sample.pdf --no-progress
```

## ⚙️ 설정 커스터마이징

[config.py](src/config.py) 파일을 편집하여 세부 설정을 조정할 수 있습니다:

### 주요 설정 항목

#### PDF 변환 설정
```python
PDF_DPI = 400              # 해상도 (높을수록 고품질, 느림)
BATCH_SIZE = 20            # 한 번에 처리할 페이지 수
```

#### 이미지 전처리 설정
```python
DENOISE_STRENGTH = 3       # 노이즈 제거 강도 (0-10)
CONTRAST_FACTOR = 1.5      # 대비 향상 (1.0=원본)
SHARPEN_STRENGTH = 2       # 선명도 (0-3)
BINARIZATION_METHOD = 'otsu'  # 이진화 방법
AUTO_DESKEW = True         # 기울어짐 자동 보정
AUTO_CROP_MARGINS = True   # 여백 자동 제거
```

#### OCR 설정
```python
OCR_LANG = 'kor+eng'       # 언어 (kor, eng, kor+eng)
OCR_PSM = 3                # 페이지 분할 모드
CONFIDENCE_THRESHOLD = 60  # 신뢰도 임계값
```

#### 텍스트 후처리 설정
```python
HEADER_LINES_TO_REMOVE = 2    # 제거할 머리말 줄 수
FOOTER_LINES_TO_REMOVE = 2    # 제거할 꼬리말 줄 수
MERGE_LINE_BREAKS = True      # 줄바꿈 자동 병합
KOREAN_SPACING_RULE = True    # 한글 띄어쓰기 규칙 적용
```

## 🔧 성능 튜닝 가이드

### 일반 품질 (빠름)
```python
PDF_DPI = 300
DENOISE_STRENGTH = 2
CONTRAST_FACTOR = 1.3
SHARPEN_STRENGTH = 1
```

### 고품질 (권장)
```python
PDF_DPI = 400
DENOISE_STRENGTH = 3
CONTRAST_FACTOR = 1.5
SHARPEN_STRENGTH = 2
```

### 최고품질 (느림)
```python
PDF_DPI = 500
DENOISE_STRENGTH = 4
CONTRAST_FACTOR = 1.8
SHARPEN_STRENGTH = 3
```

### 메모리 문제 해결
- `BATCH_SIZE` 줄이기 (예: 10 또는 5)
- `PDF_DPI` 낮추기 (예: 300)
- `USE_DISK_CACHE = True` 설정

## 📊 처리 예시

### 입력 (스캔 PDF)
- 파일 크기: 50MB
- 페이지 수: 350페이지
- 해상도: 스캔 이미지

### 출력 (TXT)
```
================================================================================
PDF to TXT 변환 결과
================================================================================
원본 파일: sample_document.pdf
변환 일시: 2026-02-01 15:30:45
총 페이지: 350

[변환 설정]
DPI: 400
OCR 언어: kor+eng
이진화 방법: otsu
대비 향상: 1.5x

[통계]
총 문자 수: 245,680
총 줄 수: 8,956
페이지당 평균 문자 수: 702
================================================================================

[문서 내용 시작...]
```

## 🎓 팁과 요령

### 1. 페이지 번호 패턴 추가
[config.py](src/config.py)의 `PAGE_NUMBER_PATTERNS`에 패턴 추가:

```python
PAGE_NUMBER_PATTERNS = [
    r'^\s*-?\s*\d+\s*-?\s*$',
    r'^\s*제\s*\d+\s*장\s*$',    # "제 3 장" 형태
    # 필요한 패턴 추가...
]
```

### 2. OCR 오인식 문자 보정
`CHAR_CORRECTION_MAP`에 추가:

```python
CHAR_CORRECTION_MAP = {
    '○': 'O',
    '１': '1',
    # 자주 오인식되는 패턴 추가...
}
```

### 3. 특정 영역만 처리
[image_preprocessor.py](src/image_preprocessor.py)의 `_crop_margins` 메서드 수정

### 4. 디버그 이미지 확인
전처리 결과를 확인하려면 코드에 추가:

```python
preprocessor.save_debug_image(preprocessed, f'page_{page_num}.png')
```

## ⚠️ 문제 해결

### Tesseract를 찾을 수 없음
```bash
# config.py에서 경로 확인
TESSERACT_CMD = r'C:\Program Files\Tesseract-OCR\tesseract.exe'
```

### 메모리 부족
- `BATCH_SIZE` 줄이기
- `PDF_DPI` 낮추기
- 다른 프로그램 종료

### 인식률이 낮음
- `PDF_DPI` 올리기 (500)
- `CONTRAST_FACTOR` 조정 (1.5~2.0)
- `BINARIZATION_METHOD` 변경 ('adaptive' 또는 'sauvola')

### 한글이 깨짐
- Tesseract 한글 언어 데이터 확인
- `OCR_LANG = 'kor'` 또는 `'kor+eng'` 설정

## 📝 로그 파일

변환 과정의 상세 로그는 `output/` 폴더에 자동 저장됩니다:
```
output/conversion_20260201_153045.log
```

## 🔍 추가 개선 아이디어

1. **GPU 가속**: Tesseract GPU 버전 사용
2. **병렬 처리**: 멀티프로세싱으로 여러 페이지 동시 처리
3. **AI 기반 후처리**: 언어 모델을 활용한 오타 수정
4. **표 인식**: 테이블 구조 보존
5. **GUI 인터페이스**: 사용자 친화적인 그래픽 인터페이스

## 📄 라이선스

이 프로젝트는 개인 및 상업적 용도로 자유롭게 사용할 수 있습니다.

## 🤝 기여

개선 사항이나 버그 리포트는 언제나 환영합니다!
