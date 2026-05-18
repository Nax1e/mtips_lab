import sys
from flask import Flask, render_template, request, jsonify, redirect, url_for, session
from config import TEMPLATES_DIR, STATIC_DIR, SECRET_KEY, DEBUG, HOST, PORT
from models import PROPERTY_TYPE_LABELS
from knowledge_base import (
    styles, properties, style_values, reset_kb,
    add_style, rename_style, update_style, delete_style,
    add_property, update_property, delete_property,
    set_style_value, delete_style_value, check_completeness
)
from inference_engine import classify
from neural_net import NeuralNetClassifier

app = Flask(__name__, template_folder=TEMPLATES_DIR, static_folder=STATIC_DIR)
app.secret_key = SECRET_KEY

CLASSIFICATION_HISTORY = []

nn_clf = NeuralNetClassifier()
was_trained, train_acc, test_acc = nn_clf.load_or_train(n_per_style=800)
if was_trained:
    print(f'[NN] Нейросеть обучена. Train acc: {train_acc:.3f}, Test acc: {test_acc:.3f}', file=sys.stderr)
else:
    print('[NN] Нейросеть загружена из файла.', file=sys.stderr)


@app.route('/')
def index():
    return render_template('index.html')


@app.route('/kb')
def kb_hub():
    return render_template('kb.html')


@app.route('/styles')
def list_styles():
    return render_template('editor/styles.html', styles=styles)


@app.route('/styles/add', methods=['POST'])
def add_style_route():
    name = request.form.get('name', '').strip()
    desc = request.form.get('description', '').strip()
    if not name:
        return jsonify({'success': False, 'error': 'Название стиля не может быть пустым'})
    success, msg = add_style(name, desc)
    return jsonify({'success': success, 'error': None if success else msg})


@app.route('/styles/update', methods=['POST'])
def update_style_route():
    old_name = request.form.get('old_name', '').strip()
    new_name = request.form.get('new_name', '').strip()
    description = request.form.get('description', '').strip()
    if not new_name:
        return jsonify({'success': False, 'error': 'Название не может быть пустым'})
    success, msg = update_style(old_name, new_name, description)
    return jsonify({'success': success, 'error': None if success else msg})


@app.route('/styles/delete', methods=['POST'])
def delete_style_route():
    name = request.form.get('name', '').strip()
    success, msg = delete_style(name)
    return jsonify({'success': success, 'error': None if success else msg})


@app.route('/properties')
def list_properties():
    return render_template('editor/properties.html', properties=properties, type_labels=PROPERTY_TYPE_LABELS)


@app.route('/properties/add', methods=['POST'])
def add_property_route():
    name = request.form.get('name', '').strip()
    prop_type = request.form.get('type', '')
    description = request.form.get('description', '').strip()
    if not name:
        return jsonify({'success': False, 'error': 'Название свойства не может быть пустым'})
    if prop_type in ('real', 'int'):
        try:
            rmin = float(request.form.get('range_min', ''))
            rmax = float(request.form.get('range_max', ''))
        except ValueError:
            return jsonify({'success': False, 'error': 'Некорректный диапазон'})
        if rmin > rmax:
            return jsonify({'success': False, 'error': 'Минимум не может быть больше максимума'})
        if prop_type == 'int':
            rmin, rmax = int(rmin), int(rmax)
        success, msg = add_property(name, prop_type, rmin, rmax, description=description)
    elif prop_type == 'enum':
        vals_raw = request.form.get('values', '')
        vals = [v.strip() for v in vals_raw.split(',') if v.strip()]
        if not vals:
            return jsonify({'success': False, 'error': 'Укажите хотя бы одно значение'})
        success, msg = add_property(name, prop_type, values=vals, description=description)
    else:
        return jsonify({'success': False, 'error': 'Некорректный тип свойства'})
    return jsonify({'success': success, 'error': None if success else msg})


@app.route('/properties/update', methods=['POST'])
def update_property_route():
    name = request.form.get('name', '').strip()
    prop_type = request.form.get('type', '')
    description = request.form.get('description', '').strip()
    if prop_type in ('real', 'int'):
        try:
            rmin = float(request.form.get('range_min', ''))
            rmax = float(request.form.get('range_max', ''))
        except ValueError:
            return jsonify({'success': False, 'error': 'Некорректный диапазон'})
        if rmin > rmax:
            return jsonify({'success': False, 'error': 'Минимум не может быть больше максимума'})
        if prop_type == 'int':
            rmin, rmax = int(rmin), int(rmax)
        success, msg = update_property(name, prop_type, rmin, rmax, description=description)
    elif prop_type == 'enum':
        vals_raw = request.form.get('values', '')
        vals = [v.strip() for v in vals_raw.split(',') if v.strip()]
        success, msg = update_property(name, prop_type, values=vals, description=description)
    else:
        return jsonify({'success': False, 'error': 'Некорректный тип свойства'})
    return jsonify({'success': success, 'error': None if success else msg})


@app.route('/properties/delete', methods=['POST'])
def delete_property_route():
    name = request.form.get('name', '').strip()
    success, msg = delete_property(name)
    return jsonify({'success': success, 'error': None if success else msg})


@app.route('/style-values')
def edit_style_values():
    return render_template('editor/style_values.html', styles=styles, properties=properties, style_values=style_values, type_labels=PROPERTY_TYPE_LABELS)


@app.route('/style-values/save', methods=['POST'])
def save_style_value():
    style_name = request.form.get('style_name', '').strip()
    prop_name = request.form.get('prop_name', '').strip()
    ptype = request.form.get('value_type', '')
    if ptype == 'range':
        try:
            vmin = float(request.form.get('range_min', ''))
            vmax = float(request.form.get('range_max', ''))
        except ValueError:
            return jsonify({'success': False, 'error': 'Некорректный диапазон'})
        if vmin > vmax:
            return jsonify({'success': False, 'error': 'Минимум не может быть больше максимума'})
        if properties[prop_name]['type'] == 'int':
            vmin, vmax = int(vmin), int(vmax)
        value_data = {'type': 'range', 'min': vmin, 'max': vmax}
    elif ptype == 'enum_set':
        vals_raw = request.form.get('enum_values', '')
        vals = [v.strip() for v in vals_raw.split(',') if v.strip()]
        if not vals:
            return jsonify({'success': False, 'error': 'Выберите хотя бы одно значение'})
        value_data = {'type': 'enum_set', 'values': vals}
    else:
        return jsonify({'success': False, 'error': 'Некорректный тип значения'})
    success, msg = set_style_value(style_name, prop_name, value_data)
    return jsonify({'success': success, 'error': None if success else msg})


@app.route('/style-values/delete', methods=['POST'])
def delete_style_value_route():
    style_name = request.form.get('style_name', '').strip()
    prop_name = request.form.get('prop_name', '').strip()
    success, msg = delete_style_value(style_name, prop_name)
    return jsonify({'success': success, 'error': None if success else msg})


@app.route('/completeness')
def check_kb_completeness():
    warnings = check_completeness()
    return render_template('editor/completeness.html', warnings=warnings)


@app.route('/classify', methods=['GET', 'POST'])
def classify_route():
    if request.method == 'POST':
        input_data = {}
        for p_name in properties:
            val = request.form.get(p_name, '').strip()
            if val:
                ptype = properties[p_name]['type']
                if ptype == 'real':
                    try:
                        input_data[p_name] = float(val)
                    except ValueError:
                        input_data[p_name] = val
                elif ptype == 'int':
                    try:
                        input_data[p_name] = int(val)
                    except ValueError:
                        input_data[p_name] = val
                else:
                    input_data[p_name] = val

        result = classify(input_data)

        nn_style, nn_proba = nn_clf.predict(input_data)

        session['last_classification'] = {
            'input': input_data,
            'result': {
                'conclusion': result['conclusion'],
                'matched': [{'style_name': m['style_name'], 'match_degree': m['match_degree']} for m in result['matched']],
                'partial': [{'style_name': p['style_name'], 'match_degree': p['match_degree']} for p in result['partial']],
                'mismatched': [{'style_name': m['style_name']} for m in result['mismatched']]
            }
        }
        CLASSIFICATION_HISTORY.append({
            'input': input_data,
            'result': result
        })
        return render_template('result.html', input_data=input_data, result=result,
                               nn_style=nn_style, nn_proba=nn_proba)

    return render_template('classify.html', properties=properties, styles=styles, type_labels=PROPERTY_TYPE_LABELS)


@app.route('/history')
def history():
    return render_template('history.html', history=list(reversed(CLASSIFICATION_HISTORY)))


@app.route('/kb-view')
def kb_view():
    return render_template('kb_view.html', styles=styles, properties=properties, style_values=style_values, type_labels=PROPERTY_TYPE_LABELS)


@app.route('/kb-reset', methods=['POST'])
def kb_reset():
    reset_kb()
    return jsonify({'success': True})


@app.route('/api/classify', methods=['POST'])
def api_classify():
    data = request.get_json()
    if not data:
        return jsonify({'error': 'Нет данных'}), 400
    result = classify(data)
    nn_style, nn_proba = nn_clf.predict(data)
    result['nn_style'] = nn_style
    result['nn_proba'] = nn_proba
    return jsonify(result)


@app.route('/api/styles')
def api_styles():
    return jsonify(list(styles.values()))


@app.route('/api/properties')
def api_properties():
    return jsonify(list(properties.values()))


if __name__ == '__main__':
    app.run(host=HOST, port=PORT, debug=DEBUG)
