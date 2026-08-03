"""Stitch-inspired working desktop interface for the ABS Translation Suite."""

from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QAbstractItemView, QCheckBox, QFileDialog, QFrame, QGridLayout, QHBoxLayout,
    QComboBox, QDialog, QDialogButtonBox, QInputDialog, QLabel, QLineEdit, QMainWindow, QMessageBox, QPlainTextEdit,
    QProgressBar, QPushButton, QScrollArea, QTableWidget, QTableWidgetItem, QTreeWidget, QTreeWidgetItem,
    QVBoxLayout, QWidget,
)

from app.document_worker import DocumentInspectionWorker
from app.gemini_worker import GeminiTranslationWorker
from app.models import DocumentRecord
from app.ocr_worker import OCRWorker
from app.reporting import export_csv_report, summarize
from app.scan_worker import ScanWorker
from app.scanner_service import ScannerService
from app.settings import set_gemini_api_key
from app.translation_worker import TranslationWorker
from ocr.service import OCRService
from translator.gemini_service import GeminiTranslationService
from translator.service import TranslationService


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.documents: list[DocumentRecord] = []
        self.worker = None
        self.output_folder = Path.cwd() / "output"
        self.setWindowTitle("ABS Translation Document Suite")
        self.resize(1366, 900)
        self.setMinimumSize(1080, 700)
        self.setAcceptDrops(True)
        self._build_interface()
        self._apply_styles()
        self._log("Application ready. Add PDF files, folders, or scan a document.")
        self._update_availability()

    def _build_interface(self) -> None:
        outer = QWidget()
        root = QHBoxLayout(outer)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        root.addWidget(self._build_sidebar())
        root.addWidget(self._build_workspace(), 1)
        self.setCentralWidget(outer)

    def _build_sidebar(self) -> QWidget:
        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(240)
        layout = QVBoxLayout(sidebar)
        layout.setContentsMargins(18, 24, 18, 20)
        layout.setSpacing(8)
        logo = QLabel("PDF")
        logo.setObjectName("logo")
        logo.setAlignment(Qt.AlignCenter)
        logo.setFixedSize(48, 48)
        layout.addWidget(logo)
        brand = QLabel("ABS Suite")
        brand.setObjectName("brand")
        layout.addWidget(brand)
        edition = QLabel("Enterprise Edition")
        edition.setObjectName("muted")
        layout.addWidget(edition)
        layout.addSpacing(26)
        for text, active in (("Dashboard", True), ("Files", False), ("Processing", False), ("Reports", False), ("Settings", False)):
            button = QPushButton(text)
            button.setObjectName("navActive" if active else "nav")
            button.setCursor(Qt.PointingHandCursor)
            if text == "Dashboard":
                button.clicked.connect(lambda: self.scroll_area.verticalScrollBar().setValue(0))
            elif text == "Files":
                button.clicked.connect(self._show_files)
            elif text == "Processing":
                button.clicked.connect(self._show_processing)
            elif text == "Reports":
                button.clicked.connect(self._show_reports)
            else:
                button.clicked.connect(self._show_settings)
            layout.addWidget(button)
        layout.addStretch()
        activity = QPushButton("Activity Log")
        activity.setObjectName("nav")
        activity.clicked.connect(lambda: self.log.setFocus())
        layout.addWidget(activity)
        about = QLabel("Amal Sundar\nIT Support")
        about.setObjectName("profile")
        layout.addWidget(about)
        return sidebar

    def _build_workspace(self) -> QWidget:
        workspace = QWidget()
        layout = QVBoxLayout(workspace)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        header = QFrame()
        header.setObjectName("header")
        header.setFixedHeight(72)
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(28, 0, 28, 0)
        heading = QLabel("ABS Translation Document Suite")
        heading.setObjectName("pageTitle")
        header_layout.addWidget(heading)
        header_layout.addStretch()
        header_layout.addWidget(QLabel("Document automation workspace", objectName="muted"))
        layout.addWidget(header)

        scroll = QScrollArea()
        self.scroll_area = scroll
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        page = QWidget()
        page.setObjectName("page")
        page_layout = QVBoxLayout(page)
        page_layout.setContentsMargins(28, 26, 28, 22)
        page_layout.setSpacing(22)
        intro = QLabel("PDF inspection, OCR conversion, and Arabic-to-English translation workspace\nCreated by Amal Sundar | ABS")
        intro.setObjectName("intro")
        page_layout.addWidget(intro)

        grid = QGridLayout()
        grid.setHorizontalSpacing(24)
        grid.setVerticalSpacing(20)
        grid.setColumnStretch(0, 3)
        grid.setColumnStretch(1, 1)
        left = QVBoxLayout()
        left.setSpacing(20)
        left.addWidget(self._build_upload_card())
        left.addWidget(self._build_files_card(), 1)
        grid.addLayout(left, 0, 0)
        right = QVBoxLayout()
        right.setSpacing(20)
        right.addWidget(self._build_options_card())
        right.addWidget(self._build_actions_card())
        right.addStretch()
        grid.addLayout(right, 0, 1)
        page_layout.addLayout(grid)
        page_layout.addWidget(self._build_log_card())
        scroll.setWidget(page)
        layout.addWidget(scroll, 1)
        layout.addWidget(self._build_footer())
        return workspace

    def _card(self) -> QFrame:
        card = QFrame()
        card.setObjectName("card")
        return card

    def _build_upload_card(self) -> QWidget:
        card = self._card()
        layout = QVBoxLayout(card)
        layout.setContentsMargins(24, 24, 24, 24)
        drop = QFrame()
        drop.setObjectName("dropZone")
        drop_layout = QVBoxLayout(drop)
        drop_layout.setContentsMargins(24, 24, 24, 24)
        title = QLabel("Drag and drop PDF files or folders here")
        title.setObjectName("cardTitle")
        title.setAlignment(Qt.AlignCenter)
        drop_layout.addWidget(title)
        hint = QLabel("Or choose a file, select a folder, or scan directly from a connected device")
        hint.setObjectName("muted")
        hint.setAlignment(Qt.AlignCenter)
        drop_layout.addWidget(hint)
        row = QHBoxLayout()
        row.addStretch()
        add_files = QPushButton("Add PDF Files")
        add_files.clicked.connect(self._choose_files)
        add_folder = QPushButton("Add Folder")
        add_folder.clicked.connect(self._choose_folder)
        self.scan_button = QPushButton("Scan Document")
        self.scan_button.clicked.connect(self._start_scan)
        for button in (add_files, add_folder, self.scan_button):
            button.setObjectName("secondary")
            row.addWidget(button)
        row.addStretch()
        drop_layout.addSpacing(10)
        drop_layout.addLayout(row)
        layout.addWidget(drop)
        return card

    def _build_files_card(self) -> QWidget:
        card = self._card()
        layout = QVBoxLayout(card)
        layout.setContentsMargins(0, 0, 0, 0)
        top = QHBoxLayout()
        top.setContentsMargins(20, 18, 20, 8)
        self.files_title = QLabel("Files (0)")
        self.files_title.setObjectName("cardTitle")
        top.addWidget(self.files_title)
        top.addStretch()
        self.search_field = QLineEdit()
        self.search_field.setPlaceholderText("Search files...")
        self.search_field.setClearButtonEnabled(True)
        self.search_field.textChanged.connect(self._filter_files)
        self.search_field.setMaximumWidth(230)
        top.addWidget(self.search_field)
        layout.addLayout(top)
        self.file_table = QTreeWidget()
        self.file_table.setHeaderLabels(["File", "Pages", "Searchable", "Status / Details"])
        self.file_table.setAlternatingRowColors(True)
        self.file_table.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.file_table.setMinimumHeight(300)
        self.file_table.setColumnWidth(0, 235)
        self.file_table.setColumnWidth(1, 65)
        self.file_table.setColumnWidth(2, 92)
        layout.addWidget(self.file_table)
        bottom = QHBoxLayout()
        bottom.setContentsMargins(20, 8, 20, 16)
        remove = QPushButton("Remove Selected")
        remove.setObjectName("danger")
        remove.clicked.connect(self._remove_selected)
        bottom.addWidget(remove)
        bottom.addStretch()
        layout.addLayout(bottom)
        return card

    def _build_options_card(self) -> QWidget:
        card = self._card()
        layout = QVBoxLayout(card)
        layout.setContentsMargins(20, 20, 20, 20)
        title = QLabel("Processing Options")
        title.setObjectName("cardTitle")
        layout.addWidget(title)
        self.ocr_check = QCheckBox("OCR conversion\nMake scanned PDFs searchable")
        self.translation_check = QCheckBox("Free offline translation\nTranslate Arabic text to English")
        self.gemini_check = QCheckBox("Gemini translation\nTranslate original PDFs with Gemini")
        for check in (self.ocr_check, self.translation_check, self.gemini_check):
            check.setEnabled(False)
            layout.addWidget(check)
        return card

    def _build_actions_card(self) -> QWidget:
        card = self._card()
        layout = QVBoxLayout(card)
        layout.setContentsMargins(20, 20, 20, 20)
        heading = QLabel("Output & Actions")
        heading.setObjectName("cardTitle")
        layout.addWidget(heading)
        layout.addWidget(QLabel("Output Folder", objectName="label"))
        self.output_label = QLabel(str(self.output_folder))
        self.output_label.setObjectName("path")
        self.output_label.setWordWrap(True)
        layout.addWidget(self.output_label)
        layout.addWidget(QLabel("Translation output format", objectName="label"))
        self.output_format = QComboBox()
        self.output_format.addItem("PDF (.pdf)", "pdf")
        self.output_format.addItem("Word document (.docx)", "docx")
        self.output_format.setToolTip("Choose the file type for new English translations.")
        layout.addWidget(self.output_format)
        layout.addWidget(QLabel("Translation domain / profile", objectName="label"))
        self.domain_select = QComboBox()
        self.domain_select.addItem("General Draft", "general")
        self.domain_select.addItem("Kuwait Legal & Legislation", "legal")
        self.domain_select.addItem("Commercial & Financial", "commercial")
        self.domain_select.addItem("Government Correspondence", "government")
        self.domain_select.addItem("Medical & Clinical", "medical")
        self.domain_select.setToolTip("Select domain terminology rules for translation.")
        layout.addWidget(self.domain_select)
        layout.addWidget(QLabel("PDF layout mode", objectName="label"))
        self.layout_mode_select = QComboBox()
        self.layout_mode_select.addItem("Standard Reflowed Draft", "standard")
        self.layout_mode_select.addItem("Invisible Searchable Overlay (Original Scan)", "searchable_overlay")
        self.layout_mode_select.addItem("Side-by-Side Bilingual (Arabic + English)", "side_by_side")
        self.layout_mode_select.setToolTip("Select output PDF rendering mode.")
        layout.addWidget(self.layout_mode_select)


        output = QPushButton("Choose Output Folder")
        output.setObjectName("secondary")
        output.clicked.connect(self._choose_output_folder)
        layout.addWidget(output)
        layout.addSpacing(10)
        self.inspect_button = QPushButton("Start PDF Inspection")
        self.inspect_button.setObjectName("primary")
        self.inspect_button.clicked.connect(self._start_inspection)
        self.ocr_button = QPushButton("Convert Scanned PDFs")
        self.ocr_button.clicked.connect(self._start_ocr)
        self.translation_button = QPushButton("Translate to English (Free)")
        self.translation_button.clicked.connect(self._start_translation)
        self.gemini_button = QPushButton("Translate with Gemini")
        self.gemini_button.clicked.connect(self._start_gemini_translation)
        key = QPushButton("Set Gemini API Key")
        key.clicked.connect(self._set_gemini_key)
        self.stop_button = QPushButton("Stop")
        self.stop_button.setObjectName("danger")
        self.stop_button.setEnabled(False)
        self.stop_button.clicked.connect(self._stop)
        for button in (self.inspect_button, self.ocr_button, self.translation_button, self.gemini_button, key, self.stop_button):
            if not button.objectName():
                button.setObjectName("secondary")
            layout.addWidget(button)
        return card

    def _build_log_card(self) -> QWidget:
        card = self._card()
        layout = QVBoxLayout(card)
        layout.setContentsMargins(20, 16, 20, 16)
        layout.addWidget(QLabel("Activity Log", objectName="cardTitle"))
        self.log = QPlainTextEdit()
        self.log.setReadOnly(True)
        self.log.setMaximumBlockCount(400)
        self.log.setFixedHeight(125)
        layout.addWidget(self.log)
        return card

    def _build_footer(self) -> QWidget:
        footer = QFrame()
        footer.setObjectName("footer")
        layout = QHBoxLayout(footer)
        layout.setContentsMargins(28, 0, 28, 0)
        self.status_label = QLabel("Status: Ready")
        layout.addWidget(self.status_label)
        layout.addStretch()
        layout.addWidget(QLabel("Progress"))
        self.progress_bar = QProgressBar()
        self.progress_bar.setFixedWidth(220)
        self.progress_bar.setValue(0)
        layout.addWidget(self.progress_bar)
        return footer

    def _apply_styles(self) -> None:
        self.setStyleSheet("""
            QMainWindow, QWidget { background: #f8f9ff; color: #0b1c30; font-family: 'Segoe UI', Arial; }
            #sidebar { background: #eff4ff; border-right: 1px solid #c2c6d6; }
            #logo { background: #0053bd; color: white; border-radius: 9px; font-weight: 800; }
            #brand { color: #0053bd; font-size: 22px; font-weight: 800; }
            #header { background: #ffffff; border-bottom: 1px solid #c2c6d6; }
            #page { background: #f8f9ff; }
            #pageTitle { font-size: 20px; font-weight: 700; }
            #intro { color: #424654; font-size: 14px; }
            #card { background: #ffffff; border: 1px solid #e2e8f0; border-radius: 14px; }
            #dropZone { background: #f8f9ff; border: 2px dashed #1d6be5; border-radius: 12px; }
            #cardTitle { font-size: 16px; font-weight: 700; color: #0b1c30; }
            #label { font-size: 12px; font-weight: 700; color: #424654; }
            #muted { color: #727785; font-size: 12px; }
            #profile { background: #ffffff; border: 1px solid #c2c6d6; border-radius: 10px; padding: 10px; font-size: 12px; font-weight: 600; }
            #path { background: #eff4ff; color: #424654; border-radius: 7px; padding: 8px; font-size: 12px; }
            QPushButton { background: #ffffff; color: #0053bd; border: 1px solid #c2c6d6; border-radius: 7px; padding: 9px 12px; font-weight: 600; }
            QPushButton:hover { background: #eff4ff; }
            QPushButton:disabled { background: #edf0f4; color: #9299a4; border-color: #d8dce2; }
            #primary { background: #0053bd; color: white; border: 1px solid #0053bd; }
            #primary:hover { background: #00429a; }
            #danger { color: #ba1a1a; }
            #nav, #navActive { text-align: left; border: none; padding: 11px 12px; }
            #nav { background: transparent; color: #424654; }
            #nav:hover { background: #dce9ff; }
            #navActive { background: #0053bd; color: white; border-radius: 18px; }
            QCheckBox { color: #0b1c30; padding: 7px; spacing: 9px; }
            QCheckBox::indicator { width: 16px; height: 16px; border: 1px solid #727785; border-radius: 4px; background: white; }
            QCheckBox::indicator:checked { background: #0053bd; border-color: #0053bd; }
            QLineEdit, QComboBox { background: #ffffff; color: #0b1c30; border: 1px solid #c2c6d6; border-radius: 7px; padding: 7px; }
            QLineEdit:focus, QComboBox:focus { border: 2px solid #0053bd; }
            QTreeWidget, QPlainTextEdit { background: #ffffff; color: #0b1c30; border: none; }
            QTreeWidget::item { padding: 6px; border-bottom: 1px solid #eef1f5; }
            QTreeWidget::item:alternate { background: #f8f9ff; }
            QHeaderView::section { background: #eff4ff; color: #424654; padding: 7px; border: none; font-weight: 700; }
            #footer { background: #cbdbf5; border-top: 1px solid #c2c6d6; min-height: 54px; }
            QProgressBar { border: 1px solid #aeb7c7; border-radius: 6px; background: white; text-align: center; }
            QProgressBar::chunk { background: #0053bd; border-radius: 5px; }
        """)

    def dragEnterEvent(self, event) -> None:
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dropEvent(self, event) -> None:
        self._add_paths(Path(url.toLocalFile()) for url in event.mimeData().urls())
        event.acceptProposedAction()

    def _choose_files(self) -> None:
        files, _ = QFileDialog.getOpenFileNames(self, "Select PDF files", "", "PDF files (*.pdf)")
        self._add_paths(Path(file) for file in files)

    def _choose_folder(self) -> None:
        folder = QFileDialog.getExistingDirectory(self, "Select folder containing PDFs")
        if folder:
            self._add_paths([Path(folder)])

    def _choose_output_folder(self) -> None:
        folder = QFileDialog.getExistingDirectory(self, "Choose output folder", str(self.output_folder))
        if folder:
            self.output_folder = Path(folder)
            self.output_label.setText(str(self.output_folder))
            self._log(f"Output folder set to: {self.output_folder}")

    def _add_paths(self, paths) -> None:
        # Build a mapping: each resolved file path -> its source root (if from a folder)
        candidate_map: dict[Path, Path | None] = {}
        for path in paths:
            if path.is_dir():
                source_root = path.resolve()
                for pdf in path.rglob("*.pdf"):
                    candidate_map[pdf.resolve()] = source_root
            elif path.suffix.lower() == ".pdf":
                candidate_map[path.resolve()] = None  # standalone file, no mirroring

        existing = {record.path.resolve() for record in self.documents}
        added = 0
        for resolved, source_root in candidate_map.items():
            if resolved not in existing:
                self.documents.append(DocumentRecord(path=resolved, source_root=source_root))
                existing.add(resolved)
                added += 1

        self._refresh_table()
        self.status_label.setText(f"Status: {len(self.documents)} document(s) ready")
        if added:
            self._log(f"Added {added} PDF file(s).")

    def _refresh_table(self) -> None:
        query = self.search_field.text().lower() if hasattr(self, "search_field") else ""
        self.file_table.clear()
        for record in self.documents:
            if query and query not in record.filename.lower():
                continue
            pages = "-" if record.pages is None else str(record.pages)
            searchable = "-" if record.searchable is None else ("Yes" if record.searchable else "No")
            item = QTreeWidgetItem([record.filename, pages, searchable, f"{record.status}: {record.details}"])
            item.setData(0, Qt.UserRole, str(record.path))
            self.file_table.addTopLevelItem(item)
        self.files_title.setText(f"Files ({len(self.documents)})")

    def _filter_files(self) -> None:
        self._refresh_table()

    def _remove_selected(self) -> None:
        paths = {Path(item.data(0, Qt.UserRole)) for item in self.file_table.selectedItems()}
        if not paths:
            return
        self.documents = [record for record in self.documents if record.path not in paths]
        self._refresh_table()
        self._log(f"Removed {len(paths)} document(s).")

    def _show_files(self) -> None:
        self.scroll_area.ensureWidgetVisible(self.file_table)
        self.file_table.setFocus()

    def _show_processing(self) -> None:
        self.scroll_area.ensureWidgetVisible(self.gemini_button)
        self.gemini_button.setFocus()

    def _show_settings(self) -> None:
        self.scroll_area.ensureWidgetVisible(self.output_format)
        self.output_format.setFocus()

    def _show_reports(self) -> None:
        dialog = QDialog(self)
        dialog.setWindowTitle("Batch Reports")
        dialog.resize(900, 600)
        layout = QVBoxLayout(dialog)
        layout.setContentsMargins(22, 22, 22, 22)
        layout.addWidget(QLabel("Translation Batch Report", objectName="cardTitle"))
        summary = summarize(self.documents)
        summary_label = QLabel(
            f"Total: {summary['total']}    Ready: {summary['ready']}    "
            f"OCR complete: {summary['ocr_complete']}    "
            f"Offline complete: {summary['offline_complete']}    "
            f"Gemini complete: {summary['gemini_complete']}    Errors: {summary['errors']}"
        )
        summary_label.setWordWrap(True)
        summary_label.setObjectName("path")
        layout.addWidget(summary_label)
        table = QTableWidget(len(self.documents), 5)
        table.setHorizontalHeaderLabels(["File", "Pages", "Searchable", "Status", "Details"])
        table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        for row, document in enumerate(self.documents):
            values = [
                document.filename,
                str(document.pages or ""),
                "Yes" if document.searchable else ("No" if document.searchable is False else ""),
                document.status,
                document.details,
            ]
            for column, value in enumerate(values):
                table.setItem(row, column, QTableWidgetItem(value))
        table.resizeColumnsToContents()
        layout.addWidget(table, 1)
        export = QPushButton("Export Excel-ready CSV Report")
        export.setObjectName("primary")
        export.clicked.connect(lambda: self._export_report(dialog))
        layout.addWidget(export)
        close = QDialogButtonBox(QDialogButtonBox.Close)
        close.rejected.connect(dialog.reject)
        layout.addWidget(close)

        dialog.setStyleSheet(self.styleSheet())
        dialog.exec()

    def _export_report(self, dialog: QDialog) -> None:
        try:
            destination = export_csv_report(self.documents, self.output_folder)
        except OSError as error:
            QMessageBox.critical(dialog, "Could not create report", str(error))
            return
        self._log(f"Batch report saved: {destination.name}")
        QMessageBox.information(dialog, "Report saved", f"Excel-ready CSV report saved to:\n{destination}")

    def _start_inspection(self) -> None:
        if not self.documents:
            return self._no_documents()
        worker = DocumentInspectionWorker(self.documents)
        self._connect_worker(worker, self._inspection_finished)
        worker.document_scanned.connect(lambda _index, _record: self._refresh_table())
        self._start_worker(worker, "Inspecting PDFs...")

    def _start_ocr(self) -> None:
        if not any(record.searchable is False for record in self.documents):
            QMessageBox.information(self, "No scanned PDFs", "Inspect PDFs first, then run OCR on files marked Searchable: No.")
            return
        worker = OCRWorker(self.documents, self.output_folder)
        self._connect_worker(worker, self._ocr_finished)
        worker.document_converted.connect(lambda _index, _record: self._refresh_table())
        self._start_worker(worker, "Converting scanned PDFs...")

    def _start_translation(self) -> None:
        if not any(record.searchable or record.processable_path for record in self.documents):
            QMessageBox.information(self, "No text ready", "Inspect PDFs first and run OCR on scanned files.")
            return
        worker = TranslationWorker(self.documents, self.output_folder, self._selected_output_format())
        self._connect_worker(worker, self._translation_finished)
        worker.document_translated.connect(lambda _index, _record: self._refresh_table())
        self._start_worker(worker, "Translating with the offline engine...")

    def _start_gemini_translation(self) -> None:
        if not self.documents:
            return self._no_documents()
        domain = self._selected_domain()
        layout_mode = self._selected_layout_mode()
        worker = GeminiTranslationWorker(
            self.documents,
            self.output_folder,
            self._selected_output_format(),
            domain=domain,
            layout_mode=layout_mode,
        )
        self._connect_worker(worker, self._gemini_finished)
        worker.document_translated.connect(lambda _index, _record: self._refresh_table())
        self._start_worker(worker, f"Starting Gemini translation ({domain.title()})...")
        self._log(f"Gemini translation started with '{domain.title()}' profile in '{layout_mode}' layout mode.")



    def _start_scan(self) -> None:
        worker = ScanWorker(self.output_folder)
        worker.log_message.connect(self._log)
        worker.scan_completed.connect(lambda path: self._add_paths([Path(path)]))
        worker.completed.connect(lambda _ok: self._job_finished("Scan complete"))
        self._start_worker(worker, "Opening Windows scanner...")

    def _connect_worker(self, worker, finished_callback) -> None:
        worker.log_message.connect(self._log)
        worker.progress_changed.connect(self._progress_changed)
        worker.completed.connect(finished_callback)

    def _start_worker(self, worker, status: str) -> None:
        self.worker = worker
        self.progress_bar.setValue(0)
        self.status_label.setText(f"Status: {status}")
        self._set_processing(True)
        worker.start()

    def _stop(self) -> None:
        if self.worker and hasattr(self.worker, "cancel"):
            self.worker.cancel()
            self.stop_button.setEnabled(False)
            self.status_label.setText("Status: Stopping after the current step...")
        else:
            self._log("Close the Windows scanner dialog to cancel scanning.")

    def _progress_changed(self, complete: int, total: int) -> None:
        self.progress_bar.setValue(round(complete / total * 100))
        label = "Gemini completed" if isinstance(self.worker, GeminiTranslationWorker) else "Processed"
        self.status_label.setText(f"Status: {label} {complete} of {total} document(s)")

    def _inspection_finished(self) -> None:
        self._job_finished("Inspection complete")

    def _ocr_finished(self) -> None:
        self._job_finished("OCR conversion complete")

    def _translation_finished(self) -> None:
        self._job_finished("Offline translation complete")

    def _gemini_finished(self, successful: bool) -> None:
        self._job_finished("Gemini translation complete" if successful else "Gemini translation did not complete")

    def _job_finished(self, status: str) -> None:
        self._refresh_table()
        self.worker = None
        self._update_availability()
        self.inspect_button.setEnabled(True)
        self.stop_button.setEnabled(False)
        self.status_label.setText(f"Status: {status}")

    def _set_processing(self, processing: bool) -> None:
        for button in (self.inspect_button, self.ocr_button, self.translation_button, self.gemini_button, self.scan_button):
            button.setEnabled(not processing)
        self.stop_button.setEnabled(processing)

    def _update_availability(self) -> None:
        ocr = OCRService().availability()
        translation = TranslationService().availability()
        gemini = GeminiTranslationService().availability()
        scanner_ready, scanner_message = ScannerService.availability()
        self.ocr_button.setEnabled(ocr.ready)
        self.ocr_button.setToolTip(ocr.message)
        self.ocr_check.setEnabled(ocr.ready)
        self.translation_button.setEnabled(translation.ready)
        self.translation_button.setToolTip(translation.message)
        self.translation_check.setEnabled(translation.ready)
        self.gemini_button.setEnabled(gemini.ready)
        self.gemini_button.setToolTip(gemini.message)
        self.gemini_check.setEnabled(gemini.ready)
        self.scan_button.setEnabled(scanner_ready)
        self.scan_button.setToolTip(scanner_message)

    def _set_gemini_key(self) -> None:
        key, accepted = QInputDialog.getText(self, "Set Gemini API Key", "Paste your Gemini API key:", QLineEdit.Password)
        if accepted and key.strip():
            set_gemini_api_key(key.strip())
            self._update_availability()
            self._log("Gemini API key saved locally for this Windows user.")

    def _selected_output_format(self) -> str:
        return str(self.output_format.currentData())

    def _selected_domain(self) -> str:
        return str(self.domain_select.currentData())

    def _selected_layout_mode(self) -> str:
        return str(self.layout_mode_select.currentData())



    def _no_documents(self) -> None:
        QMessageBox.information(self, "No PDFs selected", "Add at least one PDF before starting.")

    def _log(self, message: str) -> None:
        self.log.appendPlainText(message)
