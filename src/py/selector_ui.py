from PyQt5.QtWidgets import QMainWindow, QWidget, QHBoxLayout, QApplication, QComboBox, QCheckBox, QLabel, QLineEdit
from PyQt5.QtGui import QPainter, QPen, QCursor, QColor, QPolygon, QPainterPath, QPolygonF
from PyQt5.QtCore import Qt, QRect, QPoint
import json
import os

class AreaSelector(QMainWindow):
    def __init__(self):
        super().__init__()
        self.selected_area = None
        self.start_x = self.start_y = self.end_x = self.end_y = None
        self.is_dragging = False
        self.polygon_points = []
        self.selection_mode = "rectangle"
        
        base_config = os.path.join(os.path.dirname(__file__), '..', 'config')
        self.ai_file = os.path.join(base_config, 'ai_config.json')
        self.app_file = os.path.join(base_config, 'app_settings.json')
        
        self.default_file = os.path.join(base_config, 'default_settings.json')
        
        # Load All Settings
        self.settings = {}
        self.trans_langs = ["en", "th", "ja", "ko", "zh-CN"]
        self.ocr_langs = ["eng", "tha", "jpn"]
        self.ocr_current = "eng"
        
        def load_from_file(path):
            if os.path.exists(path):
                try:
                    with open(path, 'r', encoding='utf-8') as f:
                        return json.load(f)
                except: return {}
            return {}

        # 1. Load Defaults
        defaults = load_from_file(self.default_file)
        self.settings = defaults.get("app_settings", {}).copy()
        self.trans_langs = defaults.get("translation_settings", {}).get("languages", self.trans_langs)
        self.ocr_langs = defaults.get("ocr_settings", {}).get("ocr_languages", self.ocr_langs)
        self.ocr_current = defaults.get("ocr_settings", {}).get("ocr_language", "eng")
        self.save_screens = defaults.get("system_settings", {}).get("save_screenshots", False)
        self.selection_mode = defaults.get("system_settings", {}).get("selection_mode", "rectangle")

        # 2. Load User overwrites
        user_data = load_from_file(self.app_file)
        if "app_settings" in user_data:
            self.settings.update(user_data["app_settings"])
            if "ocr_settings" in user_data:
                self.ocr_current = user_data["ocr_settings"].get("ocr_language", self.ocr_current)
            if "system_settings" in user_data:
                self.selection_mode = user_data["system_settings"].get("selection_mode", self.selection_mode)
        elif user_data: # old format
            self.settings.update(user_data)

        self.models = ["gpt-3.5"]
        self.load_models()
        self.initUI()

    def load_models(self):
        if os.path.exists(self.ai_file):
            try:
                with open(self.ai_file, 'r', encoding='utf-8') as f:
                    ai_data = json.load(f)
                    if "models" in ai_data:
                        self.models = list(ai_data["models"].keys())
            except: pass

    def initUI(self):
        self.setWindowTitle("Select Area")
        self.setGeometry(QApplication.primaryScreen().geometry())
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.setWindowFlags(Qt.FramelessWindowHint | Qt.WindowStaysOnTopHint)
        self.setCursor(QCursor(Qt.CrossCursor))
        self.setMouseTracking(True)
        
        self.container = QWidget(self)
        self.container.setObjectName("mainContainer")
        self.container.setStyleSheet("""
            #mainContainer { 
                background-color: rgba(32, 32, 32, 230); 
                border: 1px solid rgba(255, 255, 255, 0.1);
                border-radius: 12px; 
            }
            QWidget {
                color: #ffffff; 
                font-family: 'Segoe UI Variable Display', 'Segoe UI', sans-serif; 
                font-size: 9pt;
            }
            QComboBox { 
                background-color: rgba(255, 255, 255, 0.06); 
                border: 1px solid rgba(255, 255, 255, 0.08); 
                padding: 4px 8px; 
                border-radius: 6px;
                color: #eeeeee;
            }
            QComboBox:hover {
                background-color: rgba(255, 255, 255, 0.1);
                border: 1px solid rgba(255, 255, 255, 0.15);
            }
            QComboBox::drop-down { border: 0px; }
            QComboBox QAbstractItemView {
                background-color: #2b2b2b;
                color: #ffffff;
                selection-background-color: #0078d4;
                selection-color: #ffffff;
                border: 1px solid #3d3d3d;
                outline: none;
            }
            QListView {
                background-color: #2b2b2b;
                color: #ffffff;
            }
            QCheckBox { spacing: 6px; }
            QCheckBox::indicator {
                width: 18px;
                height: 18px;
                border-radius: 4px;
                border: 1px solid rgba(255, 255, 255, 0.3);
                background: transparent;
            }
            QCheckBox::indicator:checked {
                background-color: #0078d4;
                border-color: #0078d4;
            }
            QLabel { color: rgba(255, 255, 255, 0.7); font-weight: 400; }
            #headerLabel { color: #ffffff; font-weight: 600; margin-right: 2px; }
        """)
        self.container.setCursor(QCursor(Qt.ArrowCursor))
        
        layout = QHBoxLayout(self.container)
        layout.setContentsMargins(15, 10, 15, 10)
        layout.setSpacing(12)
        
        ocr_label = QLabel("OCR:")
        ocr_label.setObjectName("headerLabel")
        layout.addWidget(ocr_label)
        self.ocr_combo = QComboBox()
        self.ocr_combo.addItems(self.ocr_langs)
        self.ocr_combo.setCurrentText(self.ocr_current)
        self.ocr_combo.currentTextChanged.connect(self.update_ocr)
        layout.addWidget(self.ocr_combo)



        mode_label = QLabel("Mode:")
        mode_label.setObjectName("headerLabel")
        layout.addWidget(mode_label)
        self.mode_combo = QComboBox()
        self.mode_combo.addItems(["rectangle", "lasso", "polygal lasso", "oval"])
        self.mode_combo.setCurrentText(self.selection_mode)
        self.mode_combo.currentTextChanged.connect(self.update_selection_mode)
        layout.addWidget(self.mode_combo)



        trans_label = QLabel("Translator:")
        trans_label.setObjectName("headerLabel")
        layout.addWidget(trans_label)
        self.trans_combo = QComboBox()
        self.trans_combo.addItems(["google translate", "custom endpoint"])
        self.trans_combo.setCurrentText(self.settings.get("translator", "google translate"))
        self.settings["translator"] = self.trans_combo.currentText()
        self.trans_combo.currentTextChanged.connect(self.update_trans)
        layout.addWidget(self.trans_combo)



        lang_label = QLabel("Lang:")
        lang_label.setObjectName("headerLabel")
        layout.addWidget(lang_label)
        self.src_combo = QComboBox()
        self.src_combo.addItems(self.trans_langs)
        self.src_combo.setCurrentText(self.settings.get("source_lang", "en"))
        self.settings["source_lang"] = self.src_combo.currentText()
        self.src_combo.currentTextChanged.connect(self.update_src)
        layout.addWidget(self.src_combo)
        layout.addWidget(QLabel("→"))
        self.dst_combo = QComboBox()
        self.dst_combo.addItems(self.trans_langs)
        self.dst_combo.setCurrentText(self.settings.get("target_lang", "th"))
        self.settings["target_lang"] = self.dst_combo.currentText()
        self.dst_combo.currentTextChanged.connect(self.update_dst)
        layout.addWidget(self.dst_combo)
        


        self.model_label = QLabel("Model:")
        self.model_label.setObjectName("headerLabel")
        layout.addWidget(self.model_label)
        self.model_combo = QComboBox()
        self.model_combo.addItems(self.models)
        self.model_combo.setCurrentText(self.settings.get("selected_model", "gpt-3.5"))
        self.settings["selected_model"] = self.model_combo.currentText()
        self.model_combo.currentTextChanged.connect(self.update_model)
        layout.addWidget(self.model_combo)
        
        # Initial visibility
        is_custom = self.settings.get("translator") == "custom endpoint"
        self.model_label.setVisible(is_custom)
        self.model_combo.setVisible(is_custom)
        

        
        self.edit_check = QCheckBox("Edit")
        self.edit_check.setChecked(self.settings.get("manual_edit", False))
        self.settings["manual_edit"] = self.edit_check.isChecked()
        self.edit_check.stateChanged.connect(self.update_edit)
        layout.addWidget(self.edit_check)
        
        self.container.adjustSize()
        self.container.move((self.width() - self.container.width()) // 2, 40)

    def save_all_settings(self):
        try:
            data = {}
            if os.path.exists(self.app_file):
                try:
                    with open(self.app_file, 'r', encoding='utf-8') as f:
                        data = json.load(f)
                except: data = {}
            
            if "app_settings" not in data: data["app_settings"] = {}
            if "ocr_settings" not in data: data["ocr_settings"] = {}
            if "system_settings" not in data: data["system_settings"] = {}
            
            data["app_settings"].update(self.settings)
            data["ocr_settings"]["ocr_language"] = self.ocr_current
            data["system_settings"]["selection_mode"] = self.selection_mode
            
            with open(self.app_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=4, ensure_ascii=False)
        except: pass

    def update_ocr(self, val): 
        self.ocr_current = val
        self.save_all_settings()
        self.recenter_container()
    def update_trans(self, val):
        self.settings["translator"] = val
        is_custom = val == "custom endpoint"
        self.model_label.setVisible(is_custom)
        self.model_combo.setVisible(is_custom)
        self.save_all_settings()
        self.recenter_container()
    def update_src(self, val): 
        self.settings["source_lang"] = val
        self.save_all_settings()
        self.recenter_container()
    def update_dst(self, val): 
        self.settings["target_lang"] = val
        self.save_all_settings()
        self.recenter_container()
    def update_model(self, val): 
        self.settings["selected_model"] = val
        self.save_all_settings()
        self.recenter_container()
    def update_edit(self, state): 
        self.settings["manual_edit"] = bool(state)
        self.save_all_settings()
        self.recenter_container()
    
    def recenter_container(self):
        self.container.adjustSize()
        self.container.move((self.width() - self.container.width()) // 2, 40)
    
    def update_selection_mode(self, val):
        self.selection_mode = val
        self.save_all_settings()
        self.polygon_points = []
        self.recenter_container()
        self.update()

    def mousePressEvent(self, event):
        if self.container.geometry().contains(event.pos()): return
        
        if self.selection_mode == "polygal lasso":
            if event.button() == Qt.LeftButton:
                self.polygon_points.append(event.pos())
                self.update()
            elif event.button() == Qt.RightButton and len(self.polygon_points) > 2:
                self.finish_selection()
            return

        self.start_x, self.start_y = event.x(), event.y()
        self.is_dragging = True
        self.polygon_points = [event.pos()]
        self.update()

    def mouseMoveEvent(self, event):
        if self.is_dragging:
            self.end_x, self.end_y = event.x(), event.y()
            if self.selection_mode == "lasso":
                self.polygon_points.append(event.pos())
            self.update()

    def mouseReleaseEvent(self, event):
        if self.is_dragging:
            self.end_x, self.end_y = event.x(), event.y()
            self.is_dragging = False
            
            if self.selection_mode in ["rectangle", "oval"]:
                x1, x2 = min(self.start_x, self.end_x), max(self.start_x, self.end_x)
                y1, y2 = min(self.start_y, self.end_y), max(self.start_y, self.end_y)
                if x2 - x1 > 2 and y2 - y1 > 2:
                    self.selected_area = (x1, y1, x2, y2)
                    self.close()
            elif self.selection_mode == "lasso":
                if len(self.polygon_points) > 3:
                    self.finish_selection()
                else:
                    self.polygon_points = []
                    self.update()

    def mouseDoubleClickEvent(self, event):
        if self.selection_mode == "polygal lasso" and len(self.polygon_points) > 2:
            self.finish_selection()

    def finish_selection(self):
        if not self.polygon_points: return
        xs = [p.x() for p in self.polygon_points]
        ys = [p.y() for p in self.polygon_points]
        x1, x2 = min(xs), max(xs)
        y1, y2 = min(ys), max(ys)
        if x2 - x1 > 2 and y2 - y1 > 2:
            self.selected_area = (x1, y1, x2, y2)
            self.close()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor(0, 0, 0, 100))
        
        if self.selection_mode in ["rectangle", "oval"]:
            if self.is_dragging and self.start_x is not None and self.end_x is not None:
                x1, y1, x2, y2 = min(self.start_x, self.end_x), min(self.start_y, self.end_y), max(self.start_x, self.end_x), max(self.start_y, self.end_y)
                rect = QRect(x1, y1, x2 - x1, y2 - y1)
                
                painter.setCompositionMode(QPainter.CompositionMode_Clear)
                if self.selection_mode == "rectangle":
                    painter.drawRect(rect)
                else:
                    painter.drawEllipse(rect)
                
                painter.setCompositionMode(QPainter.CompositionMode_SourceOver)
                painter.setPen(QPen(Qt.red, 2, Qt.SolidLine))
                if self.selection_mode == "rectangle":
                    painter.drawRect(rect)
                else:
                    painter.drawEllipse(rect)
                painter.setPen(Qt.white)
                painter.drawText(x1, y1 - 5, f"{x2-x1} x {y2-y1}")
        
        elif self.selection_mode in ["lasso", "polygal lasso"]:
            if len(self.polygon_points) > 1:
                poly = QPolygon(self.polygon_points)
                
                painter.setCompositionMode(QPainter.CompositionMode_Clear)
                path = QPainterPath()
                path.addPolygon(QPolygonF(poly))
                painter.fillPath(path, Qt.white)
                
                painter.setCompositionMode(QPainter.CompositionMode_SourceOver)
                painter.setPen(QPen(Qt.red, 2, Qt.SolidLine))
                painter.drawPolyline(poly)
            
            if self.selection_mode == "lasso" and self.is_dragging:
                pass

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_Escape:
            if self.selection_mode == "polygal lasso" and self.polygon_points:
                self.polygon_points.pop()
                self.update()
            else:
                self.selected_area = None
                self.close()
        elif event.key() == Qt.Key_Return or event.key() == Qt.Key_Enter:
            if self.selection_mode == "polygal lasso" and len(self.polygon_points) > 2:
                self.finish_selection()
