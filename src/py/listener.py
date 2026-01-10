import queue
import threading
import time
import keyboard
import subprocess
import json
import sys
import os

sys.path.append(os.path.join(os.path.dirname(__file__), '..', '..'))

from src.py.core import OCRTranslator

def main():
    translator = OCRTranslator()
    evt_q = queue.Queue()

    def worker():
        while True:
            evt = evt_q.get()
            try:
                translator.settings.log("[WORKER] Hotkey triggered", debug=True)
                selector_script = os.path.join(os.path.dirname(__file__), 'selector.py')
                res = None
                try:
                    proc = subprocess.run([sys.executable, selector_script], capture_output=True, text=True)
                    if proc.returncode != 0:
                        translator.settings.log(f"[WORKER] selector error (code {proc.returncode}):\n{proc.stderr}")
                    out = proc.stdout.strip()
                    if out:
                        try:
                            res = json.loads(out)
                        except Exception:
                            translator.settings.log(f"[WORKER] Failed to parse selector output: {out}")
                except Exception as e:
                    translator.settings.log(f"[WORKER] selector failed: {e}")

                area_ok = False
                if res and isinstance(res, dict):
                    area = res.get("area")
                    if "settings" in res:
                        translator.settings.data.update(res["settings"])
                    if "ocr_lang" in res:
                        translator.settings.ocr["ocr_language"] = res["ocr_lang"]
                    if "selection_mode" in res:
                        translator.settings.sys["selection_mode"] = res["selection_mode"]
                    translator.settings.save()
                    if area:
                        translator.screenshot_region = tuple(area)
                        area_ok = True
                
                if area_ok:
                    translator.process_full_cycle()
                else:
                    translator.settings.log("[WORKER] No area set", debug=True)
            finally:
                evt_q.task_done()

    th = threading.Thread(target=worker, daemon=True)
    th.start()

    def on_hotkey():
        if evt_q.qsize() > 0: return
        evt_q.put(1)

    hotkey = translator.settings.data.get("hotkey", "scroll lock")
    try:
        keyboard.add_hotkey(hotkey, on_hotkey)
        translator.settings.log(f"[LISTENER] Registered: {hotkey}", debug=True)
    except:
        keyboard.add_hotkey('scroll lock', on_hotkey)
        translator.settings.log(f"[LISTENER] Registered fallback: scroll lock", debug=True)

    keyboard.wait()

if __name__ == '__main__':
    main()
