"""
빠른 테스트 스크립트
간단한 PDF로 변환 시스템 테스트
"""
import os
import sys

# src 디렉토리를 모듈 경로에 추가
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

def test_imports():
    """필수 라이브러리 임포트 테스트"""
    print("라이브러리 임포트 테스트 중...")
    
    try:
        import cv2
        print("✓ OpenCV")
    except ImportError as e:
        print(f"✗ OpenCV: {e}")
        return False
    
    try:
        import pytesseract
        print("✓ pytesseract")
    except ImportError as e:
        print(f"✗ pytesseract: {e}")
        return False
    
    try:
        from pdf2image import convert_from_path
        print("✓ pdf2image (Poppler)")
    except ImportError as e:
        print(f"✗ pdf2image: {e}")
        return False
    
    try:
        from PIL import Image
        print("✓ Pillow")
    except ImportError as e:
        print(f"✗ Pillow: {e}")
        return False
    
    try:
        import numpy as np
        print("✓ NumPy")
    except ImportError as e:
        print(f"✗ NumPy: {e}")
        return False
    
    try:
        from tqdm import tqdm
        print("✓ tqdm")
    except ImportError as e:
        print(f"✗ tqdm: {e}")
        return False
    
    try:
        import psutil
        print("✓ psutil")
    except ImportError as e:
        print(f"⚠ psutil: {e} (선택사항)")
    
    try:
        import fitz  # PyMuPDF
        print("✓ PyMuPDF")
    except ImportError as e:
        print(f"✗ PyMuPDF: {e}")
        return False
    
    print("\n모든 라이브러리가 정상적으로 설치되었습니다! ✅\n")
    return True


def test_tesseract():
    """Tesseract OCR 테스트"""
    print("Tesseract OCR 테스트 중...")
    
    try:
        import pytesseract
        import config
        
        # Tesseract 경로 설정
        if os.path.exists(config.TESSERACT_CMD):
            pytesseract.pytesseract.tesseract_cmd = config.TESSERACT_CMD
            print(f"✓ Tesseract 경로: {config.TESSERACT_CMD}")
        else:
            print(f"✗ Tesseract를 찾을 수 없음: {config.TESSERACT_CMD}")
            return False
        
        # 버전 확인
        version = pytesseract.get_tesseract_version()
        print(f"✓ Tesseract 버전: {version}")
        
        # 언어 데이터 확인
        langs = pytesseract.get_languages()
        print(f"✓ 설치된 언어: {', '.join(langs)}")
        
        if 'kor' not in langs:
            print("⚠ 경고: 한국어 언어 데이터가 설치되지 않았습니다!")
            print("   Tesseract 설치 시 한국어 언어팩을 선택하세요.")
        
        print("\nTesseract OCR이 정상적으로 작동합니다! ✅\n")
        return True
        
    except Exception as e:
        print(f"✗ Tesseract 테스트 실패: {e}")
        return False


def test_poppler():
    """Poppler 테스트"""
    print("Poppler 테스트 중...")
    
    try:
        from pdf2image import convert_from_path
        import subprocess
        
        # pdftoppm 버전 확인
        result = subprocess.run(['pdftoppm', '-v'], 
                              capture_output=True, 
                              text=True)
        
        if result.returncode == 0 or result.stderr:
            version_line = result.stderr.split('\n')[0] if result.stderr else "알 수 없음"
            print(f"✓ Poppler: {version_line}")
            print("\nPoppler가 정상적으로 작동합니다! ✅\n")
            return True
        else:
            print("✗ Poppler를 찾을 수 없습니다")
            return False
            
    except Exception as e:
        print(f"✗ Poppler 테스트 실패: {e}")
        return False


def test_modules():
    """프로젝트 모듈 임포트 테스트"""
    print("프로젝트 모듈 테스트 중...")
    
    try:
        import config
        print("✓ config.py")
    except ImportError as e:
        print(f"✗ config.py: {e}")
        return False
    
    try:
        from image_preprocessor import ImagePreprocessor
        print("✓ image_preprocessor.py")
    except ImportError as e:
        print(f"✗ image_preprocessor.py: {e}")
        return False
    
    try:
        from text_postprocessor import TextPostprocessor
        print("✓ text_postprocessor.py")
    except ImportError as e:
        print(f"✗ text_postprocessor.py: {e}")
        return False
    
    try:
        from pdf_to_text import PDFToTextConverter
        print("✓ pdf_to_text.py")
    except ImportError as e:
        print(f"✗ pdf_to_text.py: {e}")
        return False
    
    print("\n모든 프로젝트 모듈이 정상입니다! ✅\n")
    return True


def main():
    """메인 테스트 함수"""
    print("=" * 80)
    print("PDF to TXT Converter - 시스템 테스트")
    print("=" * 80)
    print()
    
    # 테스트 실행
    results = []
    
    results.append(("라이브러리 임포트", test_imports()))
    results.append(("Tesseract OCR", test_tesseract()))
    results.append(("Poppler", test_poppler()))
    results.append(("프로젝트 모듈", test_modules()))
    
    # 결과 요약
    print("=" * 80)
    print("테스트 결과 요약")
    print("=" * 80)
    
    all_passed = True
    for name, passed in results:
        status = "✅ 통과" if passed else "❌ 실패"
        print(f"{name:20s}: {status}")
        if not passed:
            all_passed = False
    
    print("=" * 80)
    
    if all_passed:
        print("\n🎉 모든 테스트를 통과했습니다!")
        print("\n다음 명령어로 PDF 변환을 시작할 수 있습니다:")
        print("  python src/pdf_to_text.py input/your_file.pdf\n")
        return 0
    else:
        print("\n⚠️  일부 테스트가 실패했습니다.")
        print("위의 오류 메시지를 확인하고 문제를 해결하세요.\n")
        return 1


if __name__ == '__main__':
    sys.exit(main())
