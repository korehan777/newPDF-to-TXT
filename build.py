"""
PyInstaller 빌드 스크립트
배포용 exe 파일 생성
"""
import subprocess
import sys
import os

def build():
    """exe 파일 빌드"""
    # 현재 디렉토리
    base_dir = os.path.dirname(os.path.abspath(__file__))
    src_dir = os.path.join(base_dir, 'src')
    
    # PyInstaller 명령어
    cmd = [
        sys.executable, '-m', 'PyInstaller',
        '--name=PDF_to_TXT',
        '--onefile',
        '--windowed',  # 콘솔 창 숨김
        '--noconfirm',
        f'--add-data={src_dir};src',
        '--hidden-import=PIL',
        '--hidden-import=PIL._tkinter_finder',
        '--hidden-import=pytesseract',
        '--hidden-import=pdf2image',
        '--hidden-import=fitz',
        os.path.join(src_dir, 'gui_app.py')
    ]
    
    # 아이콘 파일이 있으면 추가
    icon_path = os.path.join(base_dir, 'icon.ico')
    if os.path.exists(icon_path):
        cmd.insert(-1, f'--icon={icon_path}')
    
    print("=" * 60)
    print("PDF to TXT 변환기 빌드 시작")
    print("=" * 60)
    print()
    print("명령어:", ' '.join(cmd))
    print()
    
    # 빌드 실행
    result = subprocess.run(cmd, cwd=base_dir)
    
    if result.returncode == 0:
        print()
        print("=" * 60)
        print("✅ 빌드 완료!")
        print(f"   출력 파일: {os.path.join(base_dir, 'dist', 'PDF_to_TXT.exe')}")
        print("=" * 60)
    else:
        print()
        print("❌ 빌드 실패")
        sys.exit(1)


if __name__ == '__main__':
    build()
