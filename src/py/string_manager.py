import re

# Available variables in templates:
# source_lang   - Source language code (e.g., 'en')
# target_lang   - Target language code (e.g., 'th')
# ocr_text      - Extracted text from screenshot
# ocr_image     - Image placeholder (for vision models)

# story_context         - Additional context from editor
# default_prompt        - Prompt in the settings
# default_system_prompt - System prompt in the settings

def format_string(template, data, depth=0):
    """
    Handles dynamic logic and expressions in templates using {{expression}}.
    If expression fails or variable is missing, returns the original tag.
    Supports recursive formatting up to max_recursion_depth.
    """
    if not template or not isinstance(template, str):
        return template
    
    max_depth = data.get("max_recursion_depth", 10)
    if depth > max_depth:
        return template

    pattern = r"\{\{(.*?)\}\}"
    
    def replace_dynamic(match):
        expr = match.group(1)
        try:
            result = eval(expr.strip(), {"__builtins__": {}}, data)
            return str(result)
        except Exception:
            return match.group(0)

    result = re.sub(pattern, replace_dynamic, template)
    
    # Standard placeholder replacement
    try:
        formatted = result.format(**data)
    except Exception:
        formatted = result
        for k, v in data.items():
            formatted = formatted.replace(f"{{{k}}}", str(v))
    
    # If the result still contains placeholders or dynamic tags, and we haven't hit depth limit, recurse
    if (re.search(pattern, formatted) or re.search(r"\{.*?\}", formatted)) and formatted != template:
        return format_string(formatted, data, depth + 1)
        
    return formatted
