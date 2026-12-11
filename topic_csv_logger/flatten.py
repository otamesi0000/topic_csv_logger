# SPDX-FileCopyrightText: 2026 Haru Motoyama
# SPDX-License-Identifier: BSD-3-Clause

import json


def flatten(data, prefix=''):
    """入れ子の辞書を {'linear.x': 0.5, ...} のような1段の辞書にする"""
    row = {}
    for key, value in data.items():
        name = prefix + key
        if isinstance(value, dict):
            row.update(flatten(value, name + '.'))
        elif isinstance(value, (list, tuple)):
            row[name] = ' '.join(to_text(v) for v in value)
        else:
            row[name] = value
    return row


def to_text(value):
    """配列の要素を文字列にする（メッセージの配列はJSONにする）"""
    if isinstance(value, dict):
        return json.dumps(value, ensure_ascii=False)
    return str(value)
