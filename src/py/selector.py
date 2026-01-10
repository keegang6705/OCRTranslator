import json
import sys
import time
import os

sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..'))

from src.py.selector_ui import AreaSelector
from PyQt5.QtWidgets import QApplication

def run_selector():
    app = QApplication.instance()
    if app is None:
        app = QApplication([])
    
    from PyQt5.QtCore import Qt
    app.setEffectEnabled(Qt.UI_AnimateCombo, False)
    app.setEffectEnabled(Qt.UI_AnimateTooltip, False)
    app.setEffectEnabled(Qt.UI_AnimateMenu, False)

    selector = AreaSelector()
    selector.showFullScreen()
    selector.raise_()
    selector.activateWindow()

    while selector.isVisible():
        app.processEvents()
        time.sleep(0.05)

    print(json.dumps({"area": selector.selected_area, "settings": selector.settings, "ocr_lang": selector.ocr_current, "selection_mode": selector.selection_mode}))

if __name__ == '__main__':
    run_selector()
