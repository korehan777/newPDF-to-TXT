"""
설정 관리 모듈
Poppler, Tesseract 경로 등을 JSON 파일로 저장/로드
"""
import json
import os
from pathlib import Path


# 설정 파일 경로 (실행 파일과 같은 위치)
def get_settings_path():
    """설정 파일 경로 반환"""
    if getattr(sys, 'frozen', False):
        # PyInstaller로 빌드된 경우
        base_path = os.path.dirname(sys.executable)
    else:
        # 개발 환경
        base_path = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base_path, 'settings.json')


import sys

# 기본 설정값
DEFAULT_SETTINGS = {
    'tesseract_path': r'C:\Program Files\Tesseract-OCR\tesseract.exe',
    'poppler_path': r'C:\poppler\poppler-24.08.0\Library\bin',
    'output_dir': '',
    'last_input_dir': '',
}


class Settings:
    """설정 관리 클래스"""
    
    def __init__(self):
        self.settings_path = get_settings_path()
        self.settings = self.load()
    
    def load(self) -> dict:
        """설정 파일 로드"""
        try:
            if os.path.exists(self.settings_path):
                with open(self.settings_path, 'r', encoding='utf-8') as f:
                    loaded = json.load(f)
                    # 기본값과 병합 (새로운 설정 항목이 추가된 경우 대비)
                    merged = DEFAULT_SETTINGS.copy()
                    merged.update(loaded)
                    return merged
        except Exception as e:
            print(f"설정 로드 오류: {e}")
        
        return DEFAULT_SETTINGS.copy()
    
    def save(self):
        """설정 파일 저장"""
        try:
            with open(self.settings_path, 'w', encoding='utf-8') as f:
                json.dump(self.settings, f, indent=2, ensure_ascii=False)
            return True
        except Exception as e:
            print(f"설정 저장 오류: {e}")
            return False
    
    def get(self, key: str, default=None):
        """설정값 가져오기"""
        return self.settings.get(key, default)
    
    def set(self, key: str, value):
        """설정값 저장"""
        self.settings[key] = value
        self.save()
    
    def reset(self):
        """설정 초기화"""
        self.settings = DEFAULT_SETTINGS.copy()
        self.save()
    
    def reset_paths(self):
        """경로 설정만 초기화"""
        self.settings['tesseract_path'] = DEFAULT_SETTINGS['tesseract_path']
        self.settings['poppler_path'] = DEFAULT_SETTINGS['poppler_path']
        self.save()


# 전역 설정 인스턴스
_settings_instance = None

def get_settings() -> Settings:
    """전역 설정 인스턴스 반환"""
    global _settings_instance
    if _settings_instance is None:
        _settings_instance = Settings()
    return _settings_instance
