import cv2
import numpy as np
import pytesseract
from PIL import ImageGrab
import asyncio
from googletrans import Translator
import concurrent.futures
import pyperclip
import time
import threading
import os
import json
from pynput import mouse
from pynput.mouse import Button, Controller
from pynput.keyboard import Controller as KeyboardController, Key
import re
from src.py.string_manager import format_string

class Settings:
    def __init__(self, ai_filename=None, app_filename=None, default_filename=None, default_ai_filename=None):
        base_path = os.path.join(os.path.dirname(__file__), '..', 'config')
        if not os.path.exists(base_path): os.makedirs(base_path)
        
        self.ai_filename = ai_filename or os.path.join(base_path, 'ai_config.json')
        self.app_filename = app_filename or os.path.join(base_path, 'app_settings.json')
        self.default_filename = default_filename or os.path.join(base_path, 'default_settings.json')
        self.default_ai_filename = default_ai_filename or os.path.join(base_path, 'default_ai_config.json')
        
        self.data = {}
        self.ocr = {}
        self.auto = {}
        self.prompts = {}
        self.sys = {}
        self.trans = {}
        self.ai_data = {"models": {}}
        
        self.load()

    def load(self):
        import shutil
        # 1. Ensure app_settings.json exists
        if not os.path.exists(self.app_filename) and os.path.exists(self.default_filename):
            try:
                shutil.copy(self.default_filename, self.app_filename)
                self.log(f"[SETTINGS] Created app_settings.json from default.", debug=True)
            except Exception as e: self.log(f"[SETTINGS] Copy app error: {e}")

        # 2. Ensure ai_config.json exists
        if not os.path.exists(self.ai_filename) and os.path.exists(self.default_ai_filename):
            try:
                shutil.copy(self.default_ai_filename, self.ai_filename)
                self.log(f"[SETTINGS] Created ai_config.json from default.", debug=True)
            except Exception as e: self.log(f"[SETTINGS] Copy ai error: {e}")

        # 3. Load from app_settings.json
        source_data = {}
        if os.path.exists(self.app_filename):
            try:
                with open(self.app_filename, 'r', encoding='utf-8') as f:
                    source_data = json.load(f)
            except Exception as e: self.log(f"[SETTINGS] Load error: {e}")

        self.ocr = source_data.get("ocr_settings", {})
        self.auto = source_data.get("automation_settings", {})
        self.prompts = source_data.get("ai_prompts", {})
        self.sys = source_data.get("system_settings", {})
        self.data = source_data.get("app_settings", {})
        self.trans = source_data.get("translation_settings", {})

        # 4. Load AI Config
        if os.path.exists(self.ai_filename):
            try:
                with open(self.ai_filename, 'r', encoding='utf-8') as f:
                    self.ai_data.update(json.load(f))
            except Exception as e: self.log(f"[AI SETTINGS] Load error: {e}")
        
        tess_path = self.sys.get("tesseract_cmd")
        if tess_path:
            pytesseract.pytesseract.tesseract_cmd = tess_path

    def save(self):
        try:
            temp_ai = self.ai_filename + ".tmp"
            with open(temp_ai, 'w', encoding='utf-8') as f:
                json.dump(self.ai_data, f, indent=4, ensure_ascii=False)
            os.replace(temp_ai, self.ai_filename)
            
            full_data = {
                "app_settings": self.data,
                "ocr_settings": self.ocr,
                "automation_settings": self.auto,
                "ai_prompts": self.prompts,
                "system_settings": self.sys,
                "translation_settings": self.trans
            }
            temp_app = self.app_filename + ".tmp"
            with open(temp_app, 'w', encoding='utf-8') as f:
                json.dump(full_data, f, indent=4, ensure_ascii=False)
            os.replace(temp_app, self.app_filename)
            self.log("Settings saved successfully.", debug=True)
        except Exception as e: self.log(f"[SETTINGS] Save error: {e}")

    def log(self, message, debug=False):
        if debug and not self.sys.get("debug_mode", False): return
        timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
        print(f"[{timestamp}] {message}")


class OCRTranslator:
    def __init__(self, screenshot_region=None):
        self.settings = Settings()
        self.screenshot_region = screenshot_region
        self.mouse = Controller()
        self.keyboard = KeyboardController()
        self.is_running = False
        self.lock = threading.Lock()
        self.settings.log(f"OCRTranslator initialized. Mode: {self.settings.data.get('translator')}", debug=True)

    def capture_screenshot(self):
        try:
            if self.screenshot_region:
                x1, y1, x2, y2 = self.screenshot_region
                img = ImageGrab.grab(bbox=(x1, y1, x2, y2))
            else:
                img = ImageGrab.grab()
            img_array = np.array(img)
            img_bgr = cv2.cvtColor(img_array, cv2.COLOR_RGB2BGR)
            
            # Save Screenshots if enabled
            if self.settings.sys.get("save_screenshots", False):
                folder = self.settings.sys.get("screenshots_folder", "src/screenshots")
                if not os.path.exists(folder): os.makedirs(folder)
                path = os.path.join(folder, f"screenshot_{int(time.time())}.png")
                cv2.imwrite(path, img_bgr)
                self.settings.log(f"Screenshot saved to {path}", debug=True)
                
            return img_bgr
        except Exception as e:
            self.settings.log(f"capture_screenshot error: {e}")
            return None

    def extract_text(self, image):
        try:
            # Upscale image for better OCR if it's small
            h, w = image.shape[:2]
            if w < 1000:
                scale = 2
                image = cv2.resize(image, (w*scale, h*scale), interpolation=cv2.INTER_CUBIC)
                self.settings.log(f"Upscaled image from {w}x{h} to {w*scale}x{h*scale}", debug=True)

            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
            # Optional: thresholding for better OCR
            # _, gray = cv2.threshold(gray, 150, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
            
            lang = self.settings.ocr.get("ocr_language", "eng")
            self.settings.log(f"Running OCR (Attempt 1) with lang: {lang}...", debug=True)
            text = pytesseract.image_to_string(gray, lang=lang).strip()
            
            # Fallback: Thresholding if blank
            if not text:
                self.settings.log("OCR Attempt 1 blank. Trying adaptive threshold...", debug=True)
                thresh = cv2.adaptiveThreshold(gray, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C, cv2.THRESH_BINARY, 11, 2)
                text = pytesseract.image_to_string(thresh, lang=lang).strip()
            
            if text:
                self.settings.log(f"OCR found text: {text[:50]}...", debug=True)
            else:
                self.settings.log("OCR failed to find any text.", debug=True)

            # Apply Regex Replacements
            regex_list = self.settings.ocr.get("ocr_regex", [])
            for pattern, repl in regex_list:
                try:
                    new_text = re.sub(pattern, repl, text)
                    if new_text != text:
                        self.settings.log(f"Regex match: '{pattern}' -> '{repl}'", debug=True)
                        text = new_text
                except Exception as e:
                    self.settings.log(f"Regex error ({pattern}): {e}")
            
            return text
        except Exception as e:
            self.settings.log(f"extract_text error: {e}")
            return None

    def translate_custom_ai(self, text, source_lang, target_lang, image=None):
        try:
            model_id = self.settings.data.get("selected_model")
            models = self.settings.ai_data.get("models", {})
            if model_id not in models:
                self.settings.log(f"Model ID '{model_id}' not found in ai_config.json")
                return None
            s = models[model_id]
            fmt = {
                "source_lang": source_lang,
                "target_lang": target_lang,
                "ocr_text": text,
                "story_context": self.settings.prompts.get("story_context", ""),
                "default_system_prompt": self.settings.prompts.get("default_system_prompt", ""),
                "default_prompt": self.settings.prompts.get("default_prompt", "{ocr_text}"),
                "max_recursion_depth": self.settings.sys.get("max_recursion_depth", 10)
            }
            system_msg = format_string(s.get("system_prompt", "{default_system_prompt}"), fmt)
            user_msg = format_string(s.get("user_prompt", "{default_prompt}"), fmt)
            
            has_image = "{ocr_image}" in user_msg
            final_user_content = user_msg.replace("{ocr_image}", "")
            
            messages = [{"role": "system", "content": system_msg}]
            if has_image and image is not None:
                import base64
                _, buffer = cv2.imencode('.jpg', image)
                base64_image = base64.b64encode(buffer).decode('utf-8')
                messages.append({
                    "role": "user",
                    "content": [
                        {"type": "text", "text": final_user_content},
                        {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{base64_image}"}}
                    ]
                })
            else:
                messages.append({"role": "user", "content": user_msg})
            
            payload = {"model": s.get("model", "gpt-3.5-turbo"), "messages": messages}
            
            # Log raw prompt (detail)
            self.settings.log(f"[AI PROMPT] {json.dumps(payload, ensure_ascii=False)}", debug=True)
            
            from src.py.requester import send_ai_request
            response = send_ai_request(s["url"], s["key"], payload, self.settings.data.get("timeout", 30), debug=self.settings.sys.get("debug_mode", False))
            
            # Log raw response (detail)
            self.settings.log(f"[AI RESPONSE] {json.dumps(response, ensure_ascii=False)}", debug=True)
            
            return response['choices'][0]['message']['content'].strip()
        except Exception as e:
            self.settings.log(f"custom_ai error: {e}")
            return None

    def translate_text(self, text, source_lang='en', target_lang='th', image=None):
        if not text: return ""
        translator_type = self.settings.data["translator"]
        if translator_type == "custom endpoint":
            return self.translate_custom_ai(text, source_lang, target_lang, image) or text

        def _call_translate(t, src, dst):
            try:
                tr = Translator()
                res = tr.translate(t, src=src, dest=dst)
                if asyncio.iscoroutine(res):
                    loop = asyncio.new_event_loop()
                    try:
                        asyncio.set_event_loop(loop)
                        res = loop.run_until_complete(res)
                    finally:
                        loop.close()
                return getattr(res, 'text', str(res))
            except Exception: return None

        try:
            timeout = self.settings.data.get("timeout", 30)
            with concurrent.futures.ThreadPoolExecutor(max_workers=1) as ex:
                translated = ex.submit(_call_translate, text, source_lang, target_lang).result(timeout=timeout)
        except Exception: translated = None
        return translated or text

    def copy_to_clipboard(self, text):
        try: pyperclip.copy(text)
        except Exception as e: pass

    def wait_for_click(self):
        self.settings.log("[WAIT] Click on the target area to paste...")
        clicked = threading.Event()
        pos = [0, 0]
        def on_click(x, y, button, pressed):
            if button == Button.left and pressed:
                self.settings.log(f"Click detected at ({x}, {y})", debug=True)
                pos[0], pos[1] = x, y
                clicked.set()
                return False
        with mouse.Listener(on_click=on_click) as listener:
            listener.join()
        return pos[0], pos[1]

    def execute_paste(self):
        try:
            time.sleep(self.settings.auto.get("delay_before_paste", 0.1))
            self.keyboard.press(Key.ctrl)
            time.sleep(0.05)
            self.keyboard.press('v')
            time.sleep(0.02)
            self.keyboard.release('v')
            time.sleep(0.05)
            self.keyboard.release(Key.ctrl)
            time.sleep(0.1)
        except Exception as e: self.settings.log(f"[ERROR] execute_paste: {e}", debug=True)

    def process_full_cycle(self, source_lang=None, target_lang=None):
        source_lang = source_lang or self.settings.data.get("source_lang", "en")
        target_lang = target_lang or self.settings.data.get("target_lang", "th")
        try:
            self.settings.log("[CYCLE] Start", debug=True)
            image = self.capture_screenshot()
            if image is None: return
            
            # 1. Wait and Press T
            time.sleep(self.settings.auto.get("delay_before_start", 0.2))
            self.keyboard.tap('t') 
            
            # 2. OCR
            text = self.extract_text(image)
            self.settings.log(f"[OCR] {text if text else '(Empty)'}", debug=True)
            
            # 3. Wait for User Click
            click_pos = self.wait_for_click()
            
            # 4. Manual Edit (Optional) - Now allows edit even if OCR is blank
            manual_edit_enabled = self.settings.data.get("manual_edit", False)
            if manual_edit_enabled:
                try:
                    self.settings.log("Launching manual editor...", debug=True)
                    import subprocess
                    import sys
                    editor_script = os.path.join(os.path.dirname(__file__), 'text_editor.py')
                    proc = subprocess.run([sys.executable, editor_script, str(click_pos[0]), str(click_pos[1])], input=text or "", capture_output=True, text=True, encoding='utf-8', errors='replace')
                    if proc.returncode == 0:
                        edited_text = proc.stdout.strip()
                        if edited_text:
                            text = edited_text
                            self.settings.log(f"[EDITED OCR] {text}", debug=True)
                            # Reload settings to pick up story_context changes
                            self.settings.load()
                        else:
                            self.settings.log("[EDITED OCR] Cancelled or empty", debug=True)
                            return
                    else:
                        self.settings.log(f"Editor closed with code {proc.returncode}", debug=True)
                except Exception as e:
                    self.settings.log(f"Manual edit error: {e}")
            elif not text:
                self.settings.log("OCR blank and manual edit disabled. Stopping.", debug=True)
                return
            # 5. Translate and Paste
            translated = self.translate_text(text, source_lang, target_lang, image)
            if translated:
                self.settings.log(f"[TRANS] {translated}")
                self.copy_to_clipboard(translated)
                self.execute_paste()
                self.settings.log("[CYCLE] Stop", debug=True)
        except Exception as e: self.settings.log(f"process_full_cycle error: {e}")
