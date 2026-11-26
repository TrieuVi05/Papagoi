"""Shared dark-glass palette and Qt stylesheet for Papagoi."""

APP_STYLESHEET = """
QWidget {
    color: #F4F4F5;
    font-family: "Segoe UI Variable";
    font-size: 13px;
}

QMainWindow, QDialog {
    background: transparent;
}

QToolTip {
    color: #FAFAFA;
    background-color: #18181B;
    border: 1px solid #52525B;
    border-radius: 6px;
    padding: 5px 8px;
    font-size: 12px;
}

QWidget#VocabWindow {
    background-color: #18181B;
}

QFrame#GlassCard {
    background-color: rgba(24, 24, 27, 224);
    border: 1px solid #3F3F46;
    border-radius: 12px;
}

QLabel#BrandTitle {
    color: #FAFAFA;
    font-size: 14px;
    font-weight: 700;
    letter-spacing: 0.4px;
}

QLabel#SectionLabel {
    color: #A1A1AA;
    font-size: 10px;
    font-weight: 700;
}

QLabel#MutedText, QLabel#SourceText {
    color: #A1A1AA;
}

QComboBox {
    min-height: 34px;
    padding: 0 12px;
    color: #E4E4E7;
    background: #27272A;
    border: 1px solid #3F3F46;
    border-radius: 10px;
    font-weight: 600;
}
QComboBox:hover {
    border-color: #52525B;
}
QComboBox::drop-down {
    width: 26px;
    border: 0;
}
QComboBox QAbstractItemView {
    color: #F4F4F5;
    background: #27272A;
    selection-background-color: #3F3F46;
    border: 1px solid #52525B;
    outline: 0;
    padding: 4px;
}

QPushButton {
    min-height: 32px;
    padding: 0 12px;
    color: #D4D4D8;
    background: #27272A;
    border: 1px solid #3F3F46;
    border-radius: 9px;
    font-weight: 600;
}
QPushButton:hover {
    color: #FFFFFF;
    background: #3F3F46;
    border-color: #52525B;
}
QPushButton:pressed {
    background: #18181B;
}
QPushButton:checked {
    color: #DBEAFE;
    background: #1E3A5F;
    border-color: #3B82F6;
}
QPushButton#PrimaryButton {
    color: #FFFFFF;
    background: #2563EB;
    border-color: #3B82F6;
}
QPushButton#PrimaryButton:hover {
    background: #3B82F6;
}
QPushButton#QuietButton {
    min-height: 28px;
    padding: 0 8px;
    background: transparent;
    border-color: transparent;
}
QPushButton#QuietButton:hover {
    background: #3F3F46;
}
QPushButton#IconButton {
    min-width: 30px;
    min-height: 28px;
    max-height: 30px;
    padding: 0 8px;
    font-size: 13px;
}
QPushButton#OverlaySaveButton {
    min-height: 24px;
    max-height: 26px;
    padding: 0 10px;
    color: #DBEAFE;
    background: rgba(37, 99, 235, 190);
    border: 1px solid rgba(96, 165, 250, 140);
    border-radius: 7px;
    font-size: 11px;
    font-weight: 600;
}
QPushButton#OverlaySaveButton:hover {
    color: #FFFFFF;
    background: #2563EB;
    border-color: #60A5FA;
}
QPushButton#OverlaySaveButton:disabled {
    color: #71717A;
    background: rgba(39, 39, 42, 160);
    border-color: rgba(63, 63, 70, 160);
}

QSlider::groove:horizontal {
    height: 4px;
    background: #52525B;
    border-radius: 2px;
}
QSlider::sub-page:horizontal {
    background: #60A5FA;
    border-radius: 2px;
}
QSlider::handle:horizontal {
    width: 12px;
    margin: -5px 0;
    background: #E4E4E7;
    border: 1px solid #A1A1AA;
    border-radius: 6px;
}

QTextBrowser {
    color: #F4F4F5;
    background: transparent;
    border: 0;
    selection-background-color: #2563EB;
}
QLineEdit {
    min-height: 34px;
    padding: 0 12px;
    color: #F4F4F5;
    background: #27272A;
    border: 1px solid #3F3F46;
    border-radius: 9px;
    selection-background-color: #2563EB;
}
QLineEdit:focus {
    border-color: #3B82F6;
}
QTextBrowser#SourceText {
    color: #D4D4D8;
    font-size: 12px;
}
QTextBrowser#TranslationText {
    color: #F0F9FF;
}

QTableWidget {
    color: #E4E4E7;
    background: #18181B;
    alternate-background-color: #202024;
    gridline-color: #3F3F46;
    border: 1px solid #3F3F46;
    border-radius: 8px;
}
QHeaderView::section {
    color: #A1A1AA;
    background: #27272A;
    border: 0;
    padding: 8px;
    font-weight: 700;
}
"""

CARD_STYLESHEET = """
QFrame#GlassCard {
    background-color: rgba(18, 18, 22, %d);
    border: 1px solid rgba(255, 255, 255, 28);
    border-radius: 14px;
}
"""
