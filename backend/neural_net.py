import os
import random
import pickle
import numpy as np
from sklearn.neural_network import MLPClassifier
from sklearn.preprocessing import StandardScaler
from sklearn.model_selection import train_test_split

from knowledge_base import styles, properties, style_values
from models import INITIAL_STYLE_VALUES

MODEL_PATH = os.path.join(os.path.dirname(__file__), 'nn_model.pkl')

STYLE_NAMES = ['Реализм', 'Импрессионизм', 'Экспрессионизм', 'Кубизм', 'Сюрреализм', 'Абстракционизм']

ENUM_CATEGORIES = {
    'Тип форм': ['органические', 'геометрические', 'смешанные'],
    'Тип цветовой палитры': ['монохромная', 'ограниченная', 'широкая', 'контрастная'],
    'Характер мазка': ['гладкий', 'видимый', 'резкий', 'хаотичный']
}

NUMERIC_PROPS = ['Уровень абстракции', 'Цветовая насыщенность', 'Чёткость контуров', 'Сложность композиции']
INT_PROPS = ['Чёткость контуров', 'Сложность композиции']


def _one_hot_encode(category, value):
    cats = ENUM_CATEGORIES[category]
    vec = [0.0] * len(cats)
    if value in cats:
        vec[cats.index(value)] = 1.0
    return vec


def encode_input(input_dict):
    features = []
    for p in NUMERIC_PROPS:
        val = input_dict.get(p, 0.0)
        try:
            val = float(val)
        except (ValueError, TypeError):
            val = 0.0
        pdef = properties.get(p, {})
        pmin = pdef.get('range_min', 0.0)
        pmax = pdef.get('range_max', 1.0)
        if pmax > pmin:
            val = (val - pmin) / (pmax - pmin)
        else:
            val = 0.0
        features.append(max(0.0, min(1.0, val)))
    for enum_name in ENUM_CATEGORIES:
        val = input_dict.get(enum_name, '')
        features.extend(_one_hot_encode(enum_name, val))
    return np.array(features).reshape(1, -1)


def encode_batch(data_list):
    X = []
    for row in data_list:
        X.append(encode_input(row).flatten())
    return np.array(X)


def generate_training_data(n_per_style=500):
    X = []
    y = []
    for style_name in STYLE_NAMES:
        sv = INITIAL_STYLE_VALUES.get(style_name, {})
        for _ in range(n_per_style):
            row = {}
            for pname, pdata in properties.items():
                val_def = sv.get(pname)
                if val_def is None:
                    row[pname] = 0.0
                    continue
                if val_def['type'] == 'range':
                    lo, hi = float(val_def['min']), float(val_def['max'])
                    if pname in INT_PROPS:
                        row[pname] = random.randint(int(lo), int(hi))
                    else:
                        row[pname] = random.uniform(lo, hi)
                elif val_def['type'] == 'enum_set':
                    row[pname] = random.choice(val_def['values'])
            X.append(row)
            y.append(STYLE_NAMES.index(style_name))

    X_enc = encode_batch(X)
    return X_enc, np.array(y)


def generate_negative_samples(n=500):
    X = []
    for _ in range(n):
        row = {}
        for pname, pdata in properties.items():
            if pdata['type'] == 'real':
                row[pname] = random.uniform(pdata['range_min'], pdata['range_max'])
            elif pdata['type'] == 'int':
                row[pname] = random.randint(pdata['range_min'], pdata['range_max'])
            elif pdata['type'] == 'enum':
                row[pname] = random.choice(pdata['values'])
        X.append(row)
    X_enc = encode_batch(X)
    return X_enc


class NeuralNetClassifier:
    def __init__(self):
        self.model = None
        self.scaler = StandardScaler()
        self._fitted = False

    def train(self, n_per_style=500):
        X, y = generate_training_data(n_per_style)
        neg_X = generate_negative_samples(n_per_style)
        neg_y = np.full(neg_X.shape[0], -1)

        X_combined = np.vstack([X, neg_X])
        y_combined = np.append(y, neg_y)

        neg_mask = y_combined == -1
        style_indices = y_combined[~neg_mask]
        rand_neg_labels = np.random.choice(np.unique(style_indices), size=neg_mask.sum())
        y_combined[neg_mask] = rand_neg_labels

        X_scaled = self.scaler.fit_transform(X_combined)
        X_train, X_test, y_train, y_test = train_test_split(
            X_scaled, y_combined, test_size=0.2, random_state=42, stratify=y_combined
        )

        self.model = MLPClassifier(
            hidden_layer_sizes=(64, 64),
            activation='relu',
            solver='adam',
            max_iter=1000,
            random_state=42,
            early_stopping=True,
            validation_fraction=0.1,
            n_iter_no_change=20
        )
        self.model.fit(X_train, y_train)
        self._fitted = True
        train_acc = self.model.score(X_train, y_train)
        test_acc = self.model.score(X_test, y_test)
        return train_acc, test_acc

    def save(self):
        with open(MODEL_PATH, 'wb') as f:
            pickle.dump({
                'model': self.model,
                'scaler': self.scaler
            }, f)

    def load(self):
        if not os.path.exists(MODEL_PATH):
            return False
        with open(MODEL_PATH, 'rb') as f:
            data = pickle.load(f)
        self.model = data['model']
        self.scaler = data['scaler']
        self._fitted = True
        return True

    def load_or_train(self, n_per_style=500):
        if self.load():
            return False, None, None
        train_acc, test_acc = self.train(n_per_style)
        self.save()
        return True, train_acc, test_acc

    def predict(self, input_dict):
        if not self._fitted:
            return None, None
        x = encode_input(input_dict)
        x_scaled = self.scaler.transform(x)
        pred = self.model.predict(x_scaled)[0]
        proba = self.model.predict_proba(x_scaled)[0]
        style_idx = int(pred)
        style_name = STYLE_NAMES[style_idx] if 0 <= style_idx < len(STYLE_NAMES) else 'Неизвестно'
        proba_dict = {}
        for i, sname in enumerate(STYLE_NAMES):
            proba_dict[sname] = round(float(proba[i]), 4)
        return style_name, proba_dict
