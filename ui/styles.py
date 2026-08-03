APP_STYLESHEET = """
QMainWindow {
    background: #F7F9FC;
}

QWidget {
    font-family: "Segoe UI";
    font-size: 10pt;
    color: #1E293B;
}

/* Main Cards */
QFrame#hero, 
QFrame#panel {
    background: #FFFFFF;
    border: 1px solid #E2E8F0;
    border-radius: 16px;
}

/* Header */
QLabel#title {
    font-size: 24pt;
    font-weight: 800;
    color: #12306B;
}

QLabel#subtitle {
    color: #64748B;
    font-size: 11pt;
}

/* Upload Area */
QLabel#dropHint {
    font-size: 14pt;
    font-weight: 700;
    color: #2563EB;
}


/* Buttons */
QPushButton {
    background: #FFFFFF;
    border: 1px solid #CBD5E1;
    border-radius: 10px;
    padding: 10px 18px;
    font-weight: 600;
    color: #1E3A8A;
}

QPushButton:hover {
    background: #EFF6FF;
    border-color: #2563EB;
}

QPushButton#primary {
    background: #2563EB;
    color: white;
    border-radius: 10px;
    border: none;
}

QPushButton#primary:hover {
    background: #1D4ED8;
}

QPushButton:disabled {
    background: #E5E7EB;
    color: #94A3B8;
}


/* File Table */
QTreeWidget {
    background: white;
    border: 1px solid #E2E8F0;
    border-radius: 12px;
    alternate-background-color: #F8FAFC;
}

QTreeWidget::item {
    padding: 8px;
}


/* Activity Log */
QPlainTextEdit {
    background: #0F172A;
    color: #E2E8F0;
    border-radius: 12px;
    padding: 10px;
    font-family: Consolas;
    font-size: 9pt;
}


/* Progress */
QProgressBar {
    border: 1px solid #CBD5E1;
    border-radius: 8px;
    background: #F1F5F9;
    min-height: 18px;
    text-align: center;
}

QProgressBar::chunk {
    background: #2563EB;
    border-radius: 8px;
}


/* Checkboxes */
QCheckBox {
    spacing: 8px;
    font-weight: 600;
}
"""