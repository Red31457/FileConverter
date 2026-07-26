import re
from typing import Any, Dict, List, Tuple
from dataconv.helpers import coerce_scalar

# hand-rolled mini YAML parser
# pain to implement ngl but got it working eventually
# supports basic maps, lists, and scalar coercion (not all yaml features tho)

def load_yaml(content: str) -> Any:
    """parse YAML-like content to python object"""
    lines = content.split('\n')

    # remove comments and empty lines but track structure
    processed = []
    for line in lines:
        # remove end-of-line comments (after #)
        # note: this is pretty dumb bc it will remove # inside strings too
        # but it works for most normal cases which is good enough
        if '#' in line:
            part = line.split('#')[0]
        else:
            part = line

        processed.append(part)

    # parse with indentation tracking
    root = {}
    stack = [(0, root)]  # (indent_level, container)

    for line in processed:
        if not line.strip():
            continue

        # calculate indent
        indent = len(line) - len(line.lstrip())
        content_line = line.strip()

        # pop stack if indent decreased
        while len(stack) > 1 and stack[-1][0] >= indent:
            stack.pop()

        parent_indent, parent = stack[-1]

        # handle list item
        if content_line.startswith('- '):
            item_content = content_line[2:].strip()

            # make sure parent is a list
            if 'items' not in parent:
                parent['items'] = []

            if ':' in item_content:
                # its a map inside a list
                key, val = item_content.split(':', 1)
                item_dict = {key.strip(): coerce_scalar(val.strip())}
                parent['items'].append(item_dict)
            else:
                # simple value
                parent['items'].append(coerce_scalar(item_content))

        # handle key-value pairs
        elif ':' in content_line:
            key, val = content_line.split(':', 1)
            key = key.strip()
            val = val.strip()

            # if val is empty, next line(s) might be nested
            if not val:
                # create nested dict
                new_dict = {}
                parent[key] = new_dict
                stack.append((indent, new_dict))
            else:
                # simple value
                parent[key] = coerce_scalar(val)

        else:
            # scalar value without key?
            parent['value'] = coerce_scalar(content_line)

    return root

def dump_yaml(data: Any, indent_level: int = 0) -> str:
    """convert python object to YAML-like format"""
    indent_str = '  ' * indent_level
    result = ""

    if isinstance(data, dict):
        for key, value in data.items():
            if isinstance(value, dict):
                result += f"{indent_str}{key}:\n"
                result += dump_yaml(value, indent_level + 1)
            elif isinstance(value, list):
                result += f"{indent_str}{key}:\n"
                for item in value:
                    if isinstance(item, dict):
                        result += f"{indent_str}  - \n"
                        for k, v in item.items():
                            result += f"{indent_str}      {k}: {v}\n"
                    else:
                        result += f"{indent_str}  - {item}\n"
            else:
                result += f"{indent_str}{key}: {value}\n"

    elif isinstance(data, list):
        for item in data:
            if isinstance(item, dict):
                result += f"{indent_str}- \n"
                for k, v in item.items():
                    result += f"{indent_str}  {k}: {v}\n"
            else:
                result += f"{indent_str}- {item}\n"

    else:
        result = f"{indent_str}{data}\n"

    return result

def loadYAML_File(path: str) -> Any:
    """load YAML from file"""
    with open(path, 'r', encoding='utf-8') as f:
        return load_yaml(f.read())

def dump_yaml_file(data: Any, path: str):
    """write YAML to file"""
    with open(path, 'w', encoding='utf-8') as f:
        f.write(dump_yaml(data))


# ============= OLD REGEX-BASED ATTEMPT (ABANDONED) =============
# RIP this implementation. spent like 2 hours on pure regex matching before realizing
# it was never gonna handle nested stuff. learning moment i guess. keeping it for posterity

# def load_yaml_regex_version(content):
#     """old regex-based yaml parser - doesnt handle nesting well"""
#     lines = content.split('\n')
#     root = {}
#     current_section = root
#
#     kv_pattern = re.compile(r'^\s*([a-zA-Z_][a-zA-Z0-9_]*)\s*:\s*(.*)')
#     list_pattern = re.compile(r'^\s*-\s+(.*)')
#
#     for line in lines:
#         if not line.strip() or line.strip().startswith('#'):
#             continue
#
#         kv_match = kv_pattern.match(line)
#         if kv_match:
#             key = kv_match.group(1)
#             val = kv_match.group(2).strip()
#             if val:
#                 current_section[key] = coerce_scalar(val)
#             else:
#                 current_section[key] = {}
#                 current_section = current_section[key]
#
#         list_match = list_pattern.match(line)
#         if list_match:
#             item = list_match.group(1)
#             if 'items' not in current_section:
#                 current_section['items'] = []
#             current_section['items'].append(coerce_scalar(item))
#
#     return root
