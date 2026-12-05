import json
import math
import re

def validate(value):
    if value is None or type(value) in (str, bool, int):
        if isinstance(value, str) and '\0' in value:
            raise ValueError('NUL cannot be persisted')
    elif type(value) is float:
        if not math.isfinite(value):
            raise ValueError('non-finite number')
    elif isinstance(value, list):
        for item in value:
            validate(item)
    elif isinstance(value, dict):
        for key, item in value.items():
            if not isinstance(key, str):
                raise ValueError('JSON keys must be strings')
            validate(item)
    else:
        raise ValueError('unsupported persistent value')
    return value

def loads(text):
    return validate(json.loads(text, parse_constant=lambda s: (_ for _ in ()).throw(ValueError('non-finite JSON'))))

def dumps(value):
    validate(value)
    return json.dumps(value, ensure_ascii=False, allow_nan=False)

def path_parts(path):
    parts = path.split('.')
    if not all(parts):
        raise ValueError('empty path segment')
    return parts

def descend(value, part):
    if isinstance(value, dict):
        if part not in value:
            raise ValueError('missing key: ' + part)
        return value[part]
    if isinstance(value, list) and re.fullmatch(r'[0-9]+', part):
        if int(part) >= len(value):
            raise ValueError('array index out of range')
        return value[int(part)]
    raise ValueError('cannot descend into scalar or invalid array index: ' + part)

def get(value, parts):
    for part in parts:
        value = descend(value, part)
    return value

def put(value, parts, new):
    if not parts:
        return new
    current = value
    for part in parts[:-1]:
        if isinstance(current, dict) and part not in current:
            current[part] = {}
        current = descend(current, part)
    key = parts[-1]
    if isinstance(current, dict):
        current[key] = new
    elif isinstance(current, list):
        descend(current, key)
        current[int(key)] = new
    else:
        raise ValueError('cannot update scalar')
    return value
