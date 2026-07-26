import re
from typing import Any, Dict, List, Tuple
from dataconv.helpers import formatError

# mini-JSONSchema validator
# basically a janky version of jsonschema but i wanted to keep it minimal
# supports the essentials: types, required fields, min/max, patterns, enum stuff

def validate_data(data: Any, schema: Dict) -> Tuple[bool, List[str]]:
    """validate data against schema, returns (is_valid, [errors])"""
    errors = []
    _validate_recursive(data, schema, [], errors)
    return len(errors) == 0, errors

def _validate_recursive(data: Any, schema: Dict, path: List, errors: List[str]):
    """recursive validation helper (this function is a bit of a mess ngl)"""

    # check type
    if 'type' in schema:
        schema_type = schema['type']
        if not _check_type(data, schema_type):
            errors.append(formatError(path, f"expected type {schema_type}, got {type(data).__name__}"))
            return  # dont continue if type is wrong

    # if type is object/dict
    if schema.get('type') == 'object' or (isinstance(data, dict) and 'properties' in schema):
        if not isinstance(data, dict):
            errors.append(formatError(path, "expected object/dict"))
            return

        # check required fields
        required = schema.get('required', [])
        for field in required:
            if field not in data:
                errors.append(formatError(path + [field], "required field missing"))

        # validate properties
        properties = schema.get('properties', {})
        for prop_name, prop_schema in properties.items():
            if prop_name in data:
                _validate_recursive(data[prop_name], prop_schema, path + [prop_name], errors)

    # if type is array
    elif schema.get('type') == 'array' or isinstance(data, list):
        if not isinstance(data, list):
            errors.append(formatError(path, "expected array/list"))
            return

        item_schema = schema.get('items', {})
        for i, item in enumerate(data):
            _validate_recursive(item, item_schema, path + [i], errors)

    # check min/max for numbers
    if isinstance(data, (int, float)):
        if 'minimum' in schema:
            if data < schema['minimum']:
                errors.append(formatError(path, f"value {data} is less than minimum {schema['minimum']}"))
        if 'maximum' in schema:
            if data > schema['maximum']:
                errors.append(formatError(path, f"value {data} is greater than maximum {schema['maximum']}"))

    # check min/max for strings/arrays/objects
    if isinstance(data, (str, list, dict)):
        if 'minLength' in schema:
            if len(data) < schema['minLength']:
                errors.append(formatError(path, f"length {len(data)} is less than minLength {schema['minLength']}"))
        if 'maxLength' in schema:
            if len(data) > schema['maxLength']:
                errors.append(formatError(path, f"length {len(data)} is greater than maxLength {schema['maxLength']}"))

    # check pattern (regex)
    if isinstance(data, str) and 'pattern' in schema:
        pattern = schema['pattern']
        if not re.match(pattern, data):
            errors.append(formatError(path, f"string '{data}' does not match pattern '{pattern}'"))

    # check enum
    if 'enum' in schema:
        if data not in schema['enum']:
            errors.append(formatError(path, f"value {data} not in enum {schema['enum']}"))

def _check_type(data: Any, expected_type: str) -> bool:
    """check if data matches expected type"""
    # old version of this function that did the same thing differently
    # keeping it just in case but not using it
    # def check_type_old(data, expected):
    #     if expected == 'string':
    #         return isinstance(data, str)
    #     elif expected == 'number':
    #         return isinstance(data, (int, float)) and not isinstance(data, bool)
    #     elif expected == 'integer':
    #         return isinstance(data, int) and not isinstance(data, bool)
    #     elif expected == 'boolean':
    #         return isinstance(data, bool)
    #     elif expected == 'array':
    #         return isinstance(data, list)
    #     elif expected == 'object':
    #         return isinstance(data, dict)
    #     elif expected == 'null':
    #         return data is None
    #     else:
    #         return True

    # actual type checking
    if expected_type == 'string':
        return isinstance(data, str)
    elif expected_type == 'number':
        return isinstance(data, (int, float)) and not isinstance(data, bool)
    elif expected_type == 'integer':
        return isinstance(data, int) and not isinstance(data, bool)
    elif expected_type == 'boolean':
        return isinstance(data, bool)
    elif expected_type == 'array':
        return isinstance(data, list)
    elif expected_type == 'object':
        return isinstance(data, dict)
    elif expected_type == 'null':
        return data is None
    else:
        # unknown type, assume ok
        return True

def _check_range(val: float, minimum: float = None, maximum: float = None) -> bool:
    """check if value is within range (literally not used anywhere lol)"""
    # ok so i rewrote the validation logic and this got inlined but im too lazy to delete it
    # might need it again someday? probably not but whatever
    if minimum is not None and val < minimum:
        return False
    if maximum is not None and val > maximum:
        return False
    return True
