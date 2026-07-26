import re
from typing import Any, Dict, List, Union

# mini-jq query engine
# cheap knockoff of jq lol but it works for basic stuff
# supports: .field, .field.nested, .[index], .[start:end], .[?filter], len()

def tokenize_query(query: str) -> List[str]:
    """split query into tokens"""
    tokens = []
    current = ""
    i = 0

    while i < len(query):
        char = query[i]

        # handle brackets (this tokenizer is kinda dumb but whatever)
        if char in '[]()':
            if current:
                tokens.append(current)
                current = ""
            tokens.append(char)
            i += 1
        # handle dots
        elif char == '.':
            if current:
                tokens.append(current)
                current = ""
            tokens.append('.')
            i += 1
        # handle ? for filters
        elif char == '?':
            if current:
                tokens.append(current)
                current = ""
            tokens.append('?')
            i += 1
        # handle operators in filters
        elif char in '=!<>':
            if current:
                tokens.append(current)
                current = ""
            # check for multi-char operators
            if i + 1 < len(query) and query[i + 1] in '=':
                tokens.append(query[i:i+2])
                i += 2
            else:
                tokens.append(char)
                i += 1
        # handle whitespace
        elif char in ' \t\n':
            if current:
                tokens.append(current)
                current = ""
            i += 1
        # handle quotes (for string literals in filters)
        elif char in '"\'':
            quote_char = char
            current += char
            i += 1
            while i < len(query) and query[i] != quote_char:
                current += query[i]
                i += 1
            if i < len(query):
                current += query[i]  # closing quote
                i += 1
        else:
            current += char
            i += 1

    if current:
        tokens.append(current)

    return tokens

def parse_filter(tokens: List[str], start: int) -> tuple:
    """parse a filter expression [?condition] and return (end_index, condition_dict)"""
    # tokens[start] should be '?'
    if start >= len(tokens) or tokens[start] != '?':
        raise ValueError("expected ?")

    i = start + 1
    field = None
    operator = None
    value = None

    # parse: field operator value
    if i < len(tokens):
        field = tokens[i]
        i += 1

    if i < len(tokens) and tokens[i] in ['==', '!=', '>', '<', '>=', '<=']:
        operator = tokens[i]
        i += 1

    if i < len(tokens):
        value = tokens[i]
        # strip quotes if present
        if (value.startswith('"') and value.endswith('"')) or \
           (value.startswith("'") and value.endswith("'")):
            value = value[1:-1]
        i += 1

    return i, {'field': field, 'operator': operator, 'value': value}

def evaluate_filter(item: Any, filter_spec: Dict) -> bool:
    """check if item passes filter condition"""
    field = filter_spec.get('field')
    operator = filter_spec.get('operator')
    expected = filter_spec.get('value')

    if not isinstance(item, dict):
        return False

    if field not in item:
        return False

    actual = item[field]

    # try to coerce value to match type
    if isinstance(actual, int) and expected.isdigit():
        expected = int(expected)
    elif isinstance(actual, float):
        try:
            expected = float(expected)
        except:
            pass

    # evaluate condition
    if operator == '==':
        return actual == expected
    elif operator == '!=':
        return actual != expected
    elif operator == '>':
        return actual > expected
    elif operator == '<':
        return actual < expected
    elif operator == '>=':
        return actual >= expected
    elif operator == '<=':
        return actual <= expected

    return False

def run_query(data: Any, query_str: str) -> Any:
    """evaluate a query against data"""
    query_str = query_str.strip()

    # handle empty query
    if not query_str or query_str == '.':
        return data

    # handle len() function
    if query_str.startswith('len(') and query_str.endswith(')'):
        inner_query = query_str[4:-1]
        result = run_query(data, inner_query)
        if isinstance(result, (list, dict, str)):
            return len(result)
        return 0

    tokens = tokenize_query(query_str)
    result = data
    i = 0

    while i < len(tokens):
        token = tokens[i]

        if token == '.':
            # next token should be a field name or [
            if i + 1 < len(tokens):
                i += 1
                next_token = tokens[i]

                if next_token == '[':
                    # array access
                    i += 1
                    # bracket should contain index/slice/filter
                    if i < len(tokens):
                        content = tokens[i]
                        i += 1

                        # check for filter
                        if tokens[i-2] == '[' and i < len(tokens) and tokens[i] == '?':
                            # its a filter
                            i, filter_spec = parse_filter(tokens, i)
                            if isinstance(result, list):
                                result = [item for item in result if evaluate_filter(item, filter_spec)]

                        # check for slice
                        elif ':' in content:
                            parts = content.split(':')
                            start = int(parts[0]) if parts[0] else 0
                            end = int(parts[1]) if parts[1] else None
                            if isinstance(result, (list, str)):
                                result = result[start:end]

                        # index access
                        else:
                            try:
                                idx = int(content)
                                if isinstance(result, (list, str)):
                                    result = result[idx]
                            except:
                                pass

                    # consume closing ]
                    if i < len(tokens) and tokens[i] == ']':
                        i += 1

                else:
                    # field access
                    if isinstance(result, dict):
                        result = result.get(next_token, None)
                    i += 1
            else:
                i += 1

        else:
            i += 1

    return result
