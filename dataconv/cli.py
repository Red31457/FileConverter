import argparse
import sys
from dataconv.dispatch import load_any, dump_any, list_formats
from dataconv.validator import validate_data
from dataconv.jq_engine import run_query
from dataconv.repl import run_repl

# CLI interface for dataconv
# argparse is honestly kinda annoying but it works

def parse_args():
    """setup argparse CLI"""
    parser = argparse.ArgumentParser(
        description='dataconv - multi-format data converter & validator'
    )

    # global flags
    parser.add_argument('--interactive', '-i', action='store_true',
                        help='start interactive REPL mode')

    # subcommands
    subparsers = parser.add_subparsers(dest='command', help='command to run')

    # convert command (default if no subcommand)
    convert_parser = subparsers.add_parser('convert', help='convert between formats')
    convert_parser.add_argument('--in', dest='input_file', help='input file path')
    convert_parser.add_argument('--out', dest='output_file', help='output file path')
    convert_parser.add_argument('--in-format', dest='input_format', help='input format (json/csv/yaml/toml/xml)')
    convert_parser.add_argument('--out-format', dest='output_format', help='output format')
    convert_parser.add_argument('--query', '-q', dest='query', help='jq-style query to apply')

    # validate command
    validate_parser = subparsers.add_parser('validate', help='validate data against schema')
    validate_parser.add_argument('--in', dest='input_file', required=True, help='input file path')
    validate_parser.add_argument('--schema', dest='schema_file', required=True, help='schema file path')

    # top-level conversion args (when no subcommand given)
    parser.add_argument('--in', dest='input_file_direct', help='input file path')
    parser.add_argument('--out', dest='output_file_direct', help='output file path')
    parser.add_argument('--in-format', dest='input_format_direct', help='input format')
    parser.add_argument('--out-format', dest='output_format_direct', help='output format')
    parser.add_argument('--query', '-q', dest='query_direct', help='query to apply')

    return parser.parse_args()

def handle_convert(input_file, output_file, input_format=None, output_format=None, query=None):
    """handle conversion operation"""
    try:
        # load input
        print(f"loading from {input_file}...")
        data = load_any(input_file, fmt=input_format)

        # apply query if provided
        if query:
            print(f"applying query: {query}")
            data = run_query(data, query)

        # dump to output
        print(f"writing to {output_file}...")
        dump_any(data, output_file, fmt=output_format)

        print("done!")
    except Exception as e:
        print(f"error: {e}", file=sys.stderr)
        sys.exit(1)

def handle_validate(input_file, schema_file):
    """handle validation operation"""
    try:
        print(f"loading schema from {schema_file}...")
        schema = load_any(schema_file)

        print(f"loading data from {input_file}...")
        data = load_any(input_file)

        # crossing fingers this validates lol
        valid, errors = validate_data(data, schema)

        if valid:
            print("data is valid! nice")
        else:
            print("validation failed (rip):")
            for error in errors:
                print(f"  - {error}")
            sys.exit(1)

    except Exception as e:
        print(f"error: {e}", file=sys.stderr)
        sys.exit(1)

def main():
    """main entry point"""
    args = parse_args()

    # handle interactive mode
    if args.interactive:
        print("entering interactive mode. type 'help' for commands.")
        print("(or just start loading files and converting stuff)")
        print()
        run_repl()
        return

    # handle validate subcommand
    if args.command == 'validate':
        handle_validate(args.input_file, args.schema_file)
        return

    # handle convert (subcommand or direct args)
    input_file_from_subcommand = getattr(args, 'input_file', None)
    output_file_from_subcommand = getattr(args, 'output_file', None)
    input_format_from_subcommand = getattr(args, 'input_format', None)
    output_format_from_subcommand = getattr(args, 'output_format', None)
    query_from_subcommand = getattr(args, 'query', None)

    if args.command == 'convert' or args.input_file_direct or input_file_from_subcommand:
        input_file = input_file_from_subcommand or args.input_file_direct
        output_file = output_file_from_subcommand or args.output_file_direct
        input_format = input_format_from_subcommand or args.input_format_direct
        output_format = output_format_from_subcommand or args.output_format_direct
        query = query_from_subcommand or args.query_direct

        if not input_file or not output_file:
            print("error: --in and --out required for conversion", file=sys.stderr)
            sys.exit(1)

        handle_convert(input_file, output_file, input_format, output_format, query)
        return

    # no command specified
    print("no command specified. use --help for usage")
    sys.exit(1)
