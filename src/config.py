"""
PDF to TXT 변환 설정 파일
대용량 스캔 PDF를 고품질 텍스트로 변환하기 위한 설정
"""
import os
import psutil

# ==================== 경로 설정 ====================
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INPUT_DIR = os.path.join(BASE_DIR, 'input')
OUTPUT_DIR = os.path.join(BASE_DIR, 'output')
TEMP_DIR = os.path.join(BASE_DIR, 'temp')

# Tesseract 실행 파일 경로
TESSERACT_CMD = r'C:\Program Files\Tesseract-OCR\tesseract.exe'

# ==================== PDF 변환 설정 ====================
# PDF를 이미지로 변환할 때의 DPI (해상도)
# 높을수록 품질이 좋지만 처리 시간과 메모리 사용량 증가
# 권장: 300 (일반)
PDF_DPI = 300

# 한 번에 처리할 페이지 수 (시스템 메모리에서 자동 결정)
# 300 DPI 기준 A4 1페이지 ≈ 약 100MB 메모리
# 사용 가능한 메모리의 약 50%를 OCR 배치에 할당
def _auto_batch_size():
    """시스템 가용 메모리를 기반으로 최적 배치 크기 자동 결정"""
    try:
        mem = psutil.virtual_memory()
        available_gb = mem.available / (1024 ** 3)  # 사용 가능한 메모리 (GB)
        total_gb = mem.total / (1024 ** 3)          # 전체 메모리 (GB)

        # 가용 메모리의 50%를 OCR에 할당, 페이지당 ~100MB 기준
        usable_gb = available_gb * 0.5
        calculated = max(5, int(usable_gb * 1024 / 100))  # 최소 5페이지

        # 전체 메모리 기준 상한 설정 (과도한 배치 방지)
        if total_gb <= 8:
            cap = 10
        elif total_gb <= 16:
            cap = 20
        elif total_gb <= 32:
            cap = 40
        else:
            cap = 60

        return min(calculated, cap)
    except Exception:
        return 10  # psutil 실패 시 안전한 기본값

BATCH_SIZE = _auto_batch_size()

# 시스템 메모리 정보 (로그 표시용)
try:
    SYSTEM_MEMORY_GB = round(psutil.virtual_memory().total / (1024 ** 3), 1)
    AVAILABLE_MEMORY_GB = round(psutil.virtual_memory().available / (1024 ** 3), 1)
except Exception:
    SYSTEM_MEMORY_GB = 0
    AVAILABLE_MEMORY_GB = 0

# ==================== 이미지 전처리 설정 ====================
# 전처리 사용 여부 (False: 원본 이미지로 OCR, 한글 인식률 향상)
USE_PREPROCESSING = False

# 노이즈 제거 강도 (0-10, 높을수록 강함) - 0 권장 for 한글
DENOISE_STRENGTH = 0

# 대비(contrast) 향상 계수 (1.0=원본, 1.5=권장, 2.0=강함)
CONTRAST_FACTOR = 1.0

# 선명도(sharpness) 향상 강도 (0=없음, 1=약함, 2=중간, 3=강함)
SHARPEN_STRENGTH = 0

# 이진화(binarization) 방식
# 'none': 이진화 안함 (원본 컬러/그레이 유지)
# 'otsu': 자동 임계값 (일반적으로 가장 좋음)
# 'adaptive': 적응형 임계값 (배경이 고르지 않은 경우)
BINARIZATION_METHOD = 'none'

# 적응형 임계값 사용 시 블록 크기 (홀수여야 함)
ADAPTIVE_BLOCK_SIZE = 25

# 기울어짐 자동 보정 여부
AUTO_DESKEW = False

# ==================== 2단 컬럼 처리 설정 ====================
# 2단 컬럼 자동 감지 및 처리 여부
AUTO_DETECT_COLUMNS = False

# 컬럼 감지 모드
# 'auto': 자동 감지 (페이지별로 1단/2단 판단)
# 'single': 항상 1단으로 처리 (Tesseract가 자동 처리)
# 'double': 항상 2단으로 처리 (왼쪽→오른쪽 순서)
COLUMN_MODE = 'single'

# 컬럼 간 최소 간격 (픽셀) - 이 값보다 큰 빈 공간이 있으면 2단으로 판단
COLUMN_GAP_THRESHOLD = 50

# 2단 판정을 위한 최소 컬럼 높이 비율 (0.0~1.0)
# 텍스트 영역의 높이가 페이지 높이의 이 비율 이상이어야 2단으로 판단
COLUMN_HEIGHT_RATIO = 0.3

# 여백 자동 제거 여부
AUTO_CROP_MARGINS = False

# ==================== OCR 설정 ====================
# Tesseract OCR 언어 설정
# 'kor': 한국어만 (한글 문서 권장)
# 'eng': 영어만
# 'kor+eng': 한영 혼용 (오인식 가능성 있음)
OCR_LANG = 'kor'

# Tesseract PSM (Page Segmentation Mode)
# 1: OSD 포함 자동 페이지 분할
# 3: 자동 페이지 분할 (기본) - 2단 컬럼 자동 처리
# 4: 단일 컬럼 텍스트 가정
# 6: 단일 균일 텍스트 블록 가정
OCR_PSM = 3

# Tesseract OEM (OCR Engine Mode)
# 1: Neural nets LSTM engine only (권장)
# 3: Default, based on what is available
OCR_OEM = 3

# OCR 신뢰도 임계값 (0-100, 이 값보다 낮은 인식 결과는 경고)
CONFIDENCE_THRESHOLD = 60

# ==================== 텍스트 후처리 설정 ====================
# 머리말/꼬리말 제거 설정
# 각 페이지 상단/하단에서 제거할 줄 수
HEADER_LINES_TO_REMOVE = 2
FOOTER_LINES_TO_REMOVE = 2

# 페이지 번호 패턴 (정규식)
# 일반적인 페이지 번호 형식을 자동으로 감지하여 제거
PAGE_NUMBER_PATTERNS = [
    r'^\s*-?\s*\d+\s*-?\s*$',  # "- 123 -", "123", " 45 "
    r'^\s*\d+\s*/\s*\d+\s*$',   # "123/456"
    r'^\s*Page\s+\d+\s*$',      # "Page 123"
    r'^\s*\d+\s*페이지\s*$',    # "123 페이지"
]

# 줄바꿈 병합 설정
# 한글 문장이 줄바꿈으로 분리된 경우 자동 병합
MERGE_LINE_BREAKS = True

# 병합 시 띄어쓰기 규칙
# True: 한글-한글 사이는 띄어쓰기 없이 병합
# False: 항상 띄어쓰기 추가
KOREAN_SPACING_RULE = True

# 연속된 공백을 하나로 축소
NORMALIZE_SPACES = True

# 빈 줄 정리 (연속된 빈 줄을 최대 n개로 제한)
MAX_CONSECUTIVE_BLANK_LINES = 2

# ==================== 단락 구분 설정 ====================
# 단락 구분 유지 여부 (PDF의 빈 줄로 구분된 단락을 TXT에서도 유지)
PRESERVE_PARAGRAPHS = True

# 단락 구분 감지 방법
# 'blank_line': 빈 줄로 단락 구분
# 'indent': 들여쓰기로 단락 구분
# 'both': 빈 줄 또는 들여쓰기 모두 단락으로 인식
PARAGRAPH_DETECTION = 'blank_line'

# 단락 사이 빈 줄 수 (출력 시)
PARAGRAPH_SPACING = 1

# ==================== 특수 문자 처리 ====================
# OCR 오인식 문자 보정 딕셔너리
# 자주 오인식되는 패턴을 올바른 문자로 교체
CHAR_CORRECTION_MAP = {
    '○': 'O',  # 원 → 대문자 O
    '０': '0',  # 전각 0 → 반각 0
    '１': '1',
    '２': '2',
    '３': '3',
    '４': '4',
    '５': '5',
    '６': '6',
    '７': '7',
    '８': '8',
    '９': '9',
    ''': "'",   # 스마트 따옴표 → 일반 따옴표
    ''': "'",
    '"': '"',
    '"': '"',
    '…': '...',
    '—': '-',
    '–': '-',
}

# ==================== 한글 OCR 보정 설정 ====================
# 한글 글자 사이 불필요한 공백 제거 여부
# OCR이 한글을 개별 글자로 인식하여 공백이 삽입되는 문제 해결
REMOVE_KOREAN_CHAR_SPACES = True

# 한글 단어 내 공백 제거 최대 길이
# 예: "사 랑" → "사랑" (2글자), "사 람 들" → "사람들" (3글자)
KOREAN_WORD_MAX_GAP = 4

# 한글 자모 분리 현상 보정 ("ㄱ ㅏ" → "가")
FIX_KOREAN_JAMO_SEPARATION = True

# 한자 후 공백 유지 (한자는 띄어쓰기가 자연스러움)
PRESERVE_HANJA_SPACES = True

# ==================== 성능 최적화 설정 ====================
# 멀티프로세싱 사용 여부
USE_MULTIPROCESSING = True

# 사용할 CPU 코어 수 (None: 모든 코어 사용, 정수: 지정된 수만큼)
NUM_WORKERS = None

# 메모리 부족 시 임시 파일 사용
USE_DISK_CACHE = True

# 처리 완료 후 임시 파일 자동 삭제
AUTO_CLEANUP_TEMP = True

# ==================== 로깅 설정 ====================
# 로그 레벨 ('DEBUG', 'INFO', 'WARNING', 'ERROR')
LOG_LEVEL = 'INFO'

# 로그 파일 저장 여부
SAVE_LOG_FILE = True

# 진행 상황 표시 여부
SHOW_PROGRESS_BAR = True

# ==================== 출력 설정 ====================
# 출력 텍스트 파일 인코딩
OUTPUT_ENCODING = 'utf-8'

# 페이지 구분자 추가 여부
ADD_PAGE_SEPARATORS = True

# 페이지 구분자 형식
PAGE_SEPARATOR = '\n\n' + '='*80 + f'\n{{page_number}}페이지\n' + '='*80 + '\n\n'

# 메타데이터 추가 (처리 일시, 설정 정보 등)
ADD_METADATA = True
