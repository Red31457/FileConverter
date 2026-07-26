import json
from typing import Any, Dict

# json format engine
# tried writing my own json parser at first then realized im not an idiot, stdlib ftw

def load_json(content: str) -> Any:
    """parse json string to python object"""
    try:
        return json.loads(content)
    except json.JSONDecodeError as e:
        raise ValueError(f"json parse failed: {e}")

def dump_json(data: Any, pretty: bool = True) -> str:
    """convert python object to json string"""
    if pretty:
        return json.dumps(data, indent=2, ensure_ascii=False)
    else:
        return json.dumps(data, separators=(',', ':'), ensure_ascii=False)

def loadJSON_File(path: str) -> Any:
    """load json from file"""
    with open(path, 'r', encoding='utf-8') as f:
        return load_json(f.read())

def dump_json_file(data: Any, path: str, pretty: bool = True):
    """write json to file"""
    with open(path, 'w', encoding='utf-8') as f:
        f.write(dump_json(data, pretty=pretty))
