"""
PDF to TXT 레이아웃 유지 변환 모듈
원본 PDF의 텍스트 배치를 그대로 유지하여 추출
"""
import fitz  # PyMuPDF
import pytesseract
import re
from PIL import Image
from pdf2image import convert_from_path
import os
import sys
from datetime import datetime
from pathlib import Path

# 현재 디렉토리를 모듈 검색 경로에 추가
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import config


class LayoutPreservingExtractor:
    """레이아웃을 유지하면서 텍스트 추출"""
    
    def __init__(self, char_width=8, line_height=16):
        """
        Args:
            char_width: 텍스트 출력 시 문자 하나의 추정 너비 (픽셀)
            line_height: 줄 높이 (픽셀)
        """
        self.char_width = char_width
        self.line_height = line_height
    
    def extract_with_layout(self, pdf_path: str, output_path: str = None) -> str:
        """
        PDF에서 레이아웃을 유지하며 텍스트 추출
        
        Args:
            pdf_path: PDF 파일 경로
            output_path: 출력 파일 경로
            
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
        
        print(f"PDF 레이아웃 유지 변환 시작: {pdf_path.name}")
        
        # PDF 타입 확인
        has_text = self._check_has_text(pdf_path)
        
        if has_text:
            print("→ 텍스트 레이어 감지됨 - PyMuPDF 레이아웃 추출")
            all_pages_text = self._extract_pymupdf_layout(pdf_path)
        else:
            print("→ 스캔 PDF - OCR 레이아웃 추출")
            all_pages_text = self._extract_ocr_layout(pdf_path)
        
        # 결과 저장
        final_text = '\n'.join(all_pages_text)
        
        with open(output_path, 'w', encoding=config.OUTPUT_ENCODING) as f:
            f.write(final_text)
        
        file_size = os.path.getsize(output_path)
        print(f"\n✅ 변환 완료: {output_path}")
        print(f"   파일 크기: {file_size:,} bytes")
        
        return output_path
    
    def _check_has_text(self, pdf_path) -> bool:
        """PDF에 텍스트 레이어가 있는지 확인"""
        try:
            doc = fitz.open(pdf_path)
            text_total = 0
            pages_to_check = min(3, len(doc))
            
            for i in range(pages_to_check):
                text = doc[i].get_text()
                text_total += len(text.strip())
            
            doc.close()
            return text_total / pages_to_check > 100 if pages_to_check > 0 else False
        except:
            return False
    
    def _extract_pymupdf_layout(self, pdf_path) -> list:
        """PyMuPDF로 레이아웃 유지 추출 (텍스트 PDF용) - 2단 컬럼 지원"""
        doc = fitz.open(pdf_path)
        total_pages = len(doc)
        print(f"총 페이지 수: {total_pages}")
        
        all_pages = []
        
        for page_num in range(total_pages):
            page = doc[page_num]
            
            # 페이지 크기
            page_width = page.rect.width
            page_height = page.rect.height
            
            # 단어 단위로 좌표와 함께 추출
            words = page.get_text("words")
            
            if not words:
                all_pages.append(f"\n{'='*80}\n{page_num + 1}페이지\n{'='*80}\n")
                continue
            
            # 2단 컬럼 감지
            column_gap = self._detect_column_gap_pymupdf(words, page_width)
            
            if column_gap:
                # 2단 컬럼: 왼쪽 → 오른쪽 순서로 추출
                left_text = self._extract_column_text_pymupdf(words, page_width, 0, column_gap[0])
                right_text = self._extract_column_text_pymupdf(words, page_width, column_gap[1], page_width)
                
                page_lines = []
                page_lines.append(f"\n{'='*80}")
                page_lines.append(f"{page_num + 1}페이지")
                page_lines.append(f"{'='*80}\n")
                page_lines.append(left_text)
                page_lines.append("")
                page_lines.append(right_text)
                
                all_pages.append('\n'.join(page_lines))
                print(f"  페이지 {page_num + 1}/{total_pages} 완료 (2단 감지)")
            else:
                # 1단: 기존 방식
                page_text = self._extract_single_column_pymupdf(words, page_width)
                
                page_lines = []
                page_lines.append(f"\n{'='*80}")
                page_lines.append(f"{page_num + 1}페이지")
                page_lines.append(f"{'='*80}\n")
                page_lines.append(page_text)
                
                all_pages.append('\n'.join(page_lines))
                print(f"  페이지 {page_num + 1}/{total_pages} 완료 (1단)")
        
        doc.close()
        return all_pages
    
    def _detect_column_gap_pymupdf(self, words, page_width):
        """PyMuPDF 단어 데이터에서 2단 컬럼 갭 감지"""
        x_histogram = {}
        
        for word_data in words:
            x0, y0, x1, y1 = word_data[:4]
            
            for px in range(int(x0), int(x1), 5):
                bucket = px // 10 * 10
                x_histogram[bucket] = x_histogram.get(bucket, 0) + 1
        
        if not x_histogram:
            return None
        
        center = page_width / 2
        search_start = int(center - page_width * 0.15)
        search_end = int(center + page_width * 0.15)
        
        gap_start = None
        gap_end = None
        
        for x in range(search_start, search_end, 10):
            bucket = x // 10 * 10
            count = x_histogram.get(bucket, 0)
            
            if count < 3:
                if gap_start is None:
                    gap_start = x
                gap_end = x + 10
            else:
                if gap_start and gap_end and (gap_end - gap_start) > 15:
                    return (gap_start, gap_end)
                gap_start = None
        
        if gap_start and gap_end and (gap_end - gap_start) > 15:
            return (gap_start, gap_end)
        
        return None
    
    def _extract_column_text_pymupdf(self, words, page_width, x_start, x_end):
        """PyMuPDF: 특정 컬럼 영역의 텍스트 추출 (줄 유지, 단어 간 한 칸)"""
        column_width = x_end - x_start
        scale_y = 10  # 줄 구분용
        
        # 해당 컬럼의 단어만 수집
        lines = {}
        
        for word_data in words:
            x0, y0, x1, y1, word = word_data[:5]
            
            word_center = (x0 + x1) / 2
            if word_center < x_start or word_center > x_end:
                continue
            
            row = int(y0 / scale_y)
            
            if row not in lines:
                lines[row] = []
            
            lines[row].append((x0, word))
        
        # 줄별로 텍스트 조합 (단어 간 한 칸 공백)
        result_lines = []
        
        for row in sorted(lines.keys()):
            words_in_line = sorted(lines[row], key=lambda x: x[0])
            line_text = ' '.join([w[1] for w in words_in_line])
            result_lines.append(line_text)
        
        return '\n'.join(result_lines)
    
    def _extract_single_column_pymupdf(self, words, page_width):
        """PyMuPDF: 1단 텍스트 추출 (줄 유지, 단어 간 한 칸)"""
        scale_y = 10
        
        lines = {}
        
        for word_data in words:
            x0, y0, x1, y1, word = word_data[:5]
            
            row = int(y0 / scale_y)
            
            if row not in lines:
                lines[row] = []
            
            lines[row].append((x0, word))
        
        result_lines = []
        
        for row in sorted(lines.keys()):
            words_in_line = sorted(lines[row], key=lambda x: x[0])
            line_text = ' '.join([w[1] for w in words_in_line])
            result_lines.append(line_text)
        
        return '\n'.join(result_lines)
    
    def _extract_ocr_layout(self, pdf_path) -> list:
        """OCR로 레이아웃 유지 추출 (스캔 PDF용) - 2단 컬럼 지원"""
        # Tesseract 설정
        if os.path.exists(config.TESSERACT_CMD):
            pytesseract.pytesseract.tesseract_cmd = config.TESSERACT_CMD
        
        # PDF를 이미지로 변환
        print("PDF를 이미지로 변환 중...")
        images = convert_from_path(str(pdf_path), dpi=config.PDF_DPI)
        total_pages = len(images)
        print(f"총 페이지 수: {total_pages}")
        
        all_pages = []
        
        for page_num, image in enumerate(images):
            # 이미지 크기
            img_width, img_height = image.size
            
            # 2단 컬럼 감지를 위해 먼저 단어 데이터 추출
            ocr_data = pytesseract.image_to_data(
                image,
                lang=config.OCR_LANG,
                config=f'--oem {config.OCR_OEM} --psm 3',
                output_type=pytesseract.Output.DICT
            )
            
            column_gap = self._detect_column_gap(ocr_data, img_width)
            
            if column_gap:
                # 2단 컬럼: 이미지를 반으로 나눠서 각각 OCR
                mid_point = (column_gap[0] + column_gap[1]) // 2
                
                # 왼쪽 컬럼 이미지 크롭
                left_img = image.crop((0, 0, mid_point, img_height))
                # 오른쪽 컬럼 이미지 크롭
                right_img = image.crop((mid_point, 0, img_width, img_height))
                
                # 각 컬럼별로 OCR (PSM 6: 단일 텍스트 블록)
                left_text = pytesseract.image_to_string(
                    left_img,
                    lang=config.OCR_LANG,
                    config=f'--oem {config.OCR_OEM} --psm 6'
                )
                right_text = pytesseract.image_to_string(
                    right_img,
                    lang=config.OCR_LANG,
                    config=f'--oem {config.OCR_OEM} --psm 6'
                )
                
                # 후처리: 연속 공백 제거
                left_text = self._postprocess_ocr_text(left_text)
                right_text = self._postprocess_ocr_text(right_text)
                
                page_lines = []
                page_lines.append(f"\n{'='*80}")
                page_lines.append(f"{page_num + 1}페이지")
                page_lines.append(f"{'='*80}\n")
                page_lines.append(left_text)
                page_lines.append("")  # 단 구분 빈 줄
                page_lines.append(right_text)
                
                all_pages.append('\n'.join(page_lines))
                print(f"  페이지 {page_num + 1}/{total_pages} 완료 (2단 감지)")
            else:
                # 1단: image_to_string 사용 (PSM 6)
                page_text = pytesseract.image_to_string(
                    image,
                    lang=config.OCR_LANG,
                    config=f'--oem {config.OCR_OEM} --psm 6'
                )
                
                # 후처리: 연속 공백 제거
                page_text = self._postprocess_ocr_text(page_text)
                
                page_lines = []
                page_lines.append(f"\n{'='*80}")
                page_lines.append(f"{page_num + 1}페이지")
                page_lines.append(f"{'='*80}\n")
                page_lines.append(page_text)
                
                all_pages.append('\n'.join(page_lines))
                print(f"  페이지 {page_num + 1}/{total_pages} 완료 (1단)")
        
        return all_pages
    
    def _postprocess_ocr_text(self, text: str) -> str:
        """OCR 텍스트 후처리: 한글 글자 사이의 불필요한 공백 제거"""
        lines = text.split('\n')
        processed_lines = []
        
        for line in lines:
            # 1. 단일 한글 글자들 사이의 공백 제거 (예: "시 적 표 현" -> "시적표현")
            # 글자 하나+공백+글자 하나 패턴을 반복적으로 제거
            prev = None
            while prev != line:
                prev = line
                # 단일 한글 글자 사이 공백 제거
                line = re.sub(r'(?<![^\s])([가-힣])\s+(?=[가-힣](?:\s|$|[^가-힣]))', r'\1', line)
                line = re.sub(r'([가-힣])\s+([가-힣])(?=\s|$|[^가-힣])', r'\1\2', line)
            
            # 2. 여전히 남아있는 단일 글자+공백+단일 글자 패턴 제거
            # 더 공격적으로: 한글 글자 사이 단일 공백 제거 (단, 2글자 이상 단어 뒤 공백은 유지)
            tokens = line.split()
            if tokens:
                result = []
                i = 0
                while i < len(tokens):
                    token = tokens[i]
                    # 현재 토큰이 단일 한글 글자인지 확인
                    if len(token) == 1 and re.match(r'^[가-힣]$', token):
                        # 연속된 단일 글자들을 모음
                        combined = token
                        while i + 1 < len(tokens) and len(tokens[i + 1]) == 1 and re.match(r'^[가-힣]$', tokens[i + 1]):
                            i += 1
                            combined += tokens[i]
                        result.append(combined)
                    else:
                        result.append(token)
                    i += 1
                line = ' '.join(result)
            
            # 3. 연속된 공백을 한 칸으로
            line = re.sub(r' {2,}', ' ', line)
            
            # 4. 줄 앞뒤 공백 제거
            line = line.strip()
            
            processed_lines.append(line)
        
        return '\n'.join(processed_lines)
    
    def _detect_column_gap(self, ocr_data, img_width):
        """2단 컬럼 갭 감지"""
        # 각 x 위치별 단어 수 계산
        x_histogram = {}
        
        for i in range(len(ocr_data['text'])):
            text = ocr_data['text'][i].strip()
            if not text:
                continue
            
            x = ocr_data['left'][i]
            w = ocr_data['width'][i]
            
            # 단어가 차지하는 x 범위 기록
            for px in range(x, x + w, 10):
                bucket = px // 20 * 20
                x_histogram[bucket] = x_histogram.get(bucket, 0) + 1
        
        if not x_histogram:
            return None
        
        # 중앙 부근에서 빈 영역 찾기
        center = img_width // 2
        search_start = int(center - img_width * 0.15)
        search_end = int(center + img_width * 0.15)
        
        # 빈 영역 찾기 (연속된 빈 버킷)
        gap_start = None
        gap_end = None
        
        for x in range(search_start, search_end, 20):
            bucket = x // 20 * 20
            count = x_histogram.get(bucket, 0)
            
            if count < 3:  # 거의 비어있음
                if gap_start is None:
                    gap_start = x
                gap_end = x + 20
            else:
                if gap_start and gap_end and (gap_end - gap_start) > 30:
                    return (gap_start, gap_end)
                gap_start = None
        
        if gap_start and gap_end and (gap_end - gap_start) > 30:
            return (gap_start, gap_end)
        
        return None


def main():
    """메인 함수"""
    if len(sys.argv) < 2:
        print("=" * 60)
        print("PDF to TXT 레이아웃 유지 변환기")
        print("=" * 60)
        print()
        print("사용법:")
        print("  python pdf_layout_extractor.py <PDF파일경로> [출력경로]")
        print()
        print("특징:")
        print("  - 텍스트 PDF: PyMuPDF로 직접 추출")
        print("  - 스캔 PDF: OCR (Tesseract) 사용")
        print("  - 2단 컬럼: 왼쪽 → 오른쪽 순서로 추출")
        print("  - 한글 OCR 후처리로 띄어쓰기 정리")
        sys.exit(1)
    
    pdf_path = sys.argv[1]
    output_path = sys.argv[2] if len(sys.argv) > 2 else None
    
    extractor = LayoutPreservingExtractor(char_width=7, line_height=14)
    extractor.extract_with_layout(pdf_path, output_path)


if __name__ == "__main__":
    main()
