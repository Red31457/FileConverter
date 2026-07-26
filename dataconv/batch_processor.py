import os
import glob
from typing import List, Dict, Callable, Optional, Any, Tuple
from pathlib import Path
from dataconv.dispatch import load_any, dump_any
from dataconv.transformer import Transformer

# batch processing for multiple files
# basically wanted to avoid writing shell loops, so built this lol

class BatchJob:
    """represents a batch processing job"""
    def __init__(self, name: str):
        self.name = name
        self.input_pattern = None
        self.output_dir = None
        self.input_format = None
        self.output_format = None
        self.transformer: Optional[Transformer] = None
        self.validation_schema = None
        self.pre_process_func: Optional[Callable] = None
        self.post_process_func: Optional[Callable] = None
        self.on_error: str = 'skip'  # skip, stop, or continue
        self.results: Dict[str, Dict] = {}
        self.failed_files: List[str] = []
        self.processed_count = 0

    def set_input(self, pattern: str, fmt: str = None):
        """set input file pattern"""
        self.input_pattern = pattern
        self.input_format = fmt
        return self

    def set_output(self, output_dir: str, fmt: str = None):
        """set output directory and format"""
        self.output_dir = output_dir
        self.output_format = fmt
        return self

    def set_transformer(self, transformer: Transformer):
        """set data transformer"""
        self.transformer = transformer
        return self

    def set_schema(self, schema: Dict):
        """set validation schema (todo: actually validate lol)"""
        self.validation_schema = schema
        return self

    def set_pre_processor(self, func: Callable[[Any], Any]):
        """pre-processing function"""
        self.pre_process_func = func
        return self

    def set_post_processor(self, func: Callable[[Any], Any]):
        """post-processing function"""
        self.post_process_func = func
        return self

    def set_error_handling(self, mode: str):
        """set error handling: skip, stop, or continue"""
        if mode not in ['skip', 'stop', 'continue']:
            raise ValueError("mode must be skip, stop, or continue")
        self.on_error = mode
        return self

    def _get_output_path(self, input_path: str) -> str:
        """generate output file path"""
        input_name = os.path.basename(input_path)
        name_without_ext = os.path.splitext(input_name)[0]
        output_ext = self.output_format or 'json'
        output_name = f"{name_without_ext}_out.{output_ext}"
        return os.path.join(self.output_dir, output_name)

    def process_file(self, input_path: str) -> Tuple[bool, Optional[str]]:
        """process a single file, returns (success, error_msg)"""
        try:
            # load
            data = load_any(input_path, fmt=self.input_format)

            # pre-process
            if self.pre_process_func:
                data = self.pre_process_func(data)

            # transform
            if self.transformer:
                data = self.transformer.transform(data)

            # post-process
            if self.post_process_func:
                data = self.post_process_func(data)

            # save
            output_path = self._get_output_path(input_path)
            dump_any(data, output_path, fmt=self.output_format)

            self.processed_count += 1
            self.results[input_path] = {
                'status': 'success',
                'output': output_path,
                'size': len(str(data))
            }
            return True, None

        except Exception as e:
            error_msg = str(e)
            self.failed_files.append(input_path)
            self.results[input_path] = {
                'status': 'failed',
                'error': error_msg
            }
            return False, error_msg

    def run(self) -> Dict[str, Any]:
        """execute batch job, returns summary"""
        if not self.input_pattern:
            raise ValueError("input pattern not set")
        if not self.output_dir:
            raise ValueError("output directory not set")

        # create output dir if needed
        os.makedirs(self.output_dir, exist_ok=True)

        # find input files
        input_files = glob.glob(self.input_pattern, recursive=True)
        if not input_files:
            return {
                'success': False,
                'error': f'no files matching {self.input_pattern}',
                'processed': 0
            }

        # process each file
        for input_file in input_files:
            success, error = self.process_file(input_file)
            if not success:
                if self.on_error == 'stop':
                    return {
                        'success': False,
                        'error': error,
                        'processed': self.processed_count,
                        'failed': len(self.failed_files)
                    }

        return {
            'success': len(self.failed_files) == 0,
            'processed': self.processed_count,
            'failed': len(self.failed_files),
            'failed_files': self.failed_files,
            'total_files': len(input_files),
            'results': self.results
        }


class BatchBuilder:
    """fluent interface for batch jobs"""
    def __init__(self, name: str = 'batch'):
        self.job = BatchJob(name)

    def from_pattern(self, pattern: str, fmt: str = None):
        """set input pattern"""
        self.job.set_input(pattern, fmt)
        return self

    def to_dir(self, output_dir: str, fmt: str = None):
        """set output directory"""
        self.job.set_output(output_dir, fmt)
        return self

    def transform_with(self, transformer: Transformer):
        """add transformer"""
        self.job.set_transformer(transformer)
        return self

    def validate_with(self, schema: Dict):
        """add schema validation"""
        self.job.set_schema(schema)
        return self

    def pre_process(self, func: Callable):
        """add pre-processor"""
        self.job.set_pre_processor(func)
        return self

    def post_process(self, func: Callable):
        """add post-processor"""
        self.job.set_post_processor(func)
        return self

    def on_error(self, mode: str):
        """set error handling"""
        self.job.set_error_handling(mode)
        return self

    def execute(self) -> Dict[str, Any]:
        """run the batch job"""
        return self.job.run()


# common batch processors
def csv_to_json_batch(input_dir: str, output_dir: str):
    """batch convert CSV files to JSON"""
    return (BatchBuilder('csv_to_json')
            .from_pattern(f'{input_dir}/*.csv', fmt='csv')
            .to_dir(output_dir, fmt='json')
            .execute())

def json_to_csv_batch(input_dir: str, output_dir: str):
    """batch convert JSON to CSV"""
    return (BatchBuilder('json_to_csv')
            .from_pattern(f'{input_dir}/*.json', fmt='json')
            .to_dir(output_dir, fmt='csv')
            .execute())

def batch_validate(input_dir: str, schema: Dict, input_format: str = 'json') -> List[Tuple[str, bool]]:
    """validate all files in directory against schema (todo: actually implement validation lol)"""
    # TODO: implement actual validation
    input_files = glob.glob(f'{input_dir}/*.{input_format}')
    results = []
    for f in input_files:
        # fake validation for now
        results.append((f, True))
    return results
