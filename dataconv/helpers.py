import re
from typing import Any, Dict, List, Tuple, Union

# shared utilities across format engines
# dumping random helper functions here bc they're used everywhere lol

def flattenDict(data: Dict, parent_key: str = '', sep: str = '.') -> Dict:
    """flatten nested dict to dot-notation keys"""
    items = []
    if not isinstance(data, dict):
        return data

    for k, v in data.items():
        newKey = f"{parent_key}{sep}{k}" if parent_key else k
        if isinstance(v, dict):
            items.extend(flattenDict(v, newKey, sep=sep).items())
        elif isinstance(v, list):
            # dont think this handles nested lists tho but whatever it works
            items.append((newKey, v))
        else:
            items.append((newKey, v))
    return dict(items)

def unflatten_dict(data: Dict, sep: str = '.') -> Dict:
    """take dot-notation keys and rebuild nested dict"""
    result = {}
    for key, value in data.items():
        parts = key.split(sep)
        current = result
        for part in parts[:-1]:
            if part not in current:
                current[part] = {}
            current = current[part]
        current[parts[-1]] = value
    return result

def coerce_scalar(value: str) -> Any:
    """convert string to appropriate type (int, float, bool, null, or string)"""
    if value is None:
        return None

    if isinstance(value, (int, float, bool)) or value is None:
        return value

    v_lower = str(value).lower().strip()

    # check bool
    if v_lower in ('true', 'yes', 'on'):
        return True
    if v_lower in ('false', 'no', 'off'):
        return False

    # check null
    if v_lower in ('null', 'none', '~'):
        return None

    # check int
    if re.match(r'^-?\d+$', v_lower):
        return int(value)

    # check float
    if re.match(r'^-?\d+\.\d+([eE][+-]?\d+)?$', v_lower):
        return float(value)

    return value

def formatError(path: List[Union[str, int]], msg: str) -> str:
    """build a dotted/bracketed path string for error messages"""
    result = ""
    for p in path:
        if isinstance(p, int):
            result += f"[{p}]"
        else:
            if result:
                result += f".{p}"
            else:
                result = p
    return f"{result}: {msg}"

# old version of coerce that did it differently, might need it later? idk
# def coerce_scalar_old(value):
#     if value is None:
#         return None
#     v = str(value).strip().lower()
#     try:
#         if v == "true":
#             return True
#         elif v == "false":
#             return False
#         elif v == "null":
#             return None
#         else:
#             # try int first
#             try:
#                 return int(value)
#             except:
#                 pass
#             # then float
#             try:
#                 return float(value)
#             except:
#                 pass
#     except:
#         pass
#     return value

def escape_csv_field(field: str) -> str:
    """escape a field for CSV if needed (quotes + doubling internal quotes)"""
    if not isinstance(field, str):
        field = str(field)

    if ',' in field or '"' in field or '\n' in field:
        escaped = field.replace('"', '""')
        return f'"{escaped}"'
    return field

def unescape_csv_field(field: str) -> str:
    """unescape a quoted CSV field"""
    if field.startswith('"') and field.endswith('"'):
        field = field[1:-1]
        field = field.replace('""', '"')
    return field

def is_dict_like(obj: Any) -> bool:
    """check if something looks like a dict"""
    return isinstance(obj, dict)

def is_list_like(obj: Any) -> bool:
    """check if something looks like a list"""
    return isinstance(obj, (list, tuple))
