from copy import deepcopy
from models import INITIAL_STYLES, INITIAL_PROPERTIES, INITIAL_STYLE_VALUES

styles = deepcopy(INITIAL_STYLES)
properties = deepcopy(INITIAL_PROPERTIES)
style_values = deepcopy(INITIAL_STYLE_VALUES)


def reset_kb():
    global styles, properties, style_values
    styles = deepcopy(INITIAL_STYLES)
    properties = deepcopy(INITIAL_PROPERTIES)
    style_values = deepcopy(INITIAL_STYLE_VALUES)


def add_style(name, description=''):
    if name in styles:
        return False, 'Стиль с таким именем уже существует'
    styles[name] = {'name': name, 'description': description}
    style_values[name] = {}
    return True, 'Стиль добавлен'


def rename_style(old_name, new_name):
    if old_name not in styles:
        return False, 'Стиль не найден'
    if new_name in styles and new_name != old_name:
        return False, 'Стиль с новым именем уже существует'
    styles[new_name] = styles.pop(old_name)
    styles[new_name]['name'] = new_name
    if old_name in style_values:
        style_values[new_name] = style_values.pop(old_name)
    return True, 'Стиль переименован'


def update_style(old_name, new_name, description=''):
    if old_name not in styles:
        return False, 'Стиль не найден'
    if new_name != old_name and new_name in styles:
        return False, 'Стиль с новым именем уже существует'
    if new_name != old_name:
        styles[new_name] = styles.pop(old_name)
        styles[new_name]['name'] = new_name
        if old_name in style_values:
            style_values[new_name] = style_values.pop(old_name)
    styles[new_name]['description'] = description
    return True, 'Стиль обновлён'


def delete_style(name):
    if name not in styles:
        return False, 'Стиль не найден'
    del styles[name]
    if name in style_values:
        del style_values[name]
    return True, 'Стиль удалён'


def add_property(name, prop_type, range_min=None, range_max=None, values=None, description=''):
    if name in properties:
        return False, 'Свойство с таким именем уже существует'
    prop = {
        'name': name,
        'type': prop_type,
        'description': description
    }
    if prop_type == 'real' or prop_type == 'int':
        prop['range_min'] = range_min
        prop['range_max'] = range_max
    elif prop_type == 'enum':
        prop['values'] = values or []
    properties[name] = prop
    for s_name in styles:
        if name not in style_values[s_name]:
            style_values[s_name][name] = None
    return True, 'Свойство добавлено'


def update_property(name, prop_type, range_min=None, range_max=None, values=None, description=''):
    if name not in properties:
        return False, 'Свойство не найдено'
    properties[name]['type'] = prop_type
    properties[name]['description'] = description
    if prop_type == 'real' or prop_type == 'int':
        properties[name]['range_min'] = range_min
        properties[name]['range_max'] = range_max
        if 'values' in properties[name]:
            del properties[name]['values']
    elif prop_type == 'enum':
        properties[name]['values'] = values or []
        if 'range_min' in properties[name]:
            del properties[name]['range_min']
            del properties[name]['range_max']
    return True, 'Свойство обновлено'


def delete_property(name):
    if name not in properties:
        return False, 'Свойство не найдено'
    del properties[name]
    for s_name in styles:
        if name in style_values.get(s_name, {}):
            del style_values[s_name][name]
    return True, 'Свойство удалено'


def set_style_value(style_name, prop_name, value_data):
    if style_name not in styles:
        return False, 'Стиль не найден'
    if prop_name not in properties:
        return False, 'Свойство не найдено'
    if style_name not in style_values:
        style_values[style_name] = {}
    style_values[style_name][prop_name] = value_data
    return True, 'Значение установлено'


def delete_style_value(style_name, prop_name):
    if style_name in style_values and prop_name in style_values[style_name]:
        del style_values[style_name][prop_name]
        return True, 'Значение удалено'
    return False, 'Значение не найдено'


def get_style_value(style_name, prop_name):
    return style_values.get(style_name, {}).get(prop_name)


def check_completeness():
    warnings = []
    for s_name in styles:
        s_vals = style_values.get(s_name, {})
        for p_name, p_data in properties.items():
            if p_name not in s_vals or s_vals[p_name] is None:
                warnings.append(f'Стиль "{s_name}": не задано значение для свойства "{p_name}"')
                continue
            val = s_vals[p_name]
            ptype = p_data['type']
            if ptype == 'enum' and val.get('type') == 'enum_set':
                for v in val.get('values', []):
                    if v not in p_data.get('values', []):
                        warnings.append(f'Стиль "{s_name}": значение "{v}" недопустимо для свойства "{p_name}"')
            elif ptype in ('real', 'int') and val.get('type') == 'range':
                if val.get('min') is None or val.get('max') is None:
                    warnings.append(f'Стиль "{s_name}": диапазон свойства "{p_name}" не полностью задан')
                else:
                    pmin, pmax = p_data['range_min'], p_data['range_max']
                    if val['min'] < pmin or val['max'] > pmax:
                        warnings.append(f'Стиль "{s_name}": диапазон свойства "{p_name}" выходит за пределы [{pmin}, {pmax}]')
                    if val['min'] > val['max']:
                        warnings.append(f'Стиль "{s_name}": диапазон свойства "{p_name}" некорректен (min > max)')
            else:
                warnings.append(f'Стиль "{s_name}": неверный формат значения для свойства "{p_name}"')
    return warnings
