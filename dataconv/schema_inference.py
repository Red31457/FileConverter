import re
from typing import Any, Dict, List, Set, Optional, Tuple
from dataconv.validator import get_type_name

# schema inference engine
# tries to figure out what schema would validate your data
# accuracy prob like 70% but whatever, better than nothing lol

class TypeSample:
    """collects samples and stats for a field"""
    def __init__(self, field_name: str):
        self.field_name = field_name
        self.types: Set[str] = set()
        self.samples: List[Any] = []
        self.min_value = None
        self.max_value = None
        self.min_length = None
        self.max_length = None
        self.patterns: Set[str] = set()
        self.null_count = 0
        self.total_count = 0

    def add_sample(self, value: Any):
        """add a value sample"""
        self.total_count += 1

        if value is None:
            self.null_count += 1
            return

        type_name = get_type_name(value)
        self.types.add(type_name)

        if len(self.samples) < 10:  # keep first 10 samples for patterns
            self.samples.append(value)

        # update min/max for numbers
        if isinstance(value, (int, float)):
            if self.min_value is None or value < self.min_value:
                self.min_value = value
            if self.max_value is None or value > self.max_value:
                self.max_value = value

        # track length for strings/arrays
        if isinstance(value, (str, list)):
            length = len(value)
            if self.min_length is None or length < self.min_length:
                self.min_length = length
            if self.max_length is None or length > self.max_length:
                self.max_length = length

        # detect patterns in strings
        if isinstance(value, str):
            if re.match(r'^\d+$', value):
                self.patterns.add('digits_only')
            if re.match(r'^[a-z]+@[a-z.]+$', value):
                self.patterns.add('email_like')
            if re.match(r'^\d{4}-\d{2}-\d{2}', value):
                self.patterns.add('date_like')
            if re.match(r'^[A-Za-z0-9_-]+$', value):
                self.patterns.add('alphanumeric')

    def infer_schema(self) -> Dict[str, Any]:
        """generate schema object for this field"""
        schema = {}

        # determine primary type
        if not self.types:
            schema['type'] = 'null'
        elif len(self.types) == 1:
            schema['type'] = list(self.types)[0]
        else:
            # multiple types, use first one with warning
            schema['type'] = sorted(self.types)[0]
            schema['_note'] = f'multiple types detected: {self.types}'

        # mark as required if no nulls
        if self.null_count == 0 and self.total_count > 0:
            # this will be handled at object level
            pass

        # add constraints
        if self.min_value is not None and self.max_value is not None:
            schema['minimum'] = self.min_value
            schema['maximum'] = self.max_value

        if self.min_length is not None and self.max_length is not None:
            if self.min_length == self.max_length:
                schema['minLength'] = self.min_length
            else:
                schema['minLength'] = self.min_length
                schema['maxLength'] = self.max_length

        # add pattern if detected
        if 'email_like' in self.patterns:
            schema['pattern'] = '^[^@]+@[^@]+\\.[^@]+$'
        elif 'date_like' in self.patterns:
            schema['pattern'] = '^\\d{4}-\\d{2}-\\d{2}'
        elif 'digits_only' in self.patterns:
            schema['pattern'] = '^\\d+$'

        return schema


class SchemaInference:
    """infers JSON schema from data"""
    def __init__(self, sample_size: int = 100):
        self.sample_size = sample_size
        self.field_samples: Dict[str, TypeSample] = {}
        self.required_fields: Set[str] = set()
        self.all_fields: Set[str] = set()

    def analyze_dict(self, obj: Dict, required_fields: Set[str] = None):
        """analyze a single dict object"""
        if required_fields is None:
            required_fields = set()

        for key, value in obj.items():
            self.all_fields.add(key)
            if key not in required_fields:
                required_fields.add(key)

            if key not in self.field_samples:
                self.field_samples[key] = TypeSample(key)

            self.field_samples[key].add_sample(value)

        # track which fields are in all objects
        for field in self.field_samples.keys():
            if field not in obj:
                if field in self.required_fields:
                    self.required_fields.remove(field)
            else:
                if field not in self.required_fields:
                    self.required_fields.add(field)

    def analyze_data(self, data: Any):
        """analyze data and collect statistics"""
        if isinstance(data, list):
            # sample from list if too large
            items_to_sample = data[:self.sample_size]
            for item in items_to_sample:
                if isinstance(item, dict):
                    self.analyze_dict(item)
        elif isinstance(data, dict):
            # for dict with 'items' or 'data' key, analyze that
            if 'items' in data and isinstance(data['items'], list):
                self.analyze_data(data['items'])
            elif 'data' in data and isinstance(data['data'], list):
                self.analyze_data(data['data'])
            else:
                self.analyze_dict(data)

    def infer(self) -> Dict[str, Any]:
        """generate inferred schema (might be incomplete lol)"""
        schema = {
            'type': 'object',
            'properties': {},
            'required': list(self.required_fields)
        }

        for field_name, sample in self.field_samples.items():
            schema['properties'][field_name] = sample.infer_schema()

        # remove _note fields for cleaner output
        # TODO: actually keep notes as metadata separate from schema
        for field in schema['properties'].values():
            if '_note' in field:
                del field['_note']

        return schema


def quick_infer(data: Any, sample_size: int = 100) -> Dict[str, Any]:
    """quickly infer schema from data"""
    inference = SchemaInference(sample_size)
    inference.analyze_data(data)
    return inference.infer()


def compare_schemas(schema1: Dict, schema2: Dict) -> Dict[str, Any]:
    """compare two schemas and return differences"""
    # eh this is prob incomplete but got the basics working
    diffs = {
        'different_types': [],
        'missing_in_schema1': [],
        'missing_in_schema2': [],
        'constraint_changes': []
    }

    props1 = schema1.get('properties', {})
    props2 = schema2.get('properties', {})

    for key in props1.keys():
        if key not in props2:
            diffs['missing_in_schema2'].append(key)
        elif props1[key].get('type') != props2[key].get('type'):
            diffs['different_types'].append(key)

    for key in props2.keys():
        if key not in props1:
            diffs['missing_in_schema1'].append(key)

    return diffs
