import json
import os
from typing import Any, Dict, List, Optional, Callable
from string import Template

# template-based export and transformation
# lets you define output format using templates instead of hardcoding

class ExportTemplate:
    """represents an export template"""
    def __init__(self, name: str, template_str: str, template_type: str = 'string'):
        self.name = name
        self.template_str = template_str
        self.template_type = template_type  # 'string', 'json', 'csv'
        self._compiled_template = None

    def compile(self):
        """compile template for faster execution"""
        if self.template_type == 'string':
            self._compiled_template = Template(self.template_str)

    def render(self, data: Dict[str, Any]) -> str:
        """render template with data"""
        if self._compiled_template is None:
            self.compile()

        if self.template_type == 'string':
            try:
                return self._compiled_template.substitute(data)
            except Exception as e:
                # TODO: better error handling here
                return f"error rendering template: {e}"
        elif self.template_type == 'json':
            # JSON template (basically just pretty-print the data)
            return json.dumps(data, indent=2)
        else:
            return str(data)


class TemplateLibrary:
    """collection of templates"""
    def __init__(self):
        self.templates: Dict[str, ExportTemplate] = {}
        self._built_in = self._create_built_in_templates()

    def _create_built_in_templates(self) -> Dict[str, ExportTemplate]:
        """create some default templates"""
        templates = {}

        # CSV row template
        templates['csv_row'] = ExportTemplate(
            'csv_row',
            '$name,$email,$age',
            'string'
        )

        # JSON template
        templates['json'] = ExportTemplate(
            'json',
            None,
            'json'
        )

        # HTML table row template
        templates['html_row'] = ExportTemplate(
            'html_row',
            '<tr><td>$name</td><td>$email</td><td>$age</td></tr>',
            'string'
        )

        # SQL insert template
        templates['sql_insert'] = ExportTemplate(
            'sql_insert',
            "INSERT INTO users (name, email, age) VALUES ('$name', '$email', $age);",
            'string'
        )

        return templates

    def register(self, template: ExportTemplate):
        """register a template"""
        self.templates[template.name] = template

    def get(self, name: str) -> Optional[ExportTemplate]:
        """get template by name"""
        return self.templates.get(name) or self._built_in.get(name)

    def list_templates(self) -> List[str]:
        """list all available templates"""
        return list(self.templates.keys()) + list(self._built_in.keys())

    def render_data(self, data: Any, template_name: str) -> str:
        """render data using template"""
        template = self.get(template_name)
        if not template:
            return f"template not found: {template_name}"

        if isinstance(data, list):
            # render each item
            results = []
            for item in data:
                if isinstance(item, dict):
                    results.append(template.render(item))
            return '\n'.join(results)
        elif isinstance(data, dict):
            return template.render(data)
        else:
            return str(data)


class CSVTemplateBuilder:
    """fluent builder for CSV templates"""
    def __init__(self, name: str = 'csv_custom'):
        self.name = name
        self.fields = []

    def add_field(self, field_name: str, header: str = None):
        """add field to CSV"""
        self.fields.append(field_name)
        return self

    def build(self) -> ExportTemplate:
        """build CSV template"""
        csv_header = ','.join(self.fields)
        csv_row = ','.join([f'${f}' for f in self.fields])

        template_str = f"{csv_header}\n{csv_row}"
        return ExportTemplate(self.name, template_str, 'string')


class HtmlTableBuilder:
    """fluent builder for HTML table templates"""
    def __init__(self, name: str = 'html_table'):
        self.name = name
        self.columns = []

    def add_column(self, field_name: str, header: str = None):
        """add column to table"""
        self.columns.append((field_name, header or field_name))
        return self

    def build(self) -> ExportTemplate:
        """build HTML table template"""
        # this generates a single row template, user can wrap in table tags
        cells = [f'<td>${field}</td>' for field, _ in self.columns]
        template_str = f"<tr>{''.join(cells)}</tr>"
        return ExportTemplate(self.name, template_str, 'string')


class TransformationChain:
    """chain multiple transformation functions"""
    def __init__(self):
        self.transforms: List[Callable] = []

    def add_transform(self, func: Callable):
        """add transformation function"""
        self.transforms.append(func)
        return self

    def apply(self, data: Any) -> Any:
        """apply all transformations"""
        result = data
        for transform in self.transforms:
            try:
                result = transform(result)
            except Exception as e:
                # TODO: log transformation errors instead of silently failing
                pass
        return result


def template_from_json_schema(schema: Dict[str, Any]) -> ExportTemplate:
    """generate template from JSON schema"""
    # this is very basic, mostly just a placeholder lol
    properties = schema.get('properties', {})
    fields = list(properties.keys())
    template_str = ' | '.join([f'${f}' for f in fields])
    return ExportTemplate('from_schema', template_str, 'string')


# global library instance
_library = TemplateLibrary()

def get_template_library() -> TemplateLibrary:
    """get global template library"""
    return _library

def render_template(data: Any, template_name: str) -> str:
    """render data with global template"""
    return _library.render_data(data, template_name)
