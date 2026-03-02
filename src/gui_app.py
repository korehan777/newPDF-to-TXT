"""
PDF to TXT 변환기 GUI (배포 버전)
- Poppler, Tesseract OCR 경로 설정 기능
- 설정 저장/로드/초기화
"""
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
import threading
import time
import os
import sys
import traceback
from pathlib import Path
from datetime import datetime

# 현재 디렉토리를 모듈 검색 경로에 추가
if getattr(sys, 'frozen', False):
    # PyInstaller로 빌드된 경우
    BASE_DIR = os.path.dirname(sys.executable)
    sys.path.insert(0, os.path.join(BASE_DIR, 'src'))
else:
    # 개발 환경
    BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from settings import get_settings
import config


class PDFConverterGUI:
    """PDF to TXT 변환기 GUI 클래스"""
    
    def __init__(self, root):
        self.root = root
        self.root.title("PDF to TXT 변환기 v1.0")
        self.root.geometry("750x650")
        self.root.resizable(True, True)
        
        # 설정 로드
        self.settings = get_settings()
        
        # 변수 초기화
        self.input_files = []
        self.output_dir = tk.StringVar(value=self.settings.get('output_dir') or os.path.join(BASE_DIR, 'output'))
        self.is_converting = False
        
        # UI 구성
        self.setup_ui()
        
        # 저장된 경로 유효성 확인 및 상태 표시
        self._validate_saved_paths()
        self.check_paths()
    
    def setup_ui(self):
        """UI 구성"""
        # 노트북 (탭) 위젯
        self.notebook = ttk.Notebook(self.root)
        self.notebook.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)
        
        # 탭 1: 변환
        self.convert_tab = ttk.Frame(self.notebook)
        self.notebook.add(self.convert_tab, text="  변환  ")
        self.setup_convert_tab()
        
        # 탭 2: 설정
        self.settings_tab = ttk.Frame(self.notebook)
        self.notebook.add(self.settings_tab, text="  설정  ")
        self.setup_settings_tab()
    
    def setup_convert_tab(self):
        """변환 탭 구성"""
        main_frame = ttk.Frame(self.convert_tab, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # === 입력 파일 선택 ===
        input_frame = ttk.LabelFrame(main_frame, text="입력 PDF 파일", padding="10")
        input_frame.pack(fill=tk.X, pady=(0, 10))
        
        btn_frame = ttk.Frame(input_frame)
        btn_frame.pack(fill=tk.X)
        
        ttk.Button(btn_frame, text="📄 파일 선택", command=self.select_files).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(btn_frame, text="📁 폴더 선택", command=self.select_folder).pack(side=tk.LEFT, padx=(0, 5))
        ttk.Button(btn_frame, text="🗑 목록 지우기", command=self.clear_files).pack(side=tk.LEFT)
        
        # 파일 목록
        list_frame = ttk.Frame(input_frame)
        list_frame.pack(fill=tk.X, pady=(10, 0))
        
        self.file_listbox = tk.Listbox(list_frame, height=5, selectmode=tk.EXTENDED)
        self.file_listbox.pack(side=tk.LEFT, fill=tk.X, expand=True)
        
        scrollbar = ttk.Scrollbar(list_frame, orient=tk.VERTICAL, command=self.file_listbox.yview)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)
        self.file_listbox.configure(yscrollcommand=scrollbar.set)
        
        # === 출력 폴더 선택 ===
        output_frame = ttk.LabelFrame(main_frame, text="출력 폴더", padding="10")
        output_frame.pack(fill=tk.X, pady=(0, 10))
        
        ttk.Entry(output_frame, textvariable=self.output_dir, state='readonly').pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 10))
        ttk.Button(output_frame, text="폴더 선택", command=self.select_output_dir).pack(side=tk.RIGHT)
        
        # === 변환 버튼 ===
        self.convert_btn = ttk.Button(main_frame, text="🚀 변환 시작", command=self.start_conversion)
        self.convert_btn.pack(pady=10)
        
        # === 진행 상황 ===
        progress_frame = ttk.LabelFrame(main_frame, text="진행 상황", padding="10")
        progress_frame.pack(fill=tk.BOTH, expand=True)
        
        # 진행률 바 + % 표시
        progress_bar_frame = ttk.Frame(progress_frame)
        progress_bar_frame.pack(fill=tk.X, pady=(0, 5))
        
        self.progress_var = tk.DoubleVar()
        self.progress_bar = ttk.Progressbar(progress_bar_frame, variable=self.progress_var, maximum=100)
        self.progress_bar.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 10))
        
        self.progress_percent = ttk.Label(progress_bar_frame, text="0%", width=6)
        self.progress_percent.pack(side=tk.RIGHT)
        
        # 상태 레이블
        self.status_label = ttk.Label(progress_frame, text="대기 중...")
        self.status_label.pack(anchor=tk.W)
        
        # 로그 텍스트
        self.log_text = scrolledtext.ScrolledText(progress_frame, height=8, state='disabled', font=('Consolas', 9))
        self.log_text.pack(fill=tk.BOTH, expand=True, pady=(10, 0))
    
    def setup_settings_tab(self):
        """설정 탭 구성"""
        main_frame = ttk.Frame(self.settings_tab, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # === Tesseract OCR 설정 ===
        tesseract_frame = ttk.LabelFrame(main_frame, text="Tesseract OCR 경로", padding="10")
        tesseract_frame.pack(fill=tk.X, pady=(0, 10))
        
        self.tesseract_path = tk.StringVar(value=self.settings.get('tesseract_path', ''))
        ttk.Entry(tesseract_frame, textvariable=self.tesseract_path, state='readonly').pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 10))
        ttk.Button(tesseract_frame, text="찾아보기", command=self.select_tesseract).pack(side=tk.RIGHT)
        
        ttk.Label(main_frame, text="💡 tesseract.exe 파일을 선택하세요 (예: C:\\Program Files\\Tesseract-OCR\\tesseract.exe)", 
                  foreground='gray').pack(anchor=tk.W, pady=(0, 10))
        
        # === Poppler 설정 ===
        poppler_frame = ttk.LabelFrame(main_frame, text="Poppler 경로 (bin 폴더)", padding="10")
        poppler_frame.pack(fill=tk.X, pady=(0, 10))
        
        self.poppler_path = tk.StringVar(value=self.settings.get('poppler_path', ''))
        ttk.Entry(poppler_frame, textvariable=self.poppler_path, state='readonly').pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 10))
        ttk.Button(poppler_frame, text="찾아보기", command=self.select_poppler).pack(side=tk.RIGHT)
        
        ttk.Label(main_frame, text="💡 Poppler의 bin 폴더를 선택하세요 (예: C:\\poppler\\Library\\bin)", 
                  foreground='gray').pack(anchor=tk.W, pady=(0, 10))
        
        # === 버튼 ===
        btn_frame = ttk.Frame(main_frame)
        btn_frame.pack(fill=tk.X, pady=20)
        
        ttk.Button(btn_frame, text="💾 설정 저장", command=self.save_settings).pack(side=tk.LEFT, padx=(0, 10))
        ttk.Button(btn_frame, text="🔄 경로 초기화", command=self.reset_paths).pack(side=tk.LEFT, padx=(0, 10))
        ttk.Button(btn_frame, text="✅ 경로 확인", command=self.verify_paths).pack(side=tk.LEFT)
        
        # === 상태 표시 ===
        status_frame = ttk.LabelFrame(main_frame, text="상태", padding="10")
        status_frame.pack(fill=tk.X, pady=(10, 0))
        
        self.tesseract_status = ttk.Label(status_frame, text="Tesseract: 확인 중...")
        self.tesseract_status.pack(anchor=tk.W)
        
        self.poppler_status = ttk.Label(status_frame, text="Poppler: 확인 중...")
        self.poppler_status.pack(anchor=tk.W)
        
        # === 도움말 ===
        help_frame = ttk.LabelFrame(main_frame, text="다운로드 링크", padding="10")
        help_frame.pack(fill=tk.X, pady=(10, 0))
        
        ttk.Label(help_frame, text="• Tesseract OCR: https://github.com/UB-Mannheim/tesseract/wiki").pack(anchor=tk.W)
        ttk.Label(help_frame, text="• Poppler: https://github.com/oschwartz10612/poppler-windows/releases").pack(anchor=tk.W)
        ttk.Label(help_frame, text="• Tesseract 설치 시 'Korean' 언어 팩을 함께 설치하세요.", foreground='blue').pack(anchor=tk.W, pady=(5, 0))
    
    def select_tesseract(self):
        """Tesseract 실행 파일 선택"""
        path = filedialog.askopenfilename(
            title="Tesseract OCR 실행 파일 선택",
            filetypes=[("실행 파일", "tesseract.exe"), ("모든 파일", "*.*")],
            initialdir=os.path.dirname(self.tesseract_path.get()) if self.tesseract_path.get() else "C:/Program Files"
        )
        if path:
            self.tesseract_path.set(path)
            self.settings.set('tesseract_path', path)  # 자동 저장
            self.check_paths()
    
    def select_poppler(self):
        """Poppler bin 폴더 선택"""
        path = filedialog.askdirectory(
            title="Poppler bin 폴더 선택",
            initialdir=self.poppler_path.get() if self.poppler_path.get() else "C:/"
        )
        if path:
            self.poppler_path.set(path)
            self.settings.set('poppler_path', path)  # 자동 저장
            self.check_paths()
    
    def save_settings(self):
        """설정 저장"""
        self.settings.set('tesseract_path', self.tesseract_path.get())
        self.settings.set('poppler_path', self.poppler_path.get())
        self.settings.set('output_dir', self.output_dir.get())
        messagebox.showinfo("저장 완료", "설정이 저장되었습니다.\n다음 실행 시에도 이 설정이 유지됩니다.")
    
    def reset_paths(self):
        """경로 초기화"""
        if messagebox.askyesno("확인", "경로 설정을 기본값으로 초기화하시겠습니까?"):
            self.settings.reset_paths()
            self.tesseract_path.set(self.settings.get('tesseract_path', ''))
            self.poppler_path.set(self.settings.get('poppler_path', ''))
            self.check_paths()
            messagebox.showinfo("초기화 완료", "경로가 기본값으로 초기화되었습니다.")
    
    def verify_paths(self):
        """경로 확인"""
        self.check_paths()
        
        tesseract_ok = os.path.exists(self.tesseract_path.get())
        poppler_ok = os.path.exists(os.path.join(self.poppler_path.get(), 'pdftoppm.exe'))
        
        if tesseract_ok and poppler_ok:
            messagebox.showinfo("확인 완료", "✅ 모든 경로가 올바르게 설정되었습니다.")
        else:
            msg = "경로 확인 결과:\n\n"
            msg += f"• Tesseract: {'✅ 정상' if tesseract_ok else '❌ 파일을 찾을 수 없음'}\n"
            msg += f"• Poppler: {'✅ 정상' if poppler_ok else '❌ pdftoppm.exe를 찾을 수 없음'}"
            messagebox.showwarning("경로 확인", msg)
    
    def _validate_saved_paths(self):
        """프로그램 시작 시 저장된 경로가 여전히 유효한지 확인"""
        warnings = []
        
        tesseract_path = self.tesseract_path.get()
        if tesseract_path and not os.path.exists(tesseract_path):
            warnings.append(f"Tesseract 경로를 찾을 수 없습니다:\n  {tesseract_path}")
        
        poppler_path = self.poppler_path.get()
        if poppler_path:
            pdftoppm_path = os.path.join(poppler_path, 'pdftoppm.exe')
            if not os.path.exists(pdftoppm_path):
                warnings.append(f"Poppler 경로를 찾을 수 없습니다:\n  {poppler_path}")
        
        if warnings:
            msg = "\u26a0 저장된 경로 중 유효하지 않은 항목이 있습니다:\n\n"
            msg += "\n\n".join(warnings)
            msg += "\n\n설정 탭에서 경로를 다시 지정해 주세요."
            self.root.after(500, lambda: messagebox.showwarning("경로 확인 필요", msg))
    
    def check_paths(self):
        """경로 유효성 검사 및 상태 업데이트"""
        # Tesseract 확인
        tesseract_path = self.tesseract_path.get()
        if tesseract_path and os.path.exists(tesseract_path):
            self.tesseract_status.configure(text=f"Tesseract: ✅ 정상 ({tesseract_path})", foreground='green')
        elif tesseract_path:
            self.tesseract_status.configure(text=f"Tesseract: ❌ 파일을 찾을 수 없음 ({tesseract_path})", foreground='red')
        else:
            self.tesseract_status.configure(text="Tesseract: ⚠ 경로가 설정되지 않음", foreground='orange')
        
        # Poppler 확인
        poppler_path = self.poppler_path.get()
        pdftoppm_path = os.path.join(poppler_path, 'pdftoppm.exe') if poppler_path else ''
        if poppler_path and os.path.exists(pdftoppm_path):
            self.poppler_status.configure(text=f"Poppler: ✅ 정상 ({poppler_path})", foreground='green')
        elif poppler_path:
            self.poppler_status.configure(text=f"Poppler: ❌ pdftoppm.exe를 찾을 수 없음 ({poppler_path})", foreground='red')
        else:
            self.poppler_status.configure(text="Poppler: ⚠ 경로가 설정되지 않음", foreground='orange')
    
    def select_files(self):
        """PDF 파일 선택"""
        last_dir = self.settings.get('last_input_dir', '')
        files = filedialog.askopenfilenames(
            title="PDF 파일 선택",
            filetypes=[("PDF 파일", "*.pdf"), ("모든 파일", "*.*")],
            initialdir=last_dir if last_dir else BASE_DIR
        )
        if files:
            # 마지막 경로 저장
            self.settings.set('last_input_dir', os.path.dirname(files[0]))
            
            for f in files:
                if f not in self.input_files:
                    self.input_files.append(f)
                    self.file_listbox.insert(tk.END, os.path.basename(f))
            self.log(f"{len(files)}개 파일 추가됨")
    
    def select_folder(self):
        """폴더 내 모든 PDF 선택"""
        last_dir = self.settings.get('last_input_dir', '')
        folder = filedialog.askdirectory(
            title="PDF 파일이 있는 폴더 선택",
            initialdir=last_dir if last_dir else BASE_DIR
        )
        if folder:
            self.settings.set('last_input_dir', folder)
            
            pdf_files = list(Path(folder).glob("*.pdf"))
            added = 0
            for f in pdf_files:
                f_str = str(f)
                if f_str not in self.input_files:
                    self.input_files.append(f_str)
                    self.file_listbox.insert(tk.END, f.name)
                    added += 1
            self.log(f"폴더에서 {added}개 PDF 파일 추가됨")
    
    def clear_files(self):
        """파일 목록 지우기"""
        self.input_files.clear()
        self.file_listbox.delete(0, tk.END)
        self.log("파일 목록 초기화됨")
    
    def select_output_dir(self):
        """출력 폴더 선택"""
        folder = filedialog.askdirectory(
            title="출력 폴더 선택",
            initialdir=self.output_dir.get()
        )
        if folder:
            self.output_dir.set(folder)
            self.settings.set('output_dir', folder)
            self.log(f"출력 폴더: {folder}")
    
    def log(self, message):
        """로그 메시지 추가"""
        self.log_text.configure(state='normal')
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.log_text.insert(tk.END, f"[{timestamp}] {message}\n")
        self.log_text.see(tk.END)
        self.log_text.configure(state='disabled')
    
    def update_status(self, message):
        """상태 레이블 업데이트"""
        self.status_label.configure(text=message)
    
    def update_progress(self, value):
        """진행률 업데이트"""
        self.progress_var.set(value)
        self.progress_percent.configure(text=f"{int(value)}%")
    
    def update_page_progress(self, page_num, total_pages):
        """페이지 단위 진행률 업데이트"""
        page_progress = page_num / total_pages
        total_progress = ((self.current_file_idx + page_progress) / self.total_files) * 100
        self.root.after(0, lambda p=total_progress: self.update_progress(p))
    
    def start_conversion(self):
        """변환 시작"""
        if self.is_converting:
            messagebox.showwarning("경고", "이미 변환이 진행 중입니다.")
            return
        
        if not self.input_files:
            messagebox.showwarning("경고", "변환할 PDF 파일을 선택하세요.")
            return
        
        # 경로 확인
        tesseract_path = self.tesseract_path.get()
        poppler_path = self.poppler_path.get()
        
        if not os.path.exists(tesseract_path):
            messagebox.showerror("오류", "Tesseract OCR 경로가 올바르지 않습니다.\n설정 탭에서 경로를 확인하세요.")
            self.notebook.select(1)  # 설정 탭으로 이동
            return
        
        if not os.path.exists(os.path.join(poppler_path, 'pdftoppm.exe')):
            messagebox.showerror("오류", "Poppler 경로가 올바르지 않습니다.\n설정 탭에서 경로를 확인하세요.")
            self.notebook.select(1)
            return
        
        # 출력 폴더 생성
        os.makedirs(self.output_dir.get(), exist_ok=True)
        
        # 변환 스레드 시작
        self.is_converting = True
        self.convert_btn.configure(state='disabled')
        self.progress_var.set(0)
        
        thread = threading.Thread(target=self.convert_files, daemon=True)
        thread.start()
    
    def convert_files(self):
        """파일 변환 (별도 스레드에서 실행)"""
        try:
            # 동적으로 경로 설정
            self.root.after(0, lambda: self.log("모듈 로딩 중..."))
            import pytesseract
            pytesseract.pytesseract.tesseract_cmd = self.tesseract_path.get()
            
            # Poppler 경로를 환경 변수에 추가
            poppler_path = self.poppler_path.get()
            if poppler_path not in os.environ.get('PATH', ''):
                os.environ['PATH'] = poppler_path + os.pathsep + os.environ.get('PATH', '')
            
            from pdf_layout_extractor import LayoutPreservingExtractor
            extractor = LayoutPreservingExtractor()
            self.root.after(0, lambda: self.log("모듈 로딩 완료"))
            
            self.total_files = len(self.input_files)
            
            for idx, pdf_path in enumerate(self.input_files):
                self.current_file_idx = idx
                file_name = os.path.basename(pdf_path)
                
                self.root.after(0, lambda m=f"변환 중: {file_name} ({idx+1}/{self.total_files})": self.update_status(m))
                self.root.after(0, lambda m=f"▶ 시작: {file_name}": self.log(m))
                time.sleep(0.05)  # GUI 업데이트 대기
                
                try:
                    output_path = os.path.join(
                        self.output_dir.get(),
                        f"{Path(pdf_path).stem}.txt"
                    )
                    
                    result = self.convert_single_file(extractor, pdf_path, output_path)
                    
                    self.root.after(0, lambda m=f"  ✅ 완료: {os.path.basename(output_path)}": self.log(m))
                    
                except Exception as e:
                    error_detail = traceback.format_exc()
                    self.root.after(0, lambda m=f"  ❌ 오류: {str(e)}": self.log(m))
                    self.root.after(0, lambda d=error_detail: self.log(f"  상세: {d}"))
            
            self.root.after(0, lambda: self.update_progress(100))
            self.root.after(0, lambda: self.update_status(f"완료! {self.total_files}개 파일 변환됨"))
            self.root.after(0, lambda: self.log(f"━━━ 모든 변환 완료 ({self.total_files}개 파일) ━━━"))
            self.root.after(0, lambda: messagebox.showinfo("완료", f"{self.total_files}개 파일 변환이 완료되었습니다."))
            
        except Exception as e:
            error_detail = traceback.format_exc()
            self.root.after(0, lambda d=error_detail: self.log(f"치명적 오류:\n{d}"))
            self.root.after(0, lambda: messagebox.showerror("오류", f"변환 중 오류 발생:\n{str(e)}"))
        
        finally:
            self.is_converting = False
            self.root.after(0, lambda: self.convert_btn.configure(state='normal'))
    
    def convert_single_file(self, extractor, pdf_path, output_path):
        """단일 파일 변환"""
        import fitz
        
        pdf_path = Path(pdf_path)
        
        has_text = extractor._check_has_text(pdf_path)
        
        if has_text:
            self.root.after(0, lambda: self.log("  → 텍스트 PDF - PyMuPDF 추출"))
            all_pages_text = self._extract_with_progress_pymupdf(extractor, pdf_path)
        else:
            self.root.after(0, lambda: self.log("  → 스캔 PDF - OCR 추출"))
            all_pages_text = self._extract_with_progress_ocr(extractor, pdf_path)
        
        final_text = '\n'.join(all_pages_text)
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(final_text)
        
        return output_path
    
    def _extract_with_progress_pymupdf(self, extractor, pdf_path):
        """PyMuPDF 추출"""
        import fitz
        
        doc = fitz.open(pdf_path)
        total_pages = len(doc)
        all_pages = []
        
        for page_num in range(total_pages):
            try:
                page = doc[page_num]
                page_width = page.rect.width
                words = page.get_text("words")
                
                if not words:
                    all_pages.append(f"\n{'='*80}\n{page_num + 1}페이지\n{'='*80}\n")
                    self.update_page_progress(page_num + 1, total_pages)
                    time.sleep(0.01)  # GUI 스레드에 제어권 양보
                    continue
                
                column_gap = extractor._detect_column_gap_pymupdf(words, page_width)
                
                if column_gap:
                    left_text = extractor._extract_column_text_pymupdf(words, page_width, 0, column_gap[0])
                    right_text = extractor._extract_column_text_pymupdf(words, page_width, column_gap[1], page_width)
                    page_lines = [f"\n{'='*80}", f"{page_num + 1}페이지", f"{'='*80}\n", left_text, "", right_text]
                    all_pages.append('\n'.join(page_lines))
                    col_info = "2단"
                else:
                    page_text = extractor._extract_single_column_pymupdf(words, page_width)
                    page_lines = [f"\n{'='*80}", f"{page_num + 1}페이지", f"{'='*80}\n", page_text]
                    all_pages.append('\n'.join(page_lines))
                    col_info = "1단"
                
                self.root.after(0, lambda p=page_num+1, t=total_pages, c=col_info: 
                               self.log(f"    페이지 {p}/{t} ({c})"))
                self.update_page_progress(page_num + 1, total_pages)
            except Exception as e:
                self.root.after(0, lambda p=page_num+1, err=str(e): 
                               self.log(f"    ⚠ 페이지 {p} 오류: {err}"))
            
            time.sleep(0.01)  # GUI 스레드에 제어권 양보
        
        doc.close()
        return all_pages
    
    def _extract_with_progress_ocr(self, extractor, pdf_path):
        """OCR 추출 (배치 단위 변환으로 속도와 메모리 균형)"""
        from pdf2image import convert_from_path
        import pytesseract
        import fitz
        
        # 총 페이지 수 확인
        doc = fitz.open(pdf_path)
        total_pages = len(doc)
        doc.close()
        
        # 시스템 메모리 기반 자동 배치 크기 결정
        batch_size = config.BATCH_SIZE
        mem_total = config.SYSTEM_MEMORY_GB
        mem_avail = config.AVAILABLE_MEMORY_GB
        total_batches = (total_pages + batch_size - 1) // batch_size
        
        self.root.after(0, lambda mt=mem_total, ma=mem_avail, b=batch_size:
                       self.log(f"    💾 시스템 메모리: {mt}GB (가용 {ma}GB) → 배치 크기: {b}페이지"))
        self.root.after(0, lambda t=total_pages, b=batch_size, tb=total_batches: 
                       self.log(f"    총 {t}페이지, {b}페이지씩 {tb}배치 OCR 처리 시작..."))
        
        all_pages = []
        
        for batch_idx in range(total_batches):
            batch_start = batch_idx * batch_size  # 0-based index
            batch_end = min(batch_start + batch_size, total_pages)  # 0-based exclusive
            
            self.root.after(0, lambda bs=batch_start+1, be=batch_end, bi=batch_idx+1, tb=total_batches: 
                           self.log(f"    📦 배치 {bi}/{tb} (페이지 {bs}~{be}) 이미지 변환 중..."))
            time.sleep(0.02)  # GUI 업데이트 대기
            
            try:
                # 배치 단위로 PDF → 이미지 변환 (first_page, last_page는 1-based)
                images = convert_from_path(
                    str(pdf_path), dpi=300,
                    first_page=batch_start + 1, last_page=batch_end
                )
            except Exception as e:
                self.root.after(0, lambda bi=batch_idx+1, err=str(e): 
                               self.log(f"    ⚠ 배치 {bi} 이미지 변환 오류: {err}"))
                # 이 배치의 페이지들을 빈 페이지로 처리
                for page_num in range(batch_start, batch_end):
                    all_pages.append(f"\n{'='*80}\n{page_num + 1}페이지\n{'='*80}\n(이미지 변환 실패)")
                continue
            
            # 배치 내 각 이미지에 대해 OCR 수행
            for i, image in enumerate(images):
                page_num = batch_start + i  # 0-based absolute page number
                
                try:
                    img_width, img_height = image.size
                    
                    ocr_data = pytesseract.image_to_data(
                        image, lang='kor',
                        config='--oem 3 --psm 3',
                        output_type=pytesseract.Output.DICT
                    )
                    
                    column_gap = extractor._detect_column_gap(ocr_data, img_width)
                    
                    if column_gap:
                        mid_point = (column_gap[0] + column_gap[1]) // 2
                        left_img = image.crop((0, 0, mid_point, img_height))
                        right_img = image.crop((mid_point, 0, img_width, img_height))
                        
                        left_text = pytesseract.image_to_string(left_img, lang='kor', config='--oem 3 --psm 6')
                        right_text = pytesseract.image_to_string(right_img, lang='kor', config='--oem 3 --psm 6')
                        
                        left_text = extractor._postprocess_ocr_text(left_text)
                        right_text = extractor._postprocess_ocr_text(right_text)
                        
                        page_lines = [f"\n{'='*80}", f"{page_num + 1}페이지", f"{'='*80}\n", left_text, "", right_text]
                        all_pages.append('\n'.join(page_lines))
                        col_info = "2단"
                    else:
                        page_text = pytesseract.image_to_string(image, lang='kor', config='--oem 3 --psm 6')
                        page_text = extractor._postprocess_ocr_text(page_text)
                        
                        page_lines = [f"\n{'='*80}", f"{page_num + 1}페이지", f"{'='*80}\n", page_text]
                        all_pages.append('\n'.join(page_lines))
                        col_info = "1단"
                    
                    self.root.after(0, lambda p=page_num+1, t=total_pages, c=col_info: 
                                   self.log(f"    페이지 {p}/{t} ({c}) 완료"))
                    self.update_page_progress(page_num + 1, total_pages)
                    
                except Exception as e:
                    self.root.after(0, lambda p=page_num+1, err=str(e): 
                                   self.log(f"    ⚠ 페이지 {p} OCR 오류: {err}"))
                
                time.sleep(0.01)  # GUI 스레드에 제어권 양보
            
            # 배치 이미지 메모리 해제
            del images
            time.sleep(0.02)  # 배치 사이 GUI 갱신 여유
        
        return all_pages


def main():
    """메인 함수"""
    root = tk.Tk()
    
    # 아이콘 설정 (있는 경우)
    try:
        icon_path = os.path.join(BASE_DIR, 'icon.ico')
        if os.path.exists(icon_path):
            root.iconbitmap(icon_path)
    except:
        pass
    
    # 스타일 설정
    style = ttk.Style()
    style.configure('TButton', padding=5)
    style.configure('TLabelframe', padding=5)
    
    app = PDFConverterGUI(root)
    root.mainloop()


if __name__ == "__main__":
    main()
