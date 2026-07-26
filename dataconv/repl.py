import sys
import os
from dataconv.dispatch import load_any, dump_any, format_to_string, string_to_data, list_formats
from dataconv.validator import validate_data
from dataconv.jq_engine import run_query
from dataconv.transformer import Transformer, TransformBuilder
from dataconv.profiler import quick_profile
from dataconv.schema_inference import quick_infer
from dataconv.config import get_config, ConfigBuilder
from dataconv.cache import get_cache_manager, CacheKey

# interactive REPL loop
# basically a chat interface for data conversion lol
# expanded it a bunch after realizing one file can do way more than i thought

class ReplState:
    """hold REPL state between commands (state machine vibes)"""
    def __init__(self):
        self.current_data = None
        self.current_file = None
        self.current_format = None
        self.schema = None
        self.schema_file = None
        self.transformer: Transformer = None
        self.config = get_config()
        self.cache_manager = get_cache_manager()
        self.inferred_schema = None
        self.last_query_result = None
        self.command_history = []  # TODO: implement history browsing, too lazy rn

def show_help():
    """print help message"""
    print("""
DATA OPERATIONS:
  load <file>           load a file (auto-detects format)
  show [limit]          display current data (or first N items)
  save <file>           save current data to file
  format <fmt>          change output format

QUERYING & FILTERING:
  query <expr>          run jq-style query (.field, .[0], len(), etc)
  profile               analyze data structure and quality
  infer                 generate schema from current data

VALIDATION & TRANSFORMATION:
  schema <file>         load schema for validation
  validate              validate data against schema
  transform <expr>      apply field transformations (todo: syntax)

UTILITIES:
  config [key]          show/set config values (pretty_print, cache_enabled, etc)
  cache [stats|clear]   manage caching
  info                  show info about loaded data
  formats               list supported formats
  clear                 clear current data

META:
  help                  show this message
  history               show command history (TODO: implement lol)
  exit / quit           quit
""")

def format_for_display(data, max_len=500):
    """format data for display in REPL"""
    if isinstance(data, dict):
        result = "{"
        for k, v in list(data.items())[:5]:
            if isinstance(v, str):
                result += f"\n  {k}: '{v}'"
            else:
                result += f"\n  {k}: {v}"
        if len(data) > 5:
            result += f"\n  ... and {len(data) - 5} more keys"
        result += "\n}"
        return result
    elif isinstance(data, list):
        result = "["
        for item in data[:5]:
            result += f"\n  {item}"
        if len(data) > 5:
            result += f"\n  ... and {len(data) - 5} more items"
        result += "\n]"
        return result
    else:
        s = str(data)
        if len(s) > max_len:
            return s[:max_len] + "..."
        return s

def run_repl():
    """main REPL loop"""
    state = ReplState()

    while True:
        try:
            # prompt
            prompt = "dataconv> " if state.current_file is None else f"dataconv [{state.current_file}]> "
            user_input = input(prompt).strip()

            if not user_input:
                continue

            # parse command - using if-elif ladder
            parts = user_input.split(None, 1)
            command = parts[0] if parts else ""
            args = parts[1] if len(parts) > 1 else ""

            # track history (eh only keeping last 20 lol)
            state.command_history.append(command)
            if len(state.command_history) > 20:
                state.command_history.pop(0)

            if command == "help":
                show_help()

            elif command == "exit" or command == "quit":
                print("goodbye!")
                sys.exit(0)

            elif command == "load":
                if not args:
                    print("error: need a file path")
                    continue
                try:
                    state.current_data = load_any(args)
                    state.current_file = args
                    # guess format from extension
                    _, ext = os.path.splitext(args)
                    state.current_format = ext.lstrip('.').lower()
                    print(f"loaded {args}")
                    # print(f"DEBUG: data type is {type(state.current_data)}")  # TODO: remove this debug line later
                except Exception as e:
                    print(f"error loading file: {e}")

            elif command == "show":
                if state.current_data is None:
                    print("no data loaded")
                else:
                    print(format_for_display(state.current_data))

            elif command == "format":
                if not args:
                    print(f"current format: {state.current_format}")
                else:
                    if args not in list_formats():
                        print(f"unknown format: {args}")
                    else:
                        state.current_format = args
                        print(f"format set to {args}")

            elif command == "query":
                if state.current_data is None:
                    print("error: no data loaded")
                    continue
                if not args:
                    print("error: need a query expression")
                    continue
                try:
                    result = run_query(state.current_data, args)
                    print("result:")
                    print(format_for_display(result))
                except Exception as e:
                    print(f"error: {e}")

            elif command == "save":
                if state.current_data is None:
                    print("error: no data loaded")
                    continue
                if not args:
                    print("error: need a file path")
                    continue
                try:
                    dump_any(state.current_data, args, fmt=state.current_format)
                    print(f"saved to {args}")
                except Exception as e:
                    print(f"error saving: {e}")

            elif command == "schema":
                if not args:
                    if state.schema_file:
                        print(f"current schema: {state.schema_file}")
                    else:
                        print("no schema loaded")
                    continue
                try:
                    state.schema = load_any(args)
                    state.schema_file = args
                    print(f"loaded schema from {args}")
                except Exception as e:
                    print(f"error loading schema: {e}")

            elif command == "validate":
                if state.current_data is None:
                    print("error: no data loaded")
                    continue
                if state.schema is None:
                    print("error: no schema loaded")
                    continue
                valid, errors = validate_data(state.current_data, state.schema)
                if valid:
                    print("data is valid!")
                else:
                    print("validation failed:")
                    for error in errors:
                        print(f"  - {error}")

            elif command == "formats":
                print("supported formats:", ", ".join(list_formats()))

            elif command == "profile":
                if state.current_data is None:
                    print("error: no data loaded")
                    continue
                try:
                    profile = quick_profile(state.current_data)
                    print("\ndata profile:")
                    print(f"  records: {profile.get('total_records', 0)}")
                    print(f"  fields: {profile.get('total_fields', 0)}")
                    print(f"  quality: {profile.get('data_quality_score', 0)}%")
                    if 'field_profiles' in profile:
                        print(f"  unique fields: {len(profile['field_profiles'])}")
                except Exception as e:
                    print(f"error profiling: {e}")

            elif command == "infer":
                if state.current_data is None:
                    print("error: no data loaded")
                    continue
                try:
                    schema = quick_infer(state.current_data)
                    state.inferred_schema = schema
                    print("inferred schema (saved for use with 'validate')")
                    print(f"  properties: {len(schema.get('properties', {}))}")
                    print(f"  required: {len(schema.get('required', []))}")
                except Exception as e:
                    print(f"error inferring: {e}")

            elif command == "info":
                if state.current_data is None:
                    print("no data loaded")
                else:
                    data_type = type(state.current_data).__name__
                    size_estimate = len(str(state.current_data))
                    print(f"file: {state.current_file or 'none'}")
                    print(f"format: {state.current_format or 'unknown'}")
                    print(f"type: {data_type}")
                    print(f"size: ~{size_estimate} chars")

            elif command == "config":
                if not args:
                    # show all config
                    cfg = state.config.to_dict()
                    print("configuration:")
                    for key, value in sorted(cfg.items()):
                        print(f"  {key}: {value}")
                else:
                    # parse key=value or just key
                    if '=' in args:
                        key, value = args.split('=', 1)
                        key = key.strip()
                        value = value.strip()
                        # try to coerce value
                        if value.lower() == 'true':
                            value = True
                        elif value.lower() == 'false':
                            value = False
                        elif value.isdigit():
                            value = int(value)
                        state.config.set(key, value)
                        print(f"{key} = {value}")
                    else:
                        # get value
                        value = state.config.get(args)
                        print(f"{args} = {value}")

            elif command == "cache":
                if not args:
                    stats = state.cache_manager.get_stats()
                    print("cache stats:")
                    if 'memory' in stats:
                        m = stats['memory']
                        print(f"  memory: {m['hits']} hits, {m['misses']} misses ({m['hit_rate']}% rate)")
                elif args == "stats":
                    stats = state.cache_manager.get_stats()
                    print("cache stats:", stats)
                elif args == "clear":
                    state.cache_manager.clear()
                    print("cache cleared")
                else:
                    print("cache [stats|clear]")

            elif command == "clear":
                state.current_data = None
                state.current_file = None
                state.current_format = None
                state.transformer = None
                print("data cleared")

            elif command == "history":
                if not state.command_history:
                    print("no command history")
                else:
                    for i, cmd in enumerate(state.command_history[-10:], 1):
                        print(f"  {i}. {cmd}")

            else:
                print(f"unknown command: {command}. type 'help' for commands.")

        except EOFError:
            print()
            print("goodbye!")
            sys.exit(0)
        except KeyboardInterrupt:
            print()
            print("interrupted")
            continue
        except Exception as e:
            print(f"error: {e}")
            continue
