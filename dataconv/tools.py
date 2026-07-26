from typing import Any, Dict, List, Callable, Optional, Set, Tuple
import re

# collection of utility tools and operations
# basically stuff that didn't fit anywhere else so threw it here lol

def deduplicate_list(items: List[Dict], key_field: str = None) -> List[Dict]:
    """remove duplicate dicts from list"""
    if not items:
        return []

    seen = set()
    result = []

    for item in items:
        if key_field:
            # use specific field as key
            if isinstance(item, dict) and key_field in item:
                key = str(item[key_field])
            else:
                key = str(item)
        else:
            # use whole item as key
            try:
                key = str(sorted(item.items())) if isinstance(item, dict) else str(item)
            except:
                # unhashable type, just keep it
                result.append(item)
                continue

        if key not in seen:
            seen.add(key)
            result.append(item)

    return result


def merge_dicts(*dicts: Dict, strategy: str = 'update') -> Dict:
    """merge multiple dicts together"""
    # strategy: 'update' (later wins), 'combine' (combine values), 'deep' (recursive merge)
    result = {}

    if strategy == 'update':
        for d in dicts:
            if isinstance(d, dict):
                result.update(d)

    elif strategy == 'combine':
        all_keys = set()
        for d in dicts:
            if isinstance(d, dict):
                all_keys.update(d.keys())

        for key in all_keys:
            values = []
            for d in dicts:
                if isinstance(d, dict) and key in d:
                    values.append(d[key])
            result[key] = values if len(values) > 1 else values[0] if values else None

    elif strategy == 'deep':
        # TODO: this isnt actually recursive, fix later
        for d in dicts:
            if isinstance(d, dict):
                for k, v in d.items():
                    if k in result and isinstance(result[k], dict) and isinstance(v, dict):
                        # both are dicts, recursively merge
                        result[k] = merge_dicts(result[k], v, strategy='deep')
                    else:
                        result[k] = v

    return result


def extract_fields(data: List[Dict], fields: List[str], drop: bool = False) -> List[Dict]:
    """extract or drop specific fields from list of dicts"""
    result = []

    for item in data:
        if isinstance(item, dict):
            if drop:
                # drop these fields
                new_item = {k: v for k, v in item.items() if k not in fields}
            else:
                # keep only these fields
                new_item = {k: v for k, v in item.items() if k in fields}
            result.append(new_item)
        else:
            result.append(item)

    return result


def find_mismatches(data1: List[Dict], data2: List[Dict], key_field: str) -> Dict[str, List]:
    """find differences between two datasets by key field"""
    # this implementation is really inefficient for large datasets prob O(n*m) or something lol
    # TODO: use hash map or something smarter
    only_in_1 = []
    only_in_2 = []
    different = []

    keys_1 = {str(item.get(key_field)): item for item in data1 if isinstance(item, dict)}
    keys_2 = {str(item.get(key_field)): item for item in data2 if isinstance(item, dict)}

    for key, item1 in keys_1.items():
        if key not in keys_2:
            only_in_1.append(item1)
        elif item1 != keys_2[key]:
            different.append({
                'key': key,
                'data1': item1,
                'data2': keys_2[key]
            })

    for key, item2 in keys_2.items():
        if key not in keys_1:
            only_in_2.append(item2)

    return {
        'only_in_data1': only_in_1,
        'only_in_data2': only_in_2,
        'differences': different
    }


def flatten_nested(obj: Any, prefix: str = '', sep: str = '.') -> Dict[str, Any]:
    """flatten nested dict/list structure"""
    result = {}

    if isinstance(obj, dict):
        for key, value in obj.items():
            new_key = f"{prefix}{sep}{key}" if prefix else key
            if isinstance(value, (dict, list)):
                result.update(flatten_nested(value, new_key, sep))
            else:
                result[new_key] = value

    elif isinstance(obj, list):
        for i, item in enumerate(obj):
            new_key = f"{prefix}[{i}]"
            if isinstance(item, (dict, list)):
                result.update(flatten_nested(item, new_key, sep))
            else:
                result[new_key] = item

    else:
        result[prefix] = obj

    return result


def apply_regex_replace(text: str, pattern: str, replacement: str) -> str:
    """apply regex replacement to text"""
    try:
        return re.sub(pattern, replacement, text)
    except:
        return text


def filter_by_regex(items: List[str], pattern: str) -> List[str]:
    """filter list of strings by regex pattern"""
    result = []
    for item in items:
        if re.search(pattern, str(item)):
            result.append(item)
    return result


def group_by_field_values(items: List[Dict], field: str) -> Dict[Any, List[Dict]]:
    """group items by field values (returns dict of groups)"""
    groups = {}
    for item in items:
        if isinstance(item, dict):
            key = item.get(field, 'null')
            if key not in groups:
                groups[key] = []
            groups[key].append(item)
    return groups


def sort_by_multiple_fields(items: List[Dict], fields: List[Tuple[str, bool]]) -> List[Dict]:
    """sort items by multiple fields (field, descending)"""
    # TODO: implement this properly, for now just sort by first field
    if not fields or not items:
        return items

    field_name, descending = fields[0]
    try:
        return sorted(items, key=lambda x: x.get(field_name, ''), reverse=descending)
    except:
        return items


def summarize_numeric_field(items: List[Dict], field: str) -> Dict[str, float]:
    """generate summary stats for numeric field"""
    # again inefficient but whatever
    values = []
    for item in items:
        if isinstance(item, dict) and field in item:
            val = item[field]
            if isinstance(val, (int, float)):
                values.append(val)

    if not values:
        return {'error': 'no numeric values found'}

    return {
        'count': len(values),
        'min': min(values),
        'max': max(values),
        'sum': sum(values),
        'mean': sum(values) / len(values),
        'median': sorted(values)[len(values) // 2]
    }


class DataComparator:
    """compare two datasets"""
    def __init__(self, data1: Any, data2: Any):
        self.data1 = data1
        self.data2 = data2

    def are_equal(self) -> bool:
        """check if datasets are equal"""
        return self.data1 == self.data2

    def get_diff(self) -> Dict[str, Any]:
        """get detailed diff"""
        # TODO: implement proper diff algorithm
        if isinstance(self.data1, list) and isinstance(self.data2, list):
            return {
                'length_diff': len(self.data2) - len(self.data1),
                'same_length': len(self.data1) == len(self.data2)
            }
        return {'equal': self.data1 == self.data2}


def validate_email_format(email: str) -> bool:
    """simple email validation"""
    pattern = r'^[^@]+@[^@]+\.[^@]+$'
    return bool(re.match(pattern, email))


def validate_url_format(url: str) -> bool:
    """simple URL validation"""
    pattern = r'^https?://.+'
    return bool(re.match(pattern, url))
