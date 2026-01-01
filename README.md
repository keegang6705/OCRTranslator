# OCRTranslator

A powerful screen OCR and translation tool designed for manga/content creators.

## How to use

1. **Trigger**: Press the hotkey (`Scroll Lock` by default) to open the selection UI.
2. **Select**: Draw a rectangle over the text you want to OCR.
3. **Automate**: The app will automatically switch to the text tool (presses 'T') in your active application.
4. **Target**: **Left-click** on the specific area where you want to paste the translation.
5. **Edit & Confirm**: If manual edit is enabled, a window will pop up to let you fix the OCR text.
6. **Paste**: The app translates the text and automatically pastes (**Ctrl+V**) it into your target.

## Quick Start

1. **Install Dependencies**:
   ```bash
   pip install PyQt5 pytesseract Pillow numpy opencv-python googletrans==3.1.0a0 pyperclip pynput keyboard
   ```
2. **Install Tesseract**: Ensure Tesseract-OCR is installed on your system and set the path in `src/config/app_settings.json`.
3. **Run**:
   ```bash
   python main.py
   ```
4. **Hotkey**: Press `Scroll Lock` (default) to start selection.

## Configuration

- `src/config/app_settings.json`: App behavior, languages, and hotkeys.
- `src/config/ai_config.json`: Add your API keys for custom AI translation.
- `src/config/default_settings.json`: Global defaults for OCR and translation.
- `src/config/default_ai_config.json`: Global defaults for AI translation.

## Requirements

- Python 3.10+
- Tesseract OCR (Windows/Linux/MacOS)
