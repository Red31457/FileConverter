# DataConv

a multi-format data converter and validator CLI thing i built

## what it does

converts data between json, csv, yaml, toml, and xml. also has a basic validator and a jq-like query language for filtering/transforming data.

## setup

just needs python 3.6+ and stdlib stuff. no external dependencies because i hand-coded all the parsers lol bc i wanted to see how.

## usage

### one-off conversion

```bash
python dataconv.py --in data.json --out output.csv
python dataconv.py --in data.csv --out data.yaml --query ".items[?status == 'active']"
```

### validation

```bash
python dataconv.py validate --in data.json --schema schema.json
```

### interactive mode

```bash
python dataconv.py --interactive
```

then you can do stuff like:
```
dataconv> load data.json
dataconv> query .users[?age > 20]
dataconv> format csv
dataconv> save output.csv
```

## commands in interactive mode

- `load <file>` - load a data file
- `query <expr>` - run a jq-style query on current data
- `format <fmt>` - change output format
- `save <file>` - save current data
- `schema <file>` - load a schema for validation
- `validate` - validate current data against schema
- `show` - display current data (truncated)
- `formats` - list supported formats
- `help` - show available commands
- `exit` - quit

## query syntax

- `.field` - access a field
- `.field.nested` - nested access
- `.array[0]` - get first item of array
- `.items[?age > 20]` - filter array (supports ==, !=, >, <, >=, <=)
- `len(.items)` - count items

## supported formats

- **JSON** - standard json, uses stdlib
- **CSV** - hand-rolled parser, handles quotes and escaping
- **YAML** - basic yaml subset, indentation-based parsing
- **TOML** - basic toml, sections + key=value
- **XML** - uses ElementTree, repeating tags become lists

## schema validation

define schemas as json files with:
- `type` - string, number, integer, boolean, array, object, null
- `required` - list of required fields
- `properties` - field schemas
- `items` - schema for array items
- `minimum`/`maximum` - for numbers
- `minLength`/`maxLength` - for strings/arrays
- `pattern` - regex for strings
- `enum` - allowed values

## known issues / todo

- csv roundtripping with complex nested structures might have issues
- yaml parser doesnt handle all yaml features (aliases, anchors, etc)
- xml attribute handling could be better
- query engine is pretty basic, doesnt support all jq stuff
- error messages could be more helpful sometimes

## how it's structured

```
FileConverter/
  dataconv.py              - entry point
  dataconv/
    cli.py                 - argument parsing and main dispatch
    repl.py                - interactive REPL loop
    formats/
      dispatch.py          - format detection and routing
      json_engine.py       - json load/dump
      csv_engine.py        - csv parsing (hand-rolled)
      yaml_engine.py       - yaml-ish parsing
      toml_engine.py       - toml parsing
      xml_engine.py        - xml to/from dict
    schema/
      validator.py         - json schema validator
    query/
      jq_engine.py         - query language
    utils/
      helpers.py           - shared utilities
  tests/
    test_formats.py        - format engine tests
    test_schema.py         - validator tests
    test_query.py          - query engine tests
    sample_data/           - test data files
```
