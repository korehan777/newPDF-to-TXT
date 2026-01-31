"""
텍스트 후처리 모듈
OCR 결과 텍스트를 정제하고 가독성을 향상
"""
import re
import logging
from typing import List, Dict

logger = logging.getLogger(__name__)


class TextPostprocessor:
    """텍스트 후처리 클래스"""
    
    def __init__(self, config):
        """
        Args:
            config: 설정 모듈 (config.py)
        """
        self.config = config
        self.page_texts = []  # 각 페이지의 텍스트 저장
        
    def add_page(self, text, page_number):
        """
        페이지 텍스트 추가
        
        Args:
            text: 페이지 텍스트
            page_number: 페이지 번호
        """
        self.page_texts.append({
            'page_number': page_number,
            'text': text,
            'cleaned': None
        })
    
    def process_all(self):
        """
        모든 페이지 후처리 수행
        
        Returns:
            str: 최종 처리된 전체 텍스트
        """
        logger.info(f"텍스트 후처리 시작: {len(self.page_texts)}페이지")
        
        # 1. 각 페이지 개별 처리
        for page_data in self.page_texts:
            text = page_data['text']
            
            # 문자 보정
            text = self._correct_characters(text)
            
            # 머리말/꼬리말 제거
            text = self._remove_header_footer(text)
            
            # 페이지 번호 제거
            text = self._remove_page_numbers(text)
            
            page_data['cleaned'] = text
        
        # 2. 전체 텍스트 병합 및 처리
        full_text = self._merge_pages()
        
        # 3. 줄바꿈 병합
        if self.config.MERGE_LINE_BREAKS:
            full_text = self._merge_line_breaks(full_text)
        
        # 4. 공백 정규화
        if self.config.NORMALIZE_SPACES:
            full_text = self._normalize_spaces(full_text)
        
        # 5. 빈 줄 정리
        full_text = self._clean_blank_lines(full_text)
        
        logger.info("텍스트 후처리 완료")
        return full_text
    
    def _correct_characters(self, text):
        """
        잘못 인식된 문자 보정
        
        Args:
            text: 입력 텍스트
            
        Returns:
            str: 보정된 텍스트
        """
        # 설정된 문자 보정 맵 적용
        for wrong, correct in self.config.CHAR_CORRECTION_MAP.items():
            text = text.replace(wrong, correct)
        
        # 한글 글자 사이 불필요한 공백 제거
        if self.config.REMOVE_KOREAN_CHAR_SPACES:
            text = self._remove_korean_char_spaces(text)
        
        # 추가 보정 패턴
        corrections = [
            # 한글 자모 분리 현상 보정 (예: "ㄱ ㅏ" -> "가")
            (r'([ㄱ-ㅎ])\s+([ㅏ-ㅣ])', r'\1\2'),
            
            # 연속된 특수문자 정리
            (r'[․·]{2,}', '...'),
            (r'-{3,}', '---'),
            (r'={3,}', '==='),
            
            # 괄호 안쪽 공백 제거
            (r'\(\s+', '('),
            (r'\s+\)', ')'),
            (r'\[\s+', '['),
            (r'\s+\]', ']'),
            (r'\{\s+', '{'),
            (r'\s+\}', '}'),
            (r'<\s+', '<'),
            (r'\s+>', '>'),
            
            # 구두점 앞 공백 제거
            (r'\s+([,.!?;:])', r'\1'),
            
            # 따옴표 내부 공백 정리
            (r'"\s+', '"'),
            (r'\s+"', '"'),
            (r"'\s+", "'"),
            (r"\s+'", "'"),
        ]
        
        for pattern, replacement in corrections:
            text = re.sub(pattern, replacement, text)
        
        return text
    
    def _remove_korean_char_spaces(self, text):
        """
        한글 글자 사이의 불필요한 공백 제거 (OCR 오류 수정)
        
        OCR이 한글을 개별 글자로 인식하여 "사 랑" 같이 되는 문제 해결
        단, 정상적인 띄어쓰기는 보존함
        
        Args:
            text: 입력 텍스트
            
        Returns:
            str: 공백이 수정된 텍스트
        """
        # 1단계: 단일 한글 글자들이 연속으로 공백으로 분리된 경우 합침
        # 예: "사 랑 은" → "사랑은", "대 한 민 국" → "대한민국"
        
        words = text.split(' ')
        result = []
        buffer = []
        
        for word in words:
            # 단일 한글 글자인지 확인 (완성형 한글 1글자)
            if len(word) == 1 and self._is_korean_syllable(word):
                buffer.append(word)
            else:
                # 버퍼에 있는 단일 글자들 처리
                if buffer:
                    if len(buffer) >= 2:
                        # 2글자 이상의 단일 글자가 연속되면 합침
                        result.append(''.join(buffer))
                    else:
                        # 1글자만 있으면 그대로 유지
                        result.extend(buffer)
                    buffer = []
                
                # 현재 단어 추가
                if word:
                    result.append(word)
        
        # 마지막 버퍼 처리
        if buffer:
            if len(buffer) >= 2:
                result.append(''.join(buffer))
            else:
                result.extend(buffer)
        
        text = ' '.join(result)
        
        # 2단계: 2글자 한글 단어 + 공백 + 1글자 한글이 연속되는 경우 합침
        # 예: "하는 것" 유지, "했 다" → "했다"
        text = re.sub(r'([가-힣]{1,2}) ([가-힣])(?=\s|$|[^가-힣])', 
                     lambda m: m.group(1) + m.group(2) if len(m.group(1)) <= 2 and len(m.group(2)) == 1 else m.group(0), 
                     text)
        
        # 3단계: 한글 자모 분리 현상 보정
        text = re.sub(r'([ㄱ-ㅎ]) ([ㅏ-ㅣ])', r'\1\2', text)
        
        # 4단계: 문장 부호 후 띄어쓰기 확인
        text = re.sub(r'([.!?])([가-힣])', r'\1 \2', text)
        
        # 5단계: 조사 붙이기 (은, 는, 이, 가, 을, 를, 의, 에, 로, 와, 과, 도, 만, 까지 등)
        # 앞 단어가 짧고 조사가 분리된 경우
        particles = ['은', '는', '이', '가', '을', '를', '의', '에', '로', '와', '과', 
                     '도', '만', '까지', '부터', '에서', '으로', '라고', '이라고', '다']
        for particle in particles:
            # 1-3글자 단어 + 공백 + 조사 → 합침
            pattern = r'([가-힣]{1,3}) (' + particle + r')(?=\s|$|[^가-힣])'
            text = re.sub(pattern, r'\1\2', text)
        
        return text
    
    def _is_korean_syllable(self, char):
        """완성형 한글 음절인지 확인"""
        return len(char) == 1 and '가' <= char <= '힣'
    
    def _remove_header_footer(self, text):
        """
        머리말과 꼬리말 제거
        
        Args:
            text: 입력 텍스트
            
        Returns:
            str: 머리말/꼬리말이 제거된 텍스트
        """
        lines = text.split('\n')
        
        if len(lines) <= (self.config.HEADER_LINES_TO_REMOVE + 
                          self.config.FOOTER_LINES_TO_REMOVE):
            return text
        
        # 상단 줄 제거
        if self.config.HEADER_LINES_TO_REMOVE > 0:
            lines = lines[self.config.HEADER_LINES_TO_REMOVE:]
        
        # 하단 줄 제거
        if self.config.FOOTER_LINES_TO_REMOVE > 0:
            lines = lines[:-self.config.FOOTER_LINES_TO_REMOVE]
        
        return '\n'.join(lines)
    
    def _remove_page_numbers(self, text):
        """
        페이지 번호 제거
        
        Args:
            text: 입력 텍스트
            
        Returns:
            str: 페이지 번호가 제거된 텍스트
        """
        lines = text.split('\n')
        cleaned_lines = []
        
        for line in lines:
            # 각 페이지 번호 패턴과 매칭
            is_page_number = False
            for pattern in self.config.PAGE_NUMBER_PATTERNS:
                if re.match(pattern, line.strip()):
                    is_page_number = True
                    logger.debug(f"페이지 번호 제거: {line.strip()}")
                    break
            
            if not is_page_number:
                cleaned_lines.append(line)
        
        return '\n'.join(cleaned_lines)
    
    def _merge_pages(self):
        """
        페이지들을 하나의 텍스트로 병합
        
        Returns:
            str: 병합된 텍스트
        """
        merged_parts = []
        
        for page_data in self.page_texts:
            if self.config.ADD_PAGE_SEPARATORS:
                separator = self.config.PAGE_SEPARATOR.format(
                    page_number=page_data['page_number']
                )
                merged_parts.append(separator)
            
            merged_parts.append(page_data['cleaned'])
        
        return '\n'.join(merged_parts)
    
    def _merge_line_breaks(self, text):
        """
        불필요한 줄바꿈 병합 (한글 띄어쓰기 규칙 적용, 단락 구분 유지)
        
        Args:
            text: 입력 텍스트
            
        Returns:
            str: 줄바꿈이 병합된 텍스트
        """
        lines = text.split('\n')
        merged_lines = []
        buffer = ""
        blank_line_count = 0  # 연속된 빈 줄 카운터
        
        for i, line in enumerate(lines):
            line = line.rstrip()
            
            # 빈 줄 처리 (단락 구분)
            if not line:
                blank_line_count += 1
                
                # 버퍼에 있는 내용 먼저 출력
                if buffer:
                    merged_lines.append(buffer)
                    buffer = ""
                
                # 단락 구분 유지 (첫 번째 빈 줄만 유지, 나머지는 무시)
                if self.config.PRESERVE_PARAGRAPHS and blank_line_count == 1:
                    # 단락 간격 설정에 따라 빈 줄 추가
                    for _ in range(self.config.PARAGRAPH_SPACING):
                        merged_lines.append('')
                elif not self.config.PRESERVE_PARAGRAPHS:
                    merged_lines.append(line)
                    
                continue
            
            # 텍스트가 있는 줄 - 빈 줄 카운터 리셋
            blank_line_count = 0
            
            # 특수 줄은 병합하지 않음
            if self._is_special_line(line):
                if buffer:
                    merged_lines.append(buffer)
                    buffer = ""
                merged_lines.append(line)
                continue
            
            # 버퍼에 추가
            if buffer:
                # 이전 줄과 현재 줄 병합
                buffer = self._join_lines(buffer, line)
            else:
                buffer = line
        
        # 남은 버퍼 추가
        if buffer:
            merged_lines.append(buffer)
        
        return '\n'.join(merged_lines)
    
    def _is_special_line(self, line):
        """
        특수한 줄인지 판단 (제목, 구분선 등)
        
        Args:
            line: 검사할 줄
            
        Returns:
            bool: 특수 줄 여부
        """
        line = line.strip()
        
        # 구분선
        if re.match(r'^[=\-_*#]{3,}$', line):
            return True
        
        # 페이지 구분자
        if '페이지' in line and re.search(r'\d+', line):
            return True
        
        # 매우 짧은 줄 (제목일 가능성)
        if len(line) < 30 and not line.endswith(('다', '요', '음', '임', 
                                                   '.', ',', ')', ']')):
            return True
        
        # 들여쓰기가 있는 줄 (목록이나 인용)
        if line.startswith(('  ', '\t', '- ', '• ', '○ ', '* ')):
            return True
        
        return False
    
    def _join_lines(self, line1, line2):
        """
        두 줄을 한글 띄어쓰기 규칙에 맞게 병합
        
        Args:
            line1: 첫 번째 줄
            line2: 두 번째 줄
            
        Returns:
            str: 병합된 줄
        """
        if not line1 or not line2:
            return line1 + line2
        
        # 첫 번째 줄의 마지막 문자
        last_char = line1[-1]
        # 두 번째 줄의 첫 문자
        first_char = line2[0]
        
        # 한글 띨어쓰기 규칙 적용
        if self.config.KOREAN_SPACING_RULE:
            # 한글-한글: 띄어쓰기 없이
            if self._is_korean(last_char) and self._is_korean(first_char):
                # 단, 첫 번째 줄이 완전한 문장으로 끝나면 띄어쓰기
                if last_char in '.!?':
                    return line1 + ' ' + line2
                return line1 + line2
            
            # 영문-영문: 띄어쓰기
            elif self._is_english(last_char) and self._is_english(first_char):
                return line1 + ' ' + line2
            
            # 숫자-숫자: 띄어쓰기
            elif last_char.isdigit() and first_char.isdigit():
                return line1 + ' ' + line2
            
            # 한글-영문 또는 영문-한글: 띄어쓰기
            elif (self._is_korean(last_char) and self._is_english(first_char)) or \
                 (self._is_english(last_char) and self._is_korean(first_char)):
                return line1 + ' ' + line2
            
            # 기본: 띄어쓰기
            else:
                return line1 + ' ' + line2
        else:
            # 항상 띄어쓰기
            return line1 + ' ' + line2
    
    def _is_korean(self, char):
        """한글 문자 판단"""
        return '가' <= char <= '힣' or 'ㄱ' <= char <= 'ㅎ' or 'ㅏ' <= char <= 'ㅣ'
    
    def _is_english(self, char):
        """영문 문자 판단"""
        return char.isalpha() and ord(char) < 128
    
    def _normalize_spaces(self, text):
        """
        공백 정규화
        
        Args:
            text: 입력 텍스트
            
        Returns:
            str: 공백이 정규화된 텍스트
        """
        # 연속된 공백을 하나로
        text = re.sub(r' {2,}', ' ', text)
        
        # 탭을 공백으로
        text = text.replace('\t', ' ')
        
        # 각 줄의 앞뒤 공백 제거
        lines = text.split('\n')
        lines = [line.strip() for line in lines]
        
        return '\n'.join(lines)
    
    def _clean_blank_lines(self, text):
        """
        빈 줄 정리 (연속된 빈 줄 제한)
        
        Args:
            text: 입력 텍스트
            
        Returns:
            str: 빈 줄이 정리된 텍스트
        """
        max_blank = self.config.MAX_CONSECUTIVE_BLANK_LINES
        
        # 연속된 빈 줄을 최대 개수로 제한
        pattern = r'\n{' + str(max_blank + 2) + r',}'
        replacement = '\n' * (max_blank + 1)
        text = re.sub(pattern, replacement, text)
        
        # 시작과 끝의 빈 줄 제거
        text = text.strip()
        
        return text
    
    def get_statistics(self):
        """
        처리 통계 반환
        
        Returns:
            dict: 통계 정보
        """
        total_chars = sum(len(p['text']) for p in self.page_texts)
        total_lines = sum(p['text'].count('\n') for p in self.page_texts)
        
        return {
            'total_pages': len(self.page_texts),
            'total_characters': total_chars,
            'total_lines': total_lines,
            'avg_chars_per_page': total_chars // len(self.page_texts) if self.page_texts else 0
        }
