import xml.etree.ElementTree as ET
from typing import Any, Dict, List

# XML engine using ElementTree
# xml is kinda ugly but elementtree makes it bearable
# converts between XML and dict, handles attrs and text content (best effort lol)

def xml_to_dict(element: ET.Element) -> Dict:
    """convert XML element to dict"""
    result = {}

    # handle attributes
    if element.attrib:
        result['@attributes'] = dict(element.attrib)

    # handle text content
    if element.text and element.text.strip():
        result['#text'] = element.text.strip()

    # handle child elements
    children = {}
    for child in element:
        child_data = xml_to_dict(child)
        if child.tag in children:
            # make it a list if duplicate tags
            if not isinstance(children[child.tag], list):
                children[child.tag] = [children[child.tag]]
            children[child.tag].append(child_data)
        else:
            children[child.tag] = child_data

    result.update(children)
    return {element.tag: result}

def dict_to_xml(data: Dict, root_name: str = 'root') -> ET.Element:
    """convert dict to XML element"""
    if isinstance(data, dict) and len(data) == 1:
        # extract root tag name
        root_name = list(data.keys())[0]
        data = data[root_name]

    root = ET.Element(root_name)

    if isinstance(data, dict):
        for key, value in data.items():
            if key == '@attributes':
                for attr_key, attr_val in value.items():
                    root.set(attr_key, str(attr_val))
            elif key == '#text':
                root.text = str(value)
            elif isinstance(value, list):
                for item in value:
                    if isinstance(item, dict):
                        child = dict_to_xml({key: item}, root_name=key)
                    else:
                        child = ET.Element(key)
                        child.text = str(item)
                    root.append(child)
            elif isinstance(value, dict):
                child = dict_to_xml({key: value}, root_name=key)
                root.append(child)
            else:
                child = ET.Element(key)
                child.text = str(value)
                root.append(child)

    return root

def load_xml(content: str) -> Dict:
    """parse XML string to dict"""
    try:
        root = ET.fromstring(content)
        return xml_to_dict(root)
    except ET.ParseError as e:
        raise ValueError(f"xml parse failed: {e}")

def dump_xml(data: Any, pretty: bool = True) -> str:
    """convert data to XML string"""
    if isinstance(data, dict):
        root = dict_to_xml(data)
    else:
        root = dict_to_xml({'root': data})

    if pretty:
        indent_xml(root, 0)
        return ET.tostring(root, encoding='unicode', method='xml')
    else:
        return ET.tostring(root, encoding='unicode', method='xml')

def indent_xml(elem: ET.Element, level: int = 0):
    """add pretty-print indentation to XML tree"""
    indent = "\n" + level * "  "
    if len(elem):
        if not elem.text or not elem.text.strip():
            elem.text = indent + "  "
        if not elem.tail or not elem.tail.strip():
            elem.tail = indent
        for child in elem:
            indent_xml(child, level + 1)
        if not child.tail or not child.tail.strip():
            child.tail = indent
    else:
        if level and (not elem.tail or not elem.tail.strip()):
            elem.tail = indent

def loadXML_File(path: str) -> Dict:
    """load XML from file"""
    with open(path, 'r', encoding='utf-8') as f:
        return load_xml(f.read())

def dump_xml_file(data: Any, path: str, pretty: bool = True):
    """write XML to file"""
    with open(path, 'w', encoding='utf-8') as f:
        f.write(dump_xml(data, pretty=pretty))
