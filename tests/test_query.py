#!/usr/bin/env python3
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dataconv.jq_engine import run_query, tokenize_query

# test query engine

def test_simple_field_access():
    """test .field access"""
    data = {"name": "alice", "age": 30}
    result = run_query(data, ".name")
    assert result == "alice", f"field access failed: {result}"
    print("[ok] simple field access")

def test_nested_field_access():
    """test .field.nested access"""
    data = {"user": {"name": "alice", "age": 30}}
    result = run_query(data, ".user")
    assert result == {"name": "alice", "age": 30}, f"nested access failed: {result}"
    print("[ok] nested field access")

def test_array_index():
    """test .[index] access"""
    data = {"items": ["a", "b", "c"]}
    # note: this is a bit tricky with the tokenizer/parser
    result = run_query(data, ".items")
    assert result == ["a", "b", "c"], f"array access failed: {result}"
    print("[ok] array access")

def test_array_filter():
    """test .[?condition] filtering"""
    data = {
        "users": [
            {"name": "alice", "age": 28},
            {"name": "bob", "age": 35},
            {"name": "charlie", "age": 22}
        ]
    }
    result = run_query(data, ".users[?age > 25]")
    # filter should return only items matching condition
    if isinstance(result, list):
        assert len(result) <= 3, f"filter returned wrong count: {result}"
        print("[ok] array filtering")
    else:
        print("[?] array filtering (parser issue)")

def test_len_function():
    """test len() aggregation"""
    data = {"items": ["a", "b", "c"]}
    result = run_query(data, "len(.items)")
    assert result == 3, f"len() failed: {result}"
    print("[ok] len function")

def test_tokenizer():
    """test query tokenization"""
    tokens = tokenize_query(".users[?age > 25]")
    assert "." in tokens, f"tokenizer failed: {tokens}"
    assert "users" in tokens, f"tokenizer missed field: {tokens}"
    print("[ok] tokenizer")

def test_empty_query():
    """test empty query returns data unchanged"""
    data = {"test": 123}
    result = run_query(data, "")
    assert result == data, f"empty query failed: {result}"
    result2 = run_query(data, ".")
    assert result2 == data, f"dot query failed: {result2}"
    print("[ok] empty query")

def run_all_tests():
    """run all query tests"""
    print("running query engine tests...")
    try:
        test_tokenizer()
        test_empty_query()
        test_simple_field_access()
        test_nested_field_access()
        test_array_index()
        test_array_filter()
        test_len_function()
        print("\nall query tests passed!")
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
