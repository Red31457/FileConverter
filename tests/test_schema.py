#!/usr/bin/env python3
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dataconv.validator import validate_data

# test schema validator

def test_type_validation():
    """test type checking"""
    schema = {"type": "string"}
    valid, errors = validate_data("hello", schema)
    assert valid, f"string type validation failed: {errors}"

    valid, errors = validate_data(123, schema)
    assert not valid, "should reject non-string"
    print("[ok] type validation")

def test_required_fields():
    """test required field checking"""
    schema = {
        "type": "object",
        "required": ["name", "age"],
        "properties": {
            "name": {"type": "string"},
            "age": {"type": "integer"}
        }
    }
    valid, errors = validate_data({"name": "alice", "age": 30}, schema)
    assert valid, f"required fields validation failed: {errors}"

    valid, errors = validate_data({"name": "alice"}, schema)
    assert not valid, "should reject missing required field"
    print("[ok] required fields")

def test_number_range():
    """test min/max validation"""
    schema = {
        "type": "integer",
        "minimum": 0,
        "maximum": 100
    }
    valid, errors = validate_data(50, schema)
    assert valid, f"range validation failed: {errors}"

    valid, errors = validate_data(150, schema)
    assert not valid, "should reject value above maximum"
    print("[ok] number range")

def test_array_items():
    """test array item validation"""
    schema = {
        "type": "array",
        "items": {
            "type": "string"
        }
    }
    valid, errors = validate_data(["a", "b", "c"], schema)
    assert valid, f"array validation failed: {errors}"

    valid, errors = validate_data(["a", 123, "c"], schema)
    assert not valid, "should reject non-string in array"
    print("[ok] array items")

def test_pattern_validation():
    """test regex pattern matching"""
    schema = {
        "type": "string",
        "pattern": "^[a-z]+@[a-z]+\\.[a-z]+$"
    }
    valid, errors = validate_data("test@example.com", schema)
    assert valid, f"pattern validation failed: {errors}"

    valid, errors = validate_data("not-an-email", schema)
    assert not valid, "should reject invalid email pattern"
    print("[ok] pattern validation")

def test_enum_validation():
    """test enum values"""
    schema = {
        "type": "string",
        "enum": ["red", "green", "blue"]
    }
    valid, errors = validate_data("red", schema)
    assert valid, f"enum validation failed: {errors}"

    valid, errors = validate_data("yellow", schema)
    assert not valid, "should reject value not in enum"
    print("[ok] enum validation")

def test_nested_objects():
    """test nested object validation"""
    schema = {
        "type": "object",
        "properties": {
            "user": {
                "type": "object",
                "properties": {
                    "name": {"type": "string"},
                    "age": {"type": "integer"}
                }
            }
        }
    }
    data = {"user": {"name": "alice", "age": 30}}
    valid, errors = validate_data(data, schema)
    assert valid, f"nested object validation failed: {errors}"
    print("[ok] nested objects")

def run_all_tests():
    """run all schema tests"""
    print("running schema validation tests...")
    try:
        test_type_validation()
        test_required_fields()
        test_number_range()
        test_array_items()
        test_pattern_validation()
        test_enum_validation()
        test_nested_objects()
        print("\nall schema tests passed!")
    except AssertionError as e:
        print(f"\ntest failed: {e}")
        sys.exit(1)
    except Exception as e:
        print(f"\nerror during tests: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)

if __name__ == '__main__':
    run_all_tests()
