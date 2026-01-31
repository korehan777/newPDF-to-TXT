"""
PDF to TXT 변환 메인 스크립트
대용량 스캔 PDF를 고품질 텍스트로 변환
"""
import sys
import os
import logging
from datetime import datetime
from pathlib import Path
import shutil
import gc

# 현재 디렉토리를 모듈 검색 경로에 추가
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import config
from image_preprocessor import ImagePreprocessor
from text_postprocessor import TextPostprocessor

from pdf2image import convert_from_path
import pytesseract
from PIL import Image
from tqdm import tqdm
import numpy as np


class PDFToTextConverter:
    """PDF to TXT 변환기 메인 클래스"""
    
    def __init__(self):
        """초기화"""
        self.setup_logging()
        self.setup_tesseract()
        self.preprocessor = ImagePreprocessor(config)
        self.postprocessor = TextPostprocessor(config)
        self.logger = logging.getLogger(__name__)
        
        # 디렉토리 생성
        for directory in [config.INPUT_DIR, config.OUTPUT_DIR, config.TEMP_DIR]:
            os.makedirs(directory, exist_ok=True)
    
    def setup_logging(self):
        """로깅 설정"""
        log_format = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        
        # 콘솔 핸들러
        console_handler = logging.StreamHandler()
        console_handler.setLevel(getattr(logging, config.LOG_LEVEL))
        console_handler.setFormatter(logging.Formatter(log_format))
        
        # 루트 로거 설정
        root_logger = logging.getLogger()
        root_logger.setLevel(logging.DEBUG)
        root_logger.addHandler(console_handler)
        
        # 로그 파일 핸들러
        if config.SAVE_LOG_FILE:
            log_file = os.path.join(config.OUTPUT_DIR, 
                                   f'conversion_{datetime.now():%Y%m%d_%H%M%S}.log')
            file_handler = logging.FileHandler(log_file, encoding='utf-8')
            file_handler.setLevel(logging.DEBUG)
            file_handler.setFormatter(logging.Formatter(log_format))
            root_logger.addHandler(file_handler)
    
    def setup_tesseract(self):
        """Tesseract 설정"""
        if os.path.exists(config.TESSERACT_CMD):
            pytesseract.pytesseract.tesseract_cmd = config.TESSERACT_CMD
        else:
            self.logger.warning(f"Tesseract 경로를 찾을 수 없음: {config.TESSERACT_CMD}")
    
    def convert_pdf_to_text(self, pdf_path, output_path=None):
        """
        PDF 파일을 텍스트로 변환
        
        Args:
            pdf_path: PDF 파일 경로
            output_path: 출력 텍스트 파일 경로 (None이면 자동 생성)
            
        Returns:
            str: 출력 파일 경로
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
        
        self.logger.info(f"PDF 변환 시작: {pdf_path.name}")
        self.logger.info(f"출력 경로: {output_path}")
        
        # 메모리 정보 출력
        self._log_memory_usage()
        
        try:
            # 1. PDF 정보 확인
            total_pages = self._get_pdf_page_count(pdf_path)
            self.logger.info(f"총 페이지 수: {total_pages}")
            
            # 2. 배치 단위로 처리
            for batch_start in range(0, total_pages, config.BATCH_SIZE):
                batch_end = min(batch_start + config.BATCH_SIZE, total_pages)
                self._process_batch(pdf_path, batch_start, batch_end, total_pages)
                
                # 메모리 정리
                gc.collect()
            
            # 3. 텍스트 후처리
            self.logger.info("텍스트 후처리 시작...")
            final_text = self.postprocessor.process_all()
            
            # 4. 메타데이터 추가
            if config.ADD_METADATA:
                final_text = self._add_metadata(pdf_path, final_text)
            
            # 5. 결과 저장
            self._save_result(final_text, output_path)
            
            # 6. 통계 출력
            self._print_statistics()
            
            # 7. 임시 파일 정리
            if config.AUTO_CLEANUP_TEMP:
                self._cleanup_temp_files()
            
            self.logger.info(f"변환 완료: {output_path}")
            return output_path
            
        except Exception as e:
            self.logger.error(f"변환 중 오류 발생: {str(e)}", exc_info=True)
            raise
    
    def _get_pdf_page_count(self, pdf_path):
        """
        PDF 페이지 수 확인
        
        Args:
            pdf_path: PDF 파일 경로
            
        Returns:
            int: 페이지 수
        """
        # 첫 페이지만 변환하여 페이지 수 확인
        try:
            # PyMuPDF로 빠르게 확인
            import fitz  # PyMuPDF
            doc = fitz.open(pdf_path)
            count = len(doc)
            doc.close()
            return count
        except ImportError:
            # pdf2image로 확인 (느림)
            images = convert_from_path(
                str(pdf_path),
                dpi=72,  # 낮은 DPI로 빠르게
                first_page=1,
                last_page=1
            )
            # 실제로는 전체 페이지 수를 알 수 없으므로 추정
            self.logger.warning("PyMuPDF가 설치되지 않아 정확한 페이지 수를 확인할 수 없습니다.")
            return 999  # 임시값
    
    def _process_batch(self, pdf_path, start_page, end_page, total_pages):
        """
        배치 단위로 PDF 페이지 처리
        
        Args:
            pdf_path: PDF 파일 경로
            start_page: 시작 페이지 (0-based)
            end_page: 종료 페이지 (exclusive)
            total_pages: 전체 페이지 수
        """
        batch_size = end_page - start_page
        self.logger.info(f"배치 처리 중: {start_page+1}~{end_page} / {total_pages}")
        
        # PDF를 이미지로 변환
        self.logger.info("PDF를 이미지로 변환 중...")
        
        # thread_count 설정 (None이면 기본값 1 사용)
        thread_count = config.NUM_WORKERS if config.NUM_WORKERS else 1
        if not config.USE_MULTIPROCESSING:
            thread_count = 1
        
        images = convert_from_path(
            str(pdf_path),
            dpi=config.PDF_DPI,
            first_page=start_page + 1,  # 1-based
            last_page=end_page,
            thread_count=thread_count
        )
        
        # 각 페이지 처리
        progress_desc = f"페이지 {start_page+1}-{end_page}"
        for idx, image in enumerate(tqdm(images, 
                                         desc=progress_desc, 
                                         disable=not config.SHOW_PROGRESS_BAR)):
            page_number = start_page + idx + 1
            self._process_page(image, page_number)
        
        # 메모리 해제
        del images
        gc.collect()
    
    def _process_page(self, image, page_number):
        """
        단일 페이지 처리 (2단 컬럼 지원)
        
        Args:
            image: PIL Image
            page_number: 페이지 번호
        """
        try:
            # PIL Image를 numpy array로 변환
            img_array = np.array(image)
            
            # 2단 컬럼 감지 여부 확인
            if config.AUTO_DETECT_COLUMNS and config.COLUMN_MODE != 'single':
                columns = self.preprocessor.detect_columns(img_array)
            else:
                columns = None
            
            if columns:
                # 2단 컬럼인 경우: 왼쪽 -> 오른쪽 순서로 처리
                self.logger.debug(f"페이지 {page_number}: 2단 컬럼 감지됨")
                column_images = self.preprocessor.split_by_columns(img_array, columns)
                
                all_text_parts = []
                for col_idx, col_img in enumerate(column_images):
                    col_text = self._ocr_image(col_img, page_number, col_idx + 1)
                    all_text_parts.append(col_text)
                
                # 컬럼 간 구분 (빈 줄 추가)
                page_text = '\n\n'.join(all_text_parts)
            else:
                # 1단인 경우 또는 Tesseract가 자동 처리
                if config.USE_PREPROCESSING:
                    # 전처리 사용
                    processed_img = self.preprocessor.preprocess(image)
                else:
                    # 전처리 없이 원본 사용 (한글 인식률 향상)
                    processed_img = image
                
                page_text = self._ocr_image(processed_img, page_number)
            
            # 후처리기에 추가
            self.postprocessor.add_page(page_text, page_number)
            
            self.logger.debug(f"페이지 {page_number} 처리 완료 ({len(page_text)}자)")
            
        except Exception as e:
            self.logger.error(f"페이지 {page_number} 처리 중 오류: {str(e)}")
            # 빈 텍스트로 추가
            self.postprocessor.add_page("", page_number)
    
    def _ocr_image(self, image, page_number, column_number=None):
        """
        이미지에서 텍스트 추출 (OCR)
        
        Args:
            image: 이미지 (PIL Image 또는 numpy array)
            page_number: 페이지 번호
            column_number: 컬럼 번호 (2단인 경우)
            
        Returns:
            str: 추출된 텍스트
        """
        # 컬럼 이미지인 경우 전처리 수행 (설정에 따라)
        if column_number is not None and config.USE_PREPROCESSING:
            image = self.preprocessor.preprocess(image)
        
        custom_config = f'--oem {config.OCR_OEM} --psm {config.OCR_PSM}'
        
        # Tesseract로 텍스트 추출 (레이아웃 정보 포함)
        ocr_data = pytesseract.image_to_data(
            image,
            lang=config.OCR_LANG,
            config=custom_config,
            output_type=pytesseract.Output.DICT
        )
        
        # 텍스트를 줄 단위로 조합 (단락 구분 유지)
        lines_dict = {}  # {block_num: {line_num: [words]}}
        low_confidence_count = 0
        
        for i, conf in enumerate(ocr_data['conf']):
            if conf == -1:
                continue
            
            text = ocr_data['text'][i].strip()
            if not text:
                continue
            
            block_num = ocr_data['block_num'][i]
            line_num = ocr_data['line_num'][i]
            
            if int(conf) < config.CONFIDENCE_THRESHOLD:
                low_confidence_count += 1
                self.logger.debug(f"낮은 신뢰도 ({conf}): {text}")
            
            if block_num not in lines_dict:
                lines_dict[block_num] = {}
            if line_num not in lines_dict[block_num]:
                lines_dict[block_num][line_num] = []
            
            lines_dict[block_num][line_num].append(text)
        
        # 블록과 줄 순서대로 텍스트 조합
        result_lines = []
        prev_block = None
        
        for block_num in sorted(lines_dict.keys()):
            # 블록이 바뀌면 빈 줄 추가 (단락 구분)
            if prev_block is not None and config.PRESERVE_PARAGRAPHS:
                result_lines.append('')  # 단락 구분을 위한 빈 줄
            
            for line_num in sorted(lines_dict[block_num].keys()):
                words = lines_dict[block_num][line_num]
                line_text = ' '.join(words)
                result_lines.append(line_text)
            
            prev_block = block_num
        
        page_text = '\n'.join(result_lines)
        
        # 신뢰도 경고
        total_words = len([t for t in ocr_data['text'] if t.strip()])
        if low_confidence_count > 0 and total_words > 0:
            ratio = low_confidence_count / total_words * 100
            col_info = f" 컬럼{column_number}" if column_number else ""
            if ratio > 30:
                self.logger.warning(
                    f"페이지 {page_number}{col_info}: 낮은 신뢰도 단어 "
                    f"{low_confidence_count}개 ({ratio:.1f}%)"
                )
        
        return page_text
    
    def _add_metadata(self, pdf_path, text):
        """
        메타데이터 추가
        
        Args:
            pdf_path: PDF 파일 경로
            text: 변환된 텍스트
            
        Returns:
            str: 메타데이터가 추가된 텍스트
        """
        metadata = []
        metadata.append("=" * 80)
        metadata.append("PDF to TXT 변환 결과")
        metadata.append("=" * 80)
        metadata.append(f"원본 파일: {pdf_path.name}")
        metadata.append(f"변환 일시: {datetime.now():%Y-%m-%d %H:%M:%S}")
        metadata.append(f"총 페이지: {len(self.postprocessor.page_texts)}")
        
        # 설정 정보
        metadata.append("\n[변환 설정]")
        metadata.append(f"DPI: {config.PDF_DPI}")
        metadata.append(f"OCR 언어: {config.OCR_LANG}")
        metadata.append(f"이진화 방법: {config.BINARIZATION_METHOD}")
        metadata.append(f"대비 향상: {config.CONTRAST_FACTOR}x")
        
        # 통계 정보
        stats = self.postprocessor.get_statistics()
        metadata.append("\n[통계]")
        metadata.append(f"총 문자 수: {stats['total_characters']:,}")
        metadata.append(f"총 줄 수: {stats['total_lines']:,}")
        metadata.append(f"페이지당 평균 문자 수: {stats['avg_chars_per_page']:,}")
        
        metadata.append("=" * 80)
        metadata.append("\n")
        
        return '\n'.join(metadata) + text
    
    def _save_result(self, text, output_path):
        """
        결과 저장
        
        Args:
            text: 저장할 텍스트
            output_path: 출력 경로
        """
        with open(output_path, 'w', encoding=config.OUTPUT_ENCODING) as f:
            f.write(text)
        
        file_size = os.path.getsize(output_path)
        self.logger.info(f"결과 저장 완료: {output_path} ({file_size:,} bytes)")
    
    def _print_statistics(self):
        """통계 출력"""
        stats = self.postprocessor.get_statistics()
        
        print("\n" + "=" * 80)
        print("변환 통계")
        print("=" * 80)
        print(f"총 페이지 수:        {stats['total_pages']:>10,}")
        print(f"총 문자 수:          {stats['total_characters']:>10,}")
        print(f"총 줄 수:            {stats['total_lines']:>10,}")
        print(f"페이지당 평균 문자:  {stats['avg_chars_per_page']:>10,}")
        print("=" * 80 + "\n")
    
    def _log_memory_usage(self):
        """메모리 사용량 로깅"""
        try:
            import psutil
            process = psutil.Process()
            memory_info = process.memory_info()
            memory_mb = memory_info.rss / 1024 / 1024
            self.logger.info(f"현재 메모리 사용량: {memory_mb:.1f} MB")
        except ImportError:
            self.logger.debug("psutil이 설치되지 않아 메모리 정보를 표시할 수 없습니다.")
    
    def _cleanup_temp_files(self):
        """임시 파일 정리"""
        if os.path.exists(config.TEMP_DIR):
            try:
                shutil.rmtree(config.TEMP_DIR)
                os.makedirs(config.TEMP_DIR, exist_ok=True)
                self.logger.info("임시 파일 정리 완료")
            except Exception as e:
                self.logger.warning(f"임시 파일 정리 실패: {str(e)}")


def main():
    """메인 함수"""
    import argparse
    
    parser = argparse.ArgumentParser(
        description='대용량 스캔 PDF를 고품질 텍스트로 변환',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
사용 예시:
  python pdf_to_text.py input.pdf
  python pdf_to_text.py input.pdf -o output.txt
  python pdf_to_text.py input.pdf --dpi 500
        """
    )
    
    parser.add_argument('input', help='입력 PDF 파일 경로')
    parser.add_argument('-o', '--output', help='출력 텍스트 파일 경로')
    parser.add_argument('--dpi', type=int, help=f'PDF 해상도 (기본값: {config.PDF_DPI})')
    parser.add_argument('--lang', help=f'OCR 언어 (기본값: {config.OCR_LANG})')
    parser.add_argument('--no-progress', action='store_true', help='진행 표시줄 숨기기')
    
    args = parser.parse_args()
    
    # 설정 오버라이드
    if args.dpi:
        config.PDF_DPI = args.dpi
    if args.lang:
        config.OCR_LANG = args.lang
    if args.no_progress:
        config.SHOW_PROGRESS_BAR = False
    
    # 변환 실행
    converter = PDFToTextConverter()
    
    try:
        output_path = converter.convert_pdf_to_text(args.input, args.output)
        print(f"\n✅ 변환 완료: {output_path}")
        return 0
    except Exception as e:
        print(f"\n❌ 오류 발생: {str(e)}")
        return 1


if __name__ == '__main__':
    sys.exit(main())
