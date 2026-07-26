# DataConv Testing Examples

Here are some practical examples using the sample files included. Try these out!

## Format Conversions

### JSON to CSV
```bash
python dataconv.py convert --in example_people.json --out people.csv --in-format json --out-format csv
```
This flattens the nested JSON into CSV format. Check how arrays are handled!

### YAML to JSON
```bash
python dataconv.py convert --in example_config.yaml --out config.json --in-format yaml --out-format json
```

### TOML to YAML
```bash
python dataconv.py convert --in example_settings.toml --out settings.yaml --in-format toml --out-format yaml
```

### XML to JSON
```bash
python dataconv.py convert --in example_inventory.xml --out inventory.json --in-format xml --out-format json
```

## Query Examples

### Get top-level field
```bash
python dataconv.py convert --in example_people.json --out metadata.json --query '.metadata'
```

### Get array and filter
```bash
python dataconv.py convert --in example_people.json --out active_only.json --query '.people' | out-file active_only.json
```

### Count items
```bash
python dataconv.py convert --in example_people.json --out count.txt --query 'len(.people)'
```

### Array slicing
```bash
python dataconv.py convert --in example_people.json --out first_two.json --query '.[0:2]'
```

## Validation

### Validate against schema
```bash
python dataconv.py validate --in example_people.json --schema people_schema.json
```

This should pass! Try editing example_people.json to break it (e.g., remove required fields, make age too high, invalid email format) and see the validation errors.

## Interactive Mode

```bash
python dataconv.py --interactive
```

Then try:
```
dataconv> load example_people.json
dataconv> show
dataconv> query .people[?active == true]
dataconv> format csv
dataconv> save filtered_people.csv
dataconv> help
dataconv> exit
```

## Round-trip Conversion

Try converting the same data through multiple formats:

```bash
# JSON → YAML
python dataconv.py convert --in example_people.json --out temp1.yaml

# YAML → TOML (note: not all YAML converts cleanly to TOML, but flat stuff works)
python dataconv.py convert --in example_config.yaml --out temp2.toml

# TOML → JSON
python dataconv.py convert --in example_settings.toml --out temp3.json
```

## What to Try

1. **Nested data handling** - The YAML and JSON files have nested structures. See how they flatten in CSV.

2. **Array handling** - The people.json has tags arrays. Watch how these convert to different formats.

3. **Type coercion** - TOML, YAML, and XML all handle different types (strings, ints, bools). See if they come through correctly.

4. **Error cases** - Try querying with invalid syntax, or validating broken data to see error messages.

5. **Query filtering** - Use `.[?field == value]` syntax on list data to filter.

## Common Issues

- **CSV encoding**: If you get weird characters, it's probably Windows line-ending stuff. TextEdit should show the data fine.
- **Nested data in CSV**: Deeply nested stuff becomes dot-notation keys. That's expected.
- **XML attributes**: They show up under `@attributes` key when converting to dict.
