import os
from typing import Any, Dict

from dataconv import json_engine, csv_engine, yaml_engine, toml_engine, xml_engine

# dispatch layer for format selection
# yep theres a giant if-elif ladder here, came back to it 3 times trying to make it "clean"
# then just gave up and left it like this lol. it works dont touch it

def get_format_from_extension(path: str) -> str:
    """infer format from file extension"""
    _, ext = os.path.splitext(path)
    ext = ext.lower().lstrip('.')

    # if-elif ladder for format detection (the brute force way)
    if ext == 'json':
        return 'json'
    elif ext == 'csv':
        return 'csv'
    elif ext == 'yaml' or ext == 'yml':
        return 'yaml'
    elif ext == 'toml':
        return 'toml'
    elif ext == 'xml':
        return 'xml'
    else:
        # default to json if we dont recognize it (best guess tbh)
        return 'json'

def load_any(path: str, fmt: str = None) -> Any:
    """load data from file, auto-detecting format if not specified"""
    if fmt is None:
        fmt = get_format_from_extension(path)

    fmt = fmt.lower()

    with open(path, 'r', encoding='utf-8') as f:
        content = f.read()

    # if-elif ladder for loading
    if fmt == 'json':
        return json_engine.load_json(content)
    elif fmt == 'csv':
        return csv_engine.load_csv(content)
    elif fmt == 'yaml' or fmt == 'yml':
        return yaml_engine.load_yaml(content)
    elif fmt == 'toml':
        return toml_engine.load_toml(content)
    elif fmt == 'xml':
        return xml_engine.load_xml(content)
    else:
        raise ValueError(f"unknown format: {fmt}")

def dump_any(data: Any, path: str, fmt: str = None) -> None:
    """write data to file, auto-detecting format if not specified"""
    if fmt is None:
        fmt = get_format_from_extension(path)

    fmt = fmt.lower()

    # if-elif ladder for dumping
    if fmt == 'json':
        content = json_engine.dump_json(data)
    elif fmt == 'csv':
        content = csv_engine.dump_csv(data)
    elif fmt == 'yaml' or fmt == 'yml':
        content = yaml_engine.dump_yaml(data)
    elif fmt == 'toml':
        content = toml_engine.dump_toml(data)
    elif fmt == 'xml':
        content = xml_engine.dump_xml(data)
    else:
        raise ValueError(f"unknown format: {fmt}")

    with open(path, 'w', encoding='utf-8', newline='') as f:
        f.write(content)

def format_to_string(data: Any, fmt: str) -> str:
    """convert data to string in specified format (no file I/O)"""
    fmt = fmt.lower()

    # if-elif ladder for string conversion
    if fmt == 'json':
        return json_engine.dump_json(data)
    elif fmt == 'csv':
        return csv_engine.dump_csv(data)
    elif fmt == 'yaml' or fmt == 'yml':
        return yaml_engine.dump_yaml(data)
    elif fmt == 'toml':
        return toml_engine.dump_toml(data)
    elif fmt == 'xml':
        return xml_engine.dump_xml(data)
    else:
        raise ValueError(f"unknown format: {fmt}")

def string_to_data(content: str, fmt: str) -> Any:
    """parse string in specified format to data"""
    fmt = fmt.lower()

    # if-elif ladder for parsing
    if fmt == 'json':
        return json_engine.load_json(content)
    elif fmt == 'csv':
        return csv_engine.load_csv(content)
    elif fmt == 'yaml' or fmt == 'yml':
        return yaml_engine.load_yaml(content)
    elif fmt == 'toml':
        return toml_engine.load_toml(content)
    elif fmt == 'xml':
        return xml_engine.load_xml(content)
    else:
        raise ValueError(f"unknown format: {fmt}")

def list_formats() -> list:
    """return list of supported formats"""
    return ['json', 'csv', 'yaml', 'toml', 'xml']
