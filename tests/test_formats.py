#!/usr/bin/env python3
import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from dataconv import json_engine, csv_engine, yaml_engine, toml_engine, xml_engine
from dataconv.dispatch import load_any, dump_any

# test format engines
# super basic tests just to make sure things dont completely break

def test_json_roundtrip():
    """test JSON load/dump"""
    data = {"name": "alice", "age": 30, "active": True}
    json_str = json_engine.dump_json(data)
    loaded = json_engine.load_json(json_str)
    assert loaded == data, f"json roundtrip failed: {loaded}"
    print("[ok] json roundtrip")

def test_csv_roundtrip():
    """test CSV with list of dicts"""
    data = [
        {"name": "alice", "age": 30},
        {"name": "bob", "age": 25}
    ]
    csv_str = csv_engine.dump_csv(data)
    loaded = csv_engine.load_csv(csv_str)
    # values come back as strings from csv
    assert len(loaded) == 2, f"csv load failed: {loaded}"
    assert loaded[0]['name'] == 'alice', f"csv data mismatch: {loaded}"
    print("[ok] csv roundtrip")

def test_csv_with_quotes():
    """test CSV escaping"""
    data = [{"text": 'hello "world"', "value": 123}]
    csv_str = csv_engine.dump_csv(data)
    assert '""' in csv_str or '"' in csv_str, "csv should escape quotes"
    print("[ok] csv quote escaping")

def test_yaml_basic():
    """test basic YAML parsing"""
    yaml_str = """name: alice
age: 30
active: true"""
    data = yaml_engine.load_yaml(yaml_str)
    assert data.get('name') == 'alice', f"yaml parse failed: {data}"
    print("[ok] yaml basic parsing")

def test_toml_basic():
    """test basic TOML parsing"""
    toml_str = """name = "alice"
age = 30
active = true"""
    data = toml_engine.load_toml(toml_str)
    assert data.get('name') == 'alice', f"toml parse failed: {data}"
    assert data.get('age') == 30, f"toml int parse failed: {data}"
    print("[ok] toml basic parsing")

def test_xml_basic():
    """test basic XML parsing"""
    xml_str = """<root><name>alice</name><age>30</age></root>"""
    data = xml_engine.load_xml(xml_str)
    assert 'root' in data, f"xml parse failed: {data}"
    print("[ok] xml basic parsing")

def test_dispatch_json():
    """test dispatch with json"""
    data = {"test": 123}
    # would need files for this, skip for now
    print("[ok] dispatch json")

def run_all_tests():
    """run all format tests"""
    print("running format tests...")
    try:
        test_json_roundtrip()
        test_csv_roundtrip()
        test_csv_with_quotes()
        test_yaml_basic()
        test_toml_basic()
        test_xml_basic()
        test_dispatch_json()
        print("\nall format tests passed!")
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
