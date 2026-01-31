"""
이미지 전처리 모듈
스캔 PDF 이미지를 OCR에 최적화하기 위한 전처리 수행
"""
import cv2
import numpy as np
from PIL import Image, ImageEnhance
import logging

logger = logging.getLogger(__name__)


class ImagePreprocessor:
    """이미지 전처리 클래스"""
    
    def __init__(self, config):
        """
        Args:
            config: 설정 모듈 (config.py)
        """
        self.config = config
    
    def preprocess(self, image):
        """
        전체 전처리 파이프라인 실행
        
        Args:
            image: PIL Image 또는 numpy array
            
        Returns:
            numpy array: 전처리된 이미지
        """
        # PIL Image를 numpy array로 변환
        if isinstance(image, Image.Image):
            img_array = np.array(image)
        else:
            img_array = image.copy()
        
        logger.debug("이미지 전처리 시작")
        
        # 1. 그레이스케일 변환
        if len(img_array.shape) == 3:
            img_gray = cv2.cvtColor(img_array, cv2.COLOR_RGB2GRAY)
        else:
            img_gray = img_array
        
        # 2. 노이즈 제거
        if self.config.DENOISE_STRENGTH > 0:
            img_gray = self._denoise(img_gray)
        
        # 3. 대비 향상
        if self.config.CONTRAST_FACTOR != 1.0:
            img_gray = self._enhance_contrast(img_gray)
        
        # 4. 선명도 향상
        if self.config.SHARPEN_STRENGTH > 0:
            img_gray = self._sharpen(img_gray)
        
        # 5. 기울어짐 보정
        if self.config.AUTO_DESKEW:
            img_gray = self._deskew(img_gray)
        
        # 6. 여백 제거
        if self.config.AUTO_CROP_MARGINS:
            img_gray = self._crop_margins(img_gray)
        
        # 7. 이진화
        img_binary = self._binarize(img_gray)
        
        logger.debug("이미지 전처리 완료")
        return img_binary
    
    def _denoise(self, image):
        """
        노이즈 제거
        
        Args:
            image: 입력 이미지
            
        Returns:
            numpy array: 노이즈가 제거된 이미지
        """
        strength = self.config.DENOISE_STRENGTH
        
        if strength <= 3:
            # 약한 노이즈 제거: Bilateral Filter
            return cv2.bilateralFilter(image, 9, strength * 25, strength * 25)
        elif strength <= 6:
            # 중간 노이즈 제거: Non-local Means Denoising
            h = strength * 5
            return cv2.fastNlMeansDenoising(image, None, h, 7, 21)
        else:
            # 강한 노이즈 제거: Median Filter + Non-local Means
            img_median = cv2.medianBlur(image, 5)
            h = strength * 5
            return cv2.fastNlMeansDenoising(img_median, None, h, 7, 21)
    
    def _enhance_contrast(self, image):
        """
        대비 향상
        
        Args:
            image: 입력 이미지
            
        Returns:
            numpy array: 대비가 향상된 이미지
        """
        factor = self.config.CONTRAST_FACTOR
        
        # CLAHE (Contrast Limited Adaptive Histogram Equalization) 적용
        clahe = cv2.createCLAHE(clipLimit=factor * 2.0, tileGridSize=(8, 8))
        enhanced = clahe.apply(image)
        
        # 원본과 블렌딩
        alpha = min(1.0, factor / 2.0)
        result = cv2.addWeighted(enhanced, alpha, image, 1 - alpha, 0)
        
        return result
    
    def _sharpen(self, image):
        """
        선명도 향상
        
        Args:
            image: 입력 이미지
            
        Returns:
            numpy array: 선명도가 향상된 이미지
        """
        strength = self.config.SHARPEN_STRENGTH
        
        if strength == 1:
            # 약한 선명화
            kernel = np.array([[-1, -1, -1],
                             [-1,  9, -1],
                             [-1, -1, -1]]) / 9.0
        elif strength == 2:
            # 중간 선명화
            kernel = np.array([[0, -1,  0],
                             [-1,  5, -1],
                             [0, -1,  0]])
        else:
            # 강한 선명화
            kernel = np.array([[-1, -1, -1],
                             [-1, 10, -1],
                             [-1, -1, -1]])
        
        sharpened = cv2.filter2D(image, -1, kernel)
        return sharpened
    
    def _deskew(self, image):
        """
        기울어짐 자동 보정
        
        Args:
            image: 입력 이미지
            
        Returns:
            numpy array: 보정된 이미지
        """
        # 이미지 이진화
        _, binary = cv2.threshold(image, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
        
        # 좌표 추출
        coords = np.column_stack(np.where(binary > 0))
        
        if len(coords) < 10:
            return image
        
        # 최소 면적 회전 사각형 찾기
        angle = cv2.minAreaRect(coords)[-1]
        
        # 각도 보정
        if angle < -45:
            angle = -(90 + angle)
        else:
            angle = -angle
        
        # 작은 각도만 보정 (±5도 이내)
        if abs(angle) < 0.5:
            return image
        
        if abs(angle) > 5:
            logger.warning(f"기울어짐 각도가 큼: {angle:.2f}도. 보정을 제한합니다.")
            angle = np.sign(angle) * 5
        
        # 이미지 회전
        (h, w) = image.shape[:2]
        center = (w // 2, h // 2)
        M = cv2.getRotationMatrix2D(center, angle, 1.0)
        rotated = cv2.warpAffine(image, M, (w, h),
                                 flags=cv2.INTER_CUBIC,
                                 borderMode=cv2.BORDER_REPLICATE)
        
        logger.debug(f"기울어짐 보정: {angle:.2f}도")
        return rotated
    
    def _crop_margins(self, image):
        """
        여백 자동 제거
        
        Args:
            image: 입력 이미지
            
        Returns:
            numpy array: 여백이 제거된 이미지
        """
        # 이진화
        _, binary = cv2.threshold(image, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
        
        # 텍스트 영역 찾기
        coords = np.column_stack(np.where(binary > 0))
        
        if len(coords) == 0:
            return image
        
        # 경계 상자 계산
        y_min, x_min = coords.min(axis=0)
        y_max, x_max = coords.max(axis=0)
        
        # 약간의 여백 추가 (5%)
        h, w = image.shape[:2]
        margin_y = int(h * 0.02)
        margin_x = int(w * 0.02)
        
        y_min = max(0, y_min - margin_y)
        y_max = min(h, y_max + margin_y)
        x_min = max(0, x_min - margin_x)
        x_max = min(w, x_max + margin_x)
        
        # 크롭
        cropped = image[y_min:y_max, x_min:x_max]
        
        return cropped
    
    def _binarize(self, image):
        """
        이미지 이진화
        
        Args:
            image: 입력 이미지
            
        Returns:
            numpy array: 이진화된 이미지
        """
        method = self.config.BINARIZATION_METHOD
        
        if method == 'otsu':
            # Otsu's 방법
            _, binary = cv2.threshold(image, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
            
        elif method == 'adaptive':
            # 적응형 임계값
            block_size = self.config.ADAPTIVE_BLOCK_SIZE
            if block_size % 2 == 0:
                block_size += 1
            binary = cv2.adaptiveThreshold(
                image, 255,
                cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                cv2.THRESH_BINARY,
                block_size, 2
            )
            
        elif method == 'sauvola':
            # Sauvola 방법 (간단한 구현)
            window_size = self.config.ADAPTIVE_BLOCK_SIZE
            # 간단한 Sauvola 근사 (opencv adaptive threshold 사용)
            binary = cv2.adaptiveThreshold(
                image, 255,
                cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                cv2.THRESH_BINARY,
                window_size if window_size % 2 == 1 else window_size + 1,
                2
            )
            
        else:
            # 기본값: Otsu
            _, binary = cv2.threshold(image, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
        
        return binary
    
    def detect_columns(self, image):
        """
        2단 컬럼 감지
        
        Args:
            image: 입력 이미지 (numpy array)
            
        Returns:
            list: 컬럼 영역 리스트 [(x1, y1, x2, y2), ...]
                  1단이면 전체 영역 하나, 2단이면 왼쪽/오른쪽 순서
        """
        if not self.config.AUTO_DETECT_COLUMNS:
            return None
        
        mode = self.config.COLUMN_MODE
        
        if mode == 'single':
            return None  # 1단 처리
        
        # 이진화
        if len(image.shape) == 3:
            gray = cv2.cvtColor(image, cv2.COLOR_RGB2GRAY)
        else:
            gray = image.copy()
        
        _, binary = cv2.threshold(gray, 0, 255, cv2.THRESH_BINARY_INV + cv2.THRESH_OTSU)
        
        h, w = binary.shape
        
        if mode == 'double':
            # 강제 2단 모드: 중앙을 기준으로 분할
            mid_x = w // 2
            left_region = (0, 0, mid_x - 10, h)
            right_region = (mid_x + 10, 0, w, h)
            logger.debug("강제 2단 모드: 좌/우 분할")
            return [left_region, right_region]
        
        # 자동 감지 모드
        # 수직 프로젝션 분석 (각 열의 텍스트 픽셀 수)
        vertical_projection = np.sum(binary, axis=0)
        
        # 빈 공간(갭) 찾기
        gap_threshold = self.config.COLUMN_GAP_THRESHOLD
        min_height_ratio = self.config.COLUMN_HEIGHT_RATIO
        
        # 텍스트가 있는 영역의 평균값
        text_mean = np.mean(vertical_projection[vertical_projection > 0])
        if text_mean == 0:
            return None
        
        # 갭 영역 찾기 (텍스트가 거의 없는 연속된 열)
        is_gap = vertical_projection < (text_mean * 0.1)
        
        # 연속된 갭 영역 찾기
        gap_regions = []
        in_gap = False
        gap_start = 0
        
        for x in range(w):
            if is_gap[x] and not in_gap:
                gap_start = x
                in_gap = True
            elif not is_gap[x] and in_gap:
                gap_width = x - gap_start
                if gap_width >= gap_threshold:
                    gap_center = gap_start + gap_width // 2
                    # 중앙 근처의 갭만 고려 (페이지 너비의 30%~70% 사이)
                    if 0.3 * w < gap_center < 0.7 * w:
                        gap_regions.append((gap_start, x, gap_center))
                in_gap = False
        
        # 갭이 발견되면 2단으로 판단
        if gap_regions:
            # 가장 중앙에 가까운 갭 선택
            best_gap = min(gap_regions, key=lambda g: abs(g[2] - w/2))
            gap_start, gap_end, gap_center = best_gap
            
            # 각 컬럼의 텍스트 높이 확인
            left_proj = np.sum(binary[:, :gap_start], axis=1)
            right_proj = np.sum(binary[:, gap_end:], axis=1)
            
            left_text_rows = np.sum(left_proj > 0)
            right_text_rows = np.sum(right_proj > 0)
            
            # 양쪽 모두 충분한 텍스트가 있어야 2단으로 판단
            if (left_text_rows > h * min_height_ratio and 
                right_text_rows > h * min_height_ratio):
                
                left_region = (0, 0, gap_start, h)
                right_region = (gap_end, 0, w, h)
                logger.info(f"2단 컬럼 감지: 갭 위치 {gap_start}-{gap_end}")
                return [left_region, right_region]
        
        # 1단으로 판단
        logger.debug("1단 컬럼으로 판단")
        return None
    
    def split_by_columns(self, image, columns):
        """
        이미지를 컬럼별로 분할
        
        Args:
            image: 입력 이미지
            columns: 컬럼 영역 리스트
            
        Returns:
            list: 분할된 이미지 리스트 (왼쪽부터 순서대로)
        """
        if columns is None:
            return [image]
        
        column_images = []
        for (x1, y1, x2, y2) in columns:
            column_img = image[y1:y2, x1:x2]
            column_images.append(column_img)
        
        return column_images
    
    def save_debug_image(self, image, filename):
        """
        디버그용 이미지 저장
        
        Args:
            image: 저장할 이미지
            filename: 파일명
        """
        import os
        debug_dir = os.path.join(self.config.TEMP_DIR, 'debug')
        os.makedirs(debug_dir, exist_ok=True)
        
        if isinstance(image, np.ndarray):
            image = Image.fromarray(image)
        
        filepath = os.path.join(debug_dir, filename)
        image.save(filepath)
        logger.debug(f"디버그 이미지 저장: {filepath}")
