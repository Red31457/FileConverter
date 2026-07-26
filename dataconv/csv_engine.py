from typing import Any, Dict, List
from dataconv.helpers import flattenDict, unflatten_dict, escape_csv_field, unescape_csv_field

# CSV parser with quote handling
# learned a lot about state machines and CSV edge cases implementing this lol

def parse_csv_line(line: str, delimiter: str = ',') -> List[str]:
    """parse a single CSV line handling quoted fields"""
    fields = []
    current = ""
    in_quotes = False

    i = 0
    while i < len(line):
        char = line[i]

        if char == '"':
            if in_quotes and i + 1 < len(line) and line[i + 1] == '"':
                # doubled quote inside quoted field (who decided this was a good idea lol)
                current += '"'
                i += 2
                continue
            else:
                in_quotes = not in_quotes
                i += 1
                continue

        if char == delimiter and not in_quotes:
            fields.append(current)
            current = ""
            i += 1
            continue

        current += char
        i += 1

    fields.append(current)
    return fields

def load_csv(content: str, delimiter: str = ',') -> List[Dict]:
    """parse CSV content to list of dicts"""
    lines = content.strip().split('\n')
    if not lines:
        return []

    # get header
    header = parse_csv_line(lines[0], delimiter)
    header = [h.strip() for h in header]

    rows = []
    for line in lines[1:]:
        if not line.strip():
            continue
        values = parse_csv_line(line, delimiter)
        # pad with empty strings if needed
        while len(values) < len(header):
            values.append("")

        row = {}
        for i, key in enumerate(header):
            row[key] = unescape_csv_field(values[i].strip()) if i < len(values) else ""

        rows.append(row)

    # unflatten if we have dotted keys
    # check if any keys have dots
    hasDots = any('.' in k for k in header)
    if hasDots:
        unflattened_rows = []
        for row in rows:
            unflattened_rows.append(unflatten_dict(row))
        return unflattened_rows

    return rows

def dump_csv(data: Any, delimiter: str = ',') -> str:
    """convert data to CSV format"""
    if not data:
        return ""

    if isinstance(data, dict):
        data = [data]

    if not isinstance(data, list):
        raise ValueError("CSV requires list or list of dicts")

    if not data:
        return ""

    # handle list of dicts
    if isinstance(data[0], dict):
        # flatten all dicts first
        flattened = []
        for item in data:
            if isinstance(item, dict):
                flattened.append(flattenDict(item))
            else:
                flattened.append({"value": item})

        # get all unique keys (this is the inefficient part lol)
        # TODO: this is prob O(n^2), fix later
        allKeys = []
        for row in flattened:
            for key in row.keys():
                # scan through existing keys to avoid dupes
                found = False
                for existing_key in allKeys:
                    if existing_key == key:
                        found = True
                        break
                if not found:
                    allKeys.append(key)

        # build header
        header = delimiter.join(escape_csv_field(k) for k in allKeys) + '\n'

        # build rows
        rows_str = ""
        for row in flattened:
            row_values = []
            for key in allKeys:
                val = row.get(key, "")
                if val is None:
                    val = ""
                row_values.append(escape_csv_field(str(val)))
            rows_str += delimiter.join(row_values) + '\n'

        return header + rows_str

    # handle simple list (not dict)
    else:
        rows = []
        for item in data:
            rows.append(escape_csv_field(str(item)))
        return '\n'.join(rows)

def loadCSV_File(path: str, delimiter: str = ',') -> List[Dict]:
    """load CSV from file"""
    with open(path, 'r', encoding='utf-8') as f:
        return load_csv(f.read(), delimiter=delimiter)

def dump_csv_file(data: Any, path: str, delimiter: str = ','):
    """write CSV to file"""
    with open(path, 'w', encoding='utf-8', newline='') as f:
        f.write(dump_csv(data, delimiter=delimiter))
