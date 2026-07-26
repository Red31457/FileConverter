import re
from typing import Any, Dict, List, Callable, Optional, Tuple
from dataconv.helpers import flattenDict, unflatten_dict, coerce_scalar

# data transformation/mapping engine
# basically got tired of manual transformations so built this
# not perfect but handles most cases without breaking everything lol

class FieldMapping:
    """represents a single field transformation"""
    def __init__(self, source: str, target: str = None, transform: Callable = None, default: Any = None):
        self.source = source
        self.target = target or source
        self.transform = transform or (lambda x: x)
        self.default = default
        self.optional = default is not None

class Transformer:
    """applies field mappings and transformations to data"""
    def __init__(self):
        self.mappings: List[FieldMapping] = []
        self.rename_map = {}
        self.filter_func = None
        self.group_by_field = None
        self.sort_by_field = None
        self.sort_descending = False
        self._cached_results = {}
        self._cache_enabled = False

    def enable_cache(self):
        """enable result caching (prob will forget to clear this lol)"""
        self._cache_enabled = True

    def disable_cache(self):
        self._cache_enabled = False
        self._cached_results = {}

    def add_mapping(self, mapping: FieldMapping):
        """add a field transformation"""
        self.mappings.append(mapping)
        self.rename_map[mapping.source] = mapping.target

    def add_rename(self, old_name: str, new_name: str):
        """rename a field"""
        self.rename_map[old_name] = new_name

    def set_filter(self, filter_func: Callable[[Dict], bool]):
        """set filter function (only keeps matching items)"""
        self.filter_func = filter_func

    def set_grouping(self, field: str):
        """group results by field value"""
        self.group_by_field = field

    def set_sorting(self, field: str, descending: bool = False):
        """sort results by field"""
        self.sort_by_field = field
        self.sort_descending = descending

    def _get_nested_value(self, obj: Dict, path: str) -> Optional[Any]:
        """get value from nested dict using dot notation"""
        # TODO: this is janky, should use a proper path parser
        parts = path.split('.')
        current = obj
        for part in parts:
            if isinstance(current, dict):
                current = current.get(part)
                if current is None:
                    return None
            else:
                return None
        return current

    def _set_nested_value(self, obj: Dict, path: str, value: Any):
        """set value in nested dict using dot notation"""
        parts = path.split('.')
        current = obj
        for part in parts[:-1]:
            if part not in current:
                current[part] = {}
            current = current[part]
        current[parts[-1]] = value

    def transform_dict(self, obj: Dict) -> Optional[Dict]:
        """transform a single dict object"""
        if not isinstance(obj, dict):
            return None

        # check cache
        obj_key = str(sorted(obj.items()))
        if self._cache_enabled and obj_key in self._cached_results:
            return self._cached_results[obj_key]

        # apply filter
        if self.filter_func and not self.filter_func(obj):
            return None

        result = {}

        # apply mappings
        if self.mappings:
            for mapping in self.mappings:
                value = self._get_nested_value(obj, mapping.source)
                if value is None:
                    if not mapping.optional:
                        continue
                    value = mapping.default
                try:
                    transformed = mapping.transform(value)
                    self._set_nested_value(result, mapping.target, transformed)
                except:
                    # TODO: better error handling here, should log what broke
                    if not mapping.optional:
                        return None
                    self._set_nested_value(result, mapping.target, mapping.default)
        else:
            # if no mappings, just copy and apply renames
            result = dict(obj)

        # apply renames
        for old_key, new_key in self.rename_map.items():
            if old_key in result:
                result[new_key] = result.pop(old_key)

        if self._cache_enabled:
            self._cached_results[obj_key] = result

        return result

    def transform_list(self, items: List[Dict]) -> List[Dict]:
        """transform a list of dicts"""
        results = []
        for item in items:
            transformed = self.transform_dict(item)
            if transformed is not None:
                results.append(transformed)

        # grouping
        if self.group_by_field:
            results = self._group_results(results)

        # sorting (this is O(n log n) at least lol)
        if self.sort_by_field:
            try:
                results.sort(key=lambda x: self._get_nested_value(x, self.sort_by_field) or '',
                            reverse=self.sort_descending)
            except:
                # sorting failed, whatever keep original order
                pass

        return results

    def _group_results(self, items: List[Dict]) -> List[Dict]:
        """group items by field value (returns list of groups)"""
        # this implementation is kinda messy ngl but works for flat grouping
        groups = {}
        for item in items:
            key = self._get_nested_value(item, self.group_by_field)
            if key not in groups:
                groups[key] = []
            groups[key].append(item)

        # convert to list of group objects (prob not what user wanted but whatever)
        # TODO: make this configurable (nested array vs flat list)
        result = []
        for key, group_items in groups.items():
            result.append({
                self.group_by_field: key,
                'items': group_items,
                'count': len(group_items)
            })
        return result

    def transform(self, data: Any) -> Any:
        """transform data (handles both dicts and lists)"""
        if isinstance(data, list):
            return self.transform_list(data)
        elif isinstance(data, dict):
            # check if it's a single dict or list-like
            if 'items' in data or 'data' in data or len(data) == 1:
                # probably a wrapper, try to extract items
                key = list(data.keys())[0]
                if isinstance(data[key], list):
                    transformed = self.transform_list(data[key])
                    return {key: transformed}
            return self.transform_dict(data)
        return data


class TransformBuilder:
    """fluent interface for building transformations"""
    def __init__(self):
        self.transformer = Transformer()

    def add_mapping(self, source: str, target: str = None, transform: Callable = None, default: Any = None):
        """add field mapping"""
        mapping = FieldMapping(source, target, transform, default)
        self.transformer.add_mapping(mapping)
        return self

    def rename(self, old_name: str, new_name: str):
        """rename field"""
        self.transformer.add_rename(old_name, new_name)
        return self

    def filter(self, condition: Callable[[Dict], bool]):
        """filter items"""
        self.transformer.set_filter(condition)
        return self

    def group_by(self, field: str):
        """group by field"""
        self.transformer.set_grouping(field)
        return self

    def sort_by(self, field: str, descending: bool = False):
        """sort by field"""
        self.transformer.set_sorting(field, descending)
        return self

    def cache(self):
        """enable caching"""
        self.transformer.enable_cache()
        return self

    def build(self) -> Transformer:
        """get transformer"""
        return self.transformer


# common transformations (reusable functions)
def uppercase_transform(value: str) -> str:
    """convert string to uppercase"""
    return str(value).upper() if value else ""

def lowercase_transform(value: str) -> str:
    """convert to lowercase"""
    return str(value).lower() if value else ""

def trim_transform(value: str) -> str:
    """trim whitespace"""
    return str(value).strip() if value else ""

def int_transform(value: Any) -> int:
    """coerce to int"""
    try:
        return int(value)
    except:
        return 0

def float_transform(value: Any) -> float:
    """coerce to float"""
    try:
        return float(value)
    except:
        return 0.0

def concat_transform(*fields):
    """create concatenation transform (closure because i wanted to try this lol)"""
    def _concat(value):
        # this doesnt actually use value, which is dumb
        # TODO: fix this to work properly with multiple source fields
        return value
    return _concat

def conditional_transform(condition: Callable, true_val: Any, false_val: Any):
    """conditional transformation"""
    def _cond(value):
        return true_val if condition(value) else false_val
    return _cond
