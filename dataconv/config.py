import os
import json
from typing import Any, Dict, Optional
from pathlib import Path

# configuration management
# supports env vars, config files, defaults
# basically didnt want to hardcode stuff everywhere lol

class Config:
    """application configuration"""

    # defaults
    DEFAULTS = {
        'input_format': None,
        'output_format': 'json',
        'pretty_print': True,
        'cache_enabled': False,
        'batch_mode': False,
        'strict_mode': False,
        'log_level': 'INFO',
        'temp_dir': './temp',
        'output_dir': './output',
        'schema_dir': './schemas',
        'max_file_size': 104857600,  # 100MB
        'encoding': 'utf-8',
        'csv_delimiter': ',',
        'csv_quote_char': '"',
        'yaml_indent': 2,
        'deep_copy': False,
        'preserve_order': True
    }

    def __init__(self):
        self.settings: Dict[str, Any] = dict(self.DEFAULTS)
        self._load_env_vars()
        self._config_file = None

    def _load_env_vars(self):
        """load settings from environment variables (DATACONV_* prefix)"""
        for key in self.DEFAULTS.keys():
            env_key = f'DATACONV_{key.upper()}'
            env_value = os.getenv(env_key)
            if env_value:
                # try to coerce to appropriate type
                if self.DEFAULTS[key] is None:
                    self.settings[key] = env_value
                elif isinstance(self.DEFAULTS[key], bool):
                    self.settings[key] = env_value.lower() in ['true', '1', 'yes']
                elif isinstance(self.DEFAULTS[key], int):
                    try:
                        self.settings[key] = int(env_value)
                    except:
                        pass  # keep default
                else:
                    self.settings[key] = env_value

    def load_from_file(self, path: str) -> bool:
        """load configuration from JSON/YAML file"""
        try:
            if not os.path.exists(path):
                return False

            with open(path, 'r', encoding='utf-8') as f:
                if path.endswith('.json'):
                    config_data = json.load(f)
                elif path.endswith('.yaml') or path.endswith('.yml'):
                    # TODO: parse yaml properly instead of using json parser lol
                    # for now just fail on yaml
                    return False
                else:
                    return False

            # merge with current settings
            for key, value in config_data.items():
                if key in self.DEFAULTS:
                    self.settings[key] = value

            self._config_file = path
            return True
        except:
            return False

    def get(self, key: str, default: Any = None) -> Any:
        """get setting value"""
        return self.settings.get(key, default or self.DEFAULTS.get(key))

    def set(self, key: str, value: Any):
        """set setting value"""
        self.settings[key] = value

    def get_batch(self, *keys) -> Dict[str, Any]:
        """get multiple settings at once"""
        return {key: self.get(key) for key in keys}

    def reset(self):
        """reset to defaults"""
        self.settings = dict(self.DEFAULTS)
        self._config_file = None

    def reset_to_default(self, key: str):
        """reset single setting to default"""
        if key in self.DEFAULTS:
            self.settings[key] = self.DEFAULTS[key]

    def save_to_file(self, path: str) -> bool:
        """save current settings to JSON file"""
        try:
            os.makedirs(os.path.dirname(path) or '.', exist_ok=True)
            with open(path, 'w', encoding='utf-8') as f:
                json.dump(self.settings, f, indent=2)
            self._config_file = path
            return True
        except:
            return False

    def to_dict(self) -> Dict[str, Any]:
        """get all settings as dict"""
        return dict(self.settings)

    def validate(self) -> tuple:
        """validate configuration, returns (is_valid, [errors])"""
        errors = []

        if self.get('max_file_size') < 1024:
            errors.append('max_file_size too small (minimum 1KB)')

        if self.get('yaml_indent') < 1:
            errors.append('yaml_indent must be >= 1')

        csv_delim = self.get('csv_delimiter')
        if len(csv_delim) != 1:
            errors.append('csv_delimiter must be single character')

        return (len(errors) == 0, errors)

    def __repr__(self):
        return f"Config({len(self.settings)} settings)"


class ConfigBuilder:
    """fluent config builder"""
    def __init__(self):
        self.config = Config()

    def with_format(self, input_fmt: str = None, output_fmt: str = None):
        """set input/output format"""
        if input_fmt:
            self.config.set('input_format', input_fmt)
        if output_fmt:
            self.config.set('output_format', output_fmt)
        return self

    def with_pretty_print(self, enabled: bool = True):
        """enable/disable pretty printing"""
        self.config.set('pretty_print', enabled)
        return self

    def with_cache(self, enabled: bool = True):
        """enable/disable caching"""
        self.config.set('cache_enabled', enabled)
        return self

    def with_strict_mode(self, enabled: bool = True):
        """enable strict validation"""
        self.config.set('strict_mode', enabled)
        return self

    def with_csv_settings(self, delimiter: str = ',', quote_char: str = '"'):
        """configure CSV handling"""
        self.config.set('csv_delimiter', delimiter)
        self.config.set('csv_quote_char', quote_char)
        return self

    def with_batch_mode(self, enabled: bool = True):
        """enable batch processing mode"""
        self.config.set('batch_mode', enabled)
        return self

    def load_file(self, path: str):
        """load from config file"""
        self.config.load_from_file(path)
        return self

    def build(self) -> Config:
        """get config"""
        return self.config


# global config instance
_global_config: Optional[Config] = None

def get_config() -> Config:
    """get or create global config"""
    global _global_config
    if _global_config is None:
        _global_config = Config()
    return _global_config

def reset_config():
    """reset global config"""
    global _global_config
    if _global_config:
        _global_config.reset()

def config_setting(key: str, default: Any = None) -> Any:
    """get setting from global config"""
    return get_config().get(key, default)
