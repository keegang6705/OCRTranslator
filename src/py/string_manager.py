import re

# Available variables in templates:
# source_lang   - Source language code (e.g., 'en')
# target_lang   - Target language code (e.g., 'th')
# ocr_text      - Extracted text from screenshot
# story_context - Additional context from editor
# ocr_image     - Image placeholder (for vision models)

#default_system_prompt - System prompt in the settings
#default_prompt        - Prompt in the settings

def format_string(template, data):
    """
    Handles dynamic logic and expressions in templates using {{expression}}.
    If expression fails or variable is missing, returns the original tag.
    """
    if not template:
        return ""
    
    pattern = r"\{\{(.*?)\}\}"
    
    def replace_dynamic(match):
        expr = match.group(1)
        try:
            result = eval(expr.strip(), {"__builtins__": {}}, data)
            return str(result)
        except Exception:
            return match.group(0)

    result = re.sub(pattern, replace_dynamic, template)
    
    try:
        return result.format(**data)
    except Exception:
        for k, v in data.items():
            result = result.replace(f"{{{k}}}", str(v))
        return result
