import math
from knowledge_base import styles, properties, style_values


def is_in_range(value, prop_def, value_def):
    if value_def is None:
        return False
    if prop_def['type'] == 'real':
        v = float(value) if not isinstance(value, float) else value
        return value_def['min'] <= v <= value_def['max']
    elif prop_def['type'] == 'int':
        v = int(value) if not isinstance(value, int) else value
        return value_def['min'] <= v <= value_def['max']
    elif prop_def['type'] == 'enum':
        return value in value_def.get('values', [])
    return False


def get_match_degree(value, prop_def, value_def):
    if value_def is None:
        return 0.0
    if prop_def['type'] == 'real':
        v = float(value) if not isinstance(value, float) else value
        if v < value_def['min'] or v > value_def['max']:
            return 0.0
        span = value_def['max'] - value_def['min']
        if span == 0:
            return 1.0
        mid = (value_def['min'] + value_def['max']) / 2.0
        distance = abs(v - mid)
        return 1.0 - (distance / (span / 2.0)) * 0.3
    elif prop_def['type'] == 'int':
        v = int(value) if not isinstance(value, int) else value
        if v < value_def['min'] or v > value_def['max']:
            return 0.0
        span = value_def['max'] - value_def['min']
        if span == 0:
            return 1.0
        mid = (value_def['min'] + value_def['max']) / 2.0
        distance = abs(v - mid)
        return 1.0 - (distance / (span / 2.0)) * 0.3
    elif prop_def['type'] == 'enum':
        return 1.0 if value in value_def.get('values', []) else 0.0
    return 0.0


def classify(input_data):
    results = []
    for s_name in styles:
        matched_props = []
        mismatched_props = []
        total_degree = 0.0
        prop_count = 0

        for p_name, p_def in properties.items():
            if p_name not in input_data or input_data[p_name] is None or input_data[p_name] == '':
                continue
            input_value = input_data[p_name]
            style_val_def = style_values.get(s_name, {}).get(p_name)

            if style_val_def is None:
                continue

            prop_count += 1
            in_range = is_in_range(input_value, p_def, style_val_def)
            match_deg = get_match_degree(input_value, p_def, style_val_def)
            total_degree += match_deg

            if in_range:
                matched_props.append(p_name)
            else:
                mismatched_props.append(p_name)

        if prop_count == 0:
            continue

        avg_degree = total_degree / prop_count

        if len(mismatched_props) == 0:
            status = 'matched'
        elif avg_degree > 0:
            status = 'partial'
        else:
            status = 'mismatched'

        results.append({
            'style_name': s_name,
            'style_description': styles[s_name]['description'],
            'status': status,
            'match_degree': round(avg_degree, 4),
            'matched_props': matched_props,
            'mismatched_props': mismatched_props,
            'prop_count': prop_count
        })

    results.sort(key=lambda r: (r['status'] == 'matched', r['match_degree']), reverse=True)

    matched = [r for r in results if r['status'] == 'matched']
    partial = [r for r in results if r['status'] == 'partial']
    mismatched = [r for r in results if r['status'] == 'mismatched']

    return {
        'results': results,
        'matched': matched,
        'partial': partial,
        'mismatched': mismatched,
        'conclusion': _make_conclusion(matched, partial)
    }


def _make_conclusion(matched, partial):
    if len(matched) == 1:
        return f'Произведение относится к стилю «{matched[0]["style_name"]}» — все признаки полностью соответствуют эталону.'
    elif len(matched) > 1:
        names = '", «'.join(m['style_name'] for m in matched)
        return f'Произведение соответствует нескольким стилям: «{names}». Рекомендуется уточнить признаки.'
    elif len(partial) == 1:
        return f'Произведение частично соответствует стилю «{partial[0]["style_name"]}». Необходимы дополнительные признаки для точной классификации.'
    elif len(partial) > 1:
        names = '", «'.join(p['style_name'] for p in partial[:3])
        extra = f' и ещё {len(partial) - 3}' if len(partial) > 3 else ''
        return f'Произведение частично соответствует стилям: «{names}»{extra}. Рекомендуется уточнить признаки.'
    else:
        return 'Произведение не может быть уверенно классифицировано в рамках текущей базы знаний.'
