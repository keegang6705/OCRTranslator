from PyQt5.QtWidgets import QMainWindow, QWidget, QVBoxLayout, QTextEdit, QPushButton, QHBoxLayout, QApplication, QLabel, QFrame, QCheckBox
from PyQt5.QtCore import Qt, QTimer, QSize
from PyQt5.QtGui import QFont, QColor
import json
import sys
import os

class TextEditor(QMainWindow):
    def __init__(self, text, x=None, y=None):
        super().__init__()
        self.text = text
        self.result = text
        self.confirmed = False
        self.story_context = ""
        self.load_story_context()
        self.initUI()
        if x is not None and y is not None:
            # Offset to center on click
            self.move(max(0, x - self.width() // 2), max(0, y - self.height() // 2))
    
    def load_story_context(self):
        try:
            app_config_path = os.path.join(os.path.dirname(__file__), '..', 'config', 'app_settings.json')
            if os.path.exists(app_config_path):
                with open(app_config_path, 'r', encoding='utf-8') as f:
                    settings = json.load(f)
                    self.story_context = settings.get('ai_prompts', {}).get('story_context', '')
        except:
            self.story_context = ""

    def initUI(self):
        self.setWindowTitle("Review OCR Text")
        self.setWindowFlags(Qt.WindowStaysOnTopHint | Qt.CustomizeWindowHint | Qt.WindowTitleHint | Qt.WindowCloseButtonHint)
        self.resize(500, 550)
        
        # Modern Dark Theme
        self.setStyleSheet("""
            QMainWindow {
                background-color: #1c1c1c;
            }
            QWidget#centralWidget {
                background-color: #1c1c1c;
            }
            QLabel {
                color: #ffffff;
                font-family: 'Segoe UI Variable Display', 'Segoe UI';
                font-size: 11pt;
                font-weight: 500;
                margin-bottom: 5px;
            }
            QTextEdit {
                background-color: #2b2b2b;
                color: #e0e0e0;
                border: 1px solid #3d3d3d;
                border-radius: 8px;
                padding: 12px;
                font-family: 'Segoe UI', sans-serif;
                font-size: 10.5pt;
                line-height: 1.5;
                selection-background-color: #0078d4;
            }
            QTextEdit:focus {
                border: 2px solid #0078d4;
                background-color: #323232;
            }
            QCheckBox {
                color: #cccccc;
                font-family: 'Segoe UI', sans-serif;
                font-size: 9.5pt;
                spacing: 8px;
            }
            QCheckBox::indicator {
                width: 18px;
                height: 18px;
                border-radius: 4px;
                border: 1px solid #444444;
                background-color: #2b2b2b;
            }
            QCheckBox::indicator:hover {
                border-color: #0078d4;
            }
            QCheckBox::indicator:checked {
                background-color: #0078d4;
                border-color: #0078d4;
            }
            QPushButton {
                padding: 8px 24px;
                border-radius: 6px;
                font-family: 'Segoe UI', sans-serif;
                font-size: 9.5pt;
                font-weight: 500;
            }
            #btnSend {
                background-color: #0078d4;
                color: white;
                border: none;
            }
            #btnSend:hover {
                background-color: #1084d8;
            }
            #btnSend:pressed {
                background-color: #006cc1;
            }
            #btnCancel {
                background-color: transparent;
                color: #cccccc;
                border: 1px solid #444444;
            }
            #btnCancel:hover {
                background-color: rgba(255, 255, 255, 0.05);
                color: white;
                border-color: #666666;
            }
        """)
        
        central_widget = QWidget()
        central_widget.setObjectName("centralWidget")
        self.setCentralWidget(central_widget)
        layout = QVBoxLayout(central_widget)
        layout.setContentsMargins(20, 20, 20, 20)
        layout.setSpacing(15)
        
        title_label = QLabel("Edit OCR Content")
        layout.addWidget(title_label)
        
        self.text_edit = QTextEdit()
        self.text_edit.setPlainText(self.text)
        layout.addWidget(self.text_edit)
        
        context_label = QLabel("Story Context")
        layout.addWidget(context_label)
        
        self.context_edit = QTextEdit()
        self.context_edit.setPlainText(self.story_context)
        self.context_edit.setMaximumHeight(100)
        layout.addWidget(self.context_edit)
        
        self.remember_checkbox = QCheckBox("Remember context")
        self.remember_checkbox.setChecked(False)
        layout.addWidget(self.remember_checkbox)
        
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(10)
        
        self.btn_cancel = QPushButton("Discard")
        self.btn_cancel.setObjectName("btnCancel")
        self.btn_cancel.setCursor(Qt.PointingHandCursor)
        self.btn_cancel.clicked.connect(self.close)
        
        self.btn_send = QPushButton("Translate")
        self.btn_send.setObjectName("btnSend")
        self.btn_send.setCursor(Qt.PointingHandCursor)
        self.btn_send.clicked.connect(self.on_send)
        
        btn_layout.addStretch()
        btn_layout.addWidget(self.btn_cancel)
        btn_layout.addWidget(self.btn_send)
        layout.addLayout(btn_layout)

    def on_send(self):
        self.result = self.text_edit.toPlainText()
        self.confirmed = True
        
        if self.remember_checkbox.isChecked():
            self.save_story_context()
        
        self.close()
    
    def save_story_context(self):
        try:
            app_config_path = os.path.join(os.path.dirname(__file__), '..', 'config', 'app_settings.json')
            
            # Read existing app_settings.json
            settings = {}
            if os.path.exists(app_config_path):
                with open(app_config_path, 'r', encoding='utf-8') as f:
                    settings = json.load(f)
            
            # Update story_context
            if 'ai_prompts' not in settings:
                settings['ai_prompts'] = {}
            
            settings['ai_prompts']['story_context'] = self.context_edit.toPlainText()
            
            # Save back to app_settings.json
            with open(app_config_path, 'w', encoding='utf-8') as f:
                json.dump(settings, f, indent=4, ensure_ascii=False)
        except Exception as e:
            pass

def main():
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
    if hasattr(sys.stdin, 'reconfigure'):
        sys.stdin.reconfigure(encoding='utf-8')
    
    input_text = sys.stdin.read().strip()
    
    x, y = None, None
    if len(sys.argv) >= 3:
        try:
            x = int(sys.argv[1])
            y = int(sys.argv[2])
        except: pass

    app = QApplication(sys.argv)
    editor = TextEditor(input_text, x, y)
    editor.show()
    editor.raise_()
    editor.activateWindow()
    
    app.exec_()
    
    if editor.confirmed:
        sys.stdout.write(editor.result)
    else:
        sys.stdout.write("")

if __name__ == "__main__":
    main()
