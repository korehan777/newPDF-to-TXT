"""
PDF 텍스트 추출 모듈 (PyMuPDF 사용)
텍스트 레이어가 있는 PDF에서 직접 텍스트 추출 - OCR보다 훨씬 정확
"""
import fitz  # PyMuPDF
import os
import sys
from datetime import datetime
from pathlib import Path

# 현재 디렉토리를 모듈 검색 경로에 추가
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import config


def check_pdf_has_text(pdf_path: str) -> bool:
    """
    PDF에 텍스트 레이어가 있는지 확인
    
    Returns:
        True: 텍스트 추출 가능 (디지털 PDF)
        False: OCR 필요 (스캔 PDF)
    """
    try:
        doc = fitz.open(pdf_path)
        # 첫 3페이지에서 텍스트 확인
        text_total = 0
        pages_to_check = min(3, len(doc))
        
        for i in range(pages_to_check):
            text = doc[i].get_text()
            text_total += len(text.strip())
        
        doc.close()
        
        # 페이지당 평균 100자 이상이면 텍스트 레이어 있음으로 판단
        avg_chars = text_total / pages_to_check if pages_to_check > 0 else 0
        return avg_chars > 100
        
    except Exception as e:
        print(f"PDF 확인 오류: {e}")
        return False


def extract_text_from_pdf(pdf_path: str, output_path: str = None) -> str:
    """
    PDF에서 직접 텍스트 추출 (PyMuPDF 사용)
    
    Args:
        pdf_path: PDF 파일 경로
        output_path: 출력 파일 경로 (None이면 자동 생성)
        
    Returns:
        출력 파일 경로
    """
    pdf_path = Path(pdf_path)
    
    if not pdf_path.exists():
        raise FileNotFoundError(f"PDF 파일을 찾을 수 없습니다: {pdf_path}")
    
    # 출력 경로 설정
    if output_path is None:
        output_path = os.path.join(
            config.OUTPUT_DIR,
            f"{pdf_path.stem}_{datetime.now():%Y%m%d_%H%M%S}.txt"
        )
    
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    
    print(f"PDF 텍스트 추출 시작: {pdf_path.name}")
    print(f"출력 경로: {output_path}")
    
    # PDF 열기
    doc = fitz.open(pdf_path)
    total_pages = len(doc)
    print(f"총 페이지 수: {total_pages}")
    
    all_text = []
    
    # 메타데이터 추가
    if config.ADD_METADATA:
        all_text.append("=" * 80)
        all_text.append("PDF to TXT 변환 결과")
        all_text.append("=" * 80)
        all_text.append(f"원본 파일: {pdf_path.name}")
        all_text.append(f"변환 일시: {datetime.now():%Y-%m-%d %H:%M:%S}")
        all_text.append(f"총 페이지: {total_pages}")
        all_text.append(f"추출 방식: PyMuPDF 직접 추출 (텍스트 레이어)")
        all_text.append("=" * 80)
        all_text.append("")
    
    # 각 페이지 처리
    total_chars = 0
    for page_num in range(total_pages):
        page = doc[page_num]
        
        # 텍스트 추출 (레이아웃 유지)
        text = page.get_text("text")  # "text" 모드: 읽기 순서대로
        
        # 후처리
        text = text.strip()
        total_chars += len(text)
        
        # 페이지 구분
        if config.ADD_PAGE_SEPARATORS:
            all_text.append("\n" + "=" * 80)
            all_text.append(f"{page_num + 1}페이지")
            all_text.append("=" * 80 + "\n")
        
        all_text.append(text)
        
        print(f"  페이지 {page_num + 1}/{total_pages} 완료 ({len(text)}자)")
    
    doc.close()
    
    # 결과 저장
    final_text = "\n\n".join(all_text)
    
    with open(output_path, 'w', encoding=config.OUTPUT_ENCODING) as f:
        f.write(final_text)
    
    # 통계 출력
    total_lines = final_text.count('\n') + 1
    file_size = os.path.getsize(output_path)
    
    print("\n" + "=" * 80)
    print("변환 통계")
    print("=" * 80)
    print(f"총 페이지 수:          {total_pages:>10}")
    print(f"총 문자 수:            {total_chars:>10,}")
    print(f"총 줄 수:              {total_lines:>10,}")
    print(f"파일 크기:             {file_size:>10,} bytes")
    print("=" * 80)
    
    print(f"\n✅ 변환 완료: {output_path}")
    return output_path


def main():
    """메인 함수"""
    if len(sys.argv) < 2:
        print("사용법: python pdf_extractor.py <PDF파일경로>")
        print("")
        print("예시:")
        print("  python pdf_extractor.py input/문서.pdf")
        print("  python pdf_extractor.py input/문서.pdf output/결과.txt")
        sys.exit(1)
    
    pdf_path = sys.argv[1]
    output_path = sys.argv[2] if len(sys.argv) > 2 else None
    
    # PDF 텍스트 레이어 확인
    if check_pdf_has_text(pdf_path):
        print("✓ 텍스트 레이어 감지됨 - PyMuPDF로 직접 추출")
        extract_text_from_pdf(pdf_path, output_path)
    else:
        print("✗ 텍스트 레이어 없음 - OCR 필요")
        print("  → python pdf_to_text.py 사용")


if __name__ == "__main__":
    main()
