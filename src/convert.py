"""
PDF to TXT 자동 변환 스크립트
- 텍스트 레이어가 있는 PDF: PyMuPDF로 직접 추출
- 스캔 PDF (이미지만 있는 경우): OCR 사용
- 레이아웃 유지 모드: 원본 배치 그대로 추출 (기본값)
"""
import sys
import os
from pathlib import Path

# 현재 디렉토리를 모듈 검색 경로에 추가
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from pdf_extractor import check_pdf_has_text, extract_text_from_pdf
from pdf_layout_extractor import LayoutPreservingExtractor


def main():
    """메인 함수 - 자동으로 최적의 방법 선택"""
    if len(sys.argv) < 2:
        print("=" * 60)
        print("PDF to TXT 자동 변환기")
        print("=" * 60)
        print()
        print("사용법:")
        print("  python convert.py <PDF파일경로> [출력경로] [옵션]")
        print()
        print("옵션:")
        print("  --layout    레이아웃 유지 모드 (기본값)")
        print("  --text      텍스트만 추출 모드")
        print()
        print("예시:")
        print("  python convert.py input/문서.pdf")
        print("  python convert.py input/문서.pdf --text")
        print()
        sys.exit(1)
    
    pdf_path = sys.argv[1]
    output_path = None
    layout_mode = True  # 기본값: 레이아웃 유지
    
    # 인자 파싱
    for arg in sys.argv[2:]:
        if arg == '--layout':
            layout_mode = True
        elif arg == '--text':
            layout_mode = False
        elif not arg.startswith('--'):
            output_path = arg
    
    # PDF 파일 존재 확인
    if not os.path.exists(pdf_path):
        print(f"❌ 오류: 파일을 찾을 수 없습니다: {pdf_path}")
        sys.exit(1)
    
    print("=" * 60)
    print("PDF to TXT 자동 변환기")
    print("=" * 60)
    print(f"입력 파일: {pdf_path}")
    print(f"변환 모드: {'레이아웃 유지' if layout_mode else '텍스트만'}")
    print()
    
    if layout_mode:
        # 레이아웃 유지 모드
        extractor = LayoutPreservingExtractor(char_width=7, line_height=14)
        extractor.extract_with_layout(pdf_path, output_path)
    else:
        # 텍스트만 추출 모드
        print("PDF 유형 분석 중...")
        
        if check_pdf_has_text(pdf_path):
            print("✓ 텍스트 레이어 감지됨")
            print("→ PyMuPDF 직접 추출 모드")
            print()
            extract_text_from_pdf(pdf_path, output_path)
        else:
            print("✗ 텍스트 레이어 없음 (스캔 PDF)")
            print("→ Tesseract OCR 모드")
            print()
            from pdf_to_text import PDFToTextConverter
            converter = PDFToTextConverter()
            converter.convert_pdf_to_text(pdf_path, output_path)


if __name__ == "__main__":
    main()
