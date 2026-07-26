import re
from typing import Any, Dict, List
from dataconv.helpers import coerce_scalar

# hand-rolled mini TOML parser
# honestly toml is pretty straightforward, easier than yaml at least
# supports [sections], key=value, strings, ints, floats, bools, arrays (no fancy stuff)

def parse_toml_value(val_str: str) -> Any:
    """parse a TOML value string"""
    val_str = val_str.strip()

    # string (quoted)
    if val_str.startswith('"') and val_str.endswith('"'):
        return val_str[1:-1]
    if val_str.startswith("'") and val_str.endswith("'"):
        return val_str[1:-1]

    # array
    if val_str.startswith('[') and val_str.endswith(']'):
        inner = val_str[1:-1].strip()
        if not inner:
            return []
        items = [coerce_scalar(x.strip().strip('"').strip("'")) for x in inner.split(',')]
        return items

    # try coercion
    return coerce_scalar(val_str)

def load_toml(content: str) -> Dict:
    """parse TOML content to dict"""
    root = {}
    current_section = root
    section_name = None

    for line in content.split('\n'):
        line = line.strip()

        # skip empty lines and comments
        if not line or line.startswith('#'):
            continue

        # section header
        if line.startswith('[') and line.endswith(']'):
            section_name = line[1:-1].strip()
            root[section_name] = {}
            current_section = root[section_name]
            continue

        # key=value
        if '=' in line:
            key, val = line.split('=', 1)
            key = key.strip()
            val = val.strip()

            parsed_val = parse_toml_value(val)
            current_section[key] = parsed_val

    return root

def dump_toml(data: Dict) -> str:
    """convert dict to TOML format"""
    result = ""

    # iterate through data
    for key, value in data.items():
        if isinstance(value, dict):
            # section header
            result += f"[{key}]\n"
            for sub_key, sub_val in value.items():
                if isinstance(sub_val, str):
                    result += f'{sub_key} = "{sub_val}"\n'
                elif isinstance(sub_val, list):
                    items = ', '.join(f'"{x}"' if isinstance(x, str) else str(x) for x in sub_val)
                    result += f'{sub_key} = [{items}]\n'
                else:
                    result += f'{sub_key} = {sub_val}\n'
            result += '\n'
        else:
            # top-level key=value
            if isinstance(value, str):
                result += f'{key} = "{value}"\n'
            elif isinstance(value, list):
                items = ', '.join(f'"{x}"' if isinstance(x, str) else str(x) for x in value)
                result += f'{key} = [{items}]\n'
            else:
                result += f'{key} = {value}\n'

    return result

def loadTOML_File(path: str) -> Dict:
    """load TOML from file"""
    with open(path, 'r', encoding='utf-8') as f:
        return load_toml(f.read())

def dump_toml_file(data: Dict, path: str):
    """write TOML to file"""
    with open(path, 'w', encoding='utf-8') as f:
        f.write(dump_toml(data))
