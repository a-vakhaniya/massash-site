#!/usr/bin/env python3
"""Сборка страниц massash из generator/content/*.yaml.

Запуск (из корня проекта или из любой папки):
    python generator/build.py --check            проверка: собрать в памяти и сравнить с файлами сайта, ничего не записывает
    python generator/build.py --check --diff     то же + показать отличия построчно
    python generator/build.py --out D:/tmp/site  записать собранные страницы в другую папку (сайт не трогается)
    python generator/build.py                    пересобрать страницы сайта (записывает только изменившиеся файлы)
    python generator/build.py training_osanka    только одна страница (можно несколько имён, с любым режимом)

Файлы в content/, начинающиеся с "_", — общие данные, а не страницы.
Они доступны во всех шаблонах под своим именем: _crosssell_tags.yaml -> crosssell_tags.
"""
import argparse
import difflib
import glob
import os
import sys

import yaml
from jinja2 import Environment, FileSystemLoader

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(SCRIPT_DIR)
CONTENT_DIR = os.path.join(SCRIPT_DIR, 'content')
TEMPLATE_DIR = os.path.join(SCRIPT_DIR, 'templates')


def load_yaml(path):
    with open(path, 'r', encoding='utf-8') as f:
        return yaml.safe_load(f) or {}


def load_shared():
    """Общие данные: content/_имя.yaml -> переменная имя."""
    shared = {}
    for path in sorted(glob.glob(os.path.join(CONTENT_DIR, '_*.yaml'))):
        name = os.path.splitext(os.path.basename(path))[0].lstrip('_')
        shared[name] = load_yaml(path)
    return shared


def page_names():
    names = []
    for path in sorted(glob.glob(os.path.join(CONTENT_DIR, '*.yaml'))):
        name = os.path.splitext(os.path.basename(path))[0]
        if not name.startswith('_'):
            names.append(name)
    return names


def pick_template(data):
    if data.get('template'):
        return data['template']
    section = data.get('section', '')
    if section == 'rehab':
        return 'rehab_service.html'
    if section == 'training':
        return 'training_service.html'
    return 'service.html'


def render(env, shared, name):
    data = load_yaml(os.path.join(CONTENT_DIR, f'{name}.yaml'))
    context = dict(shared)
    context.update(data)
    html = env.get_template(pick_template(data)).render(**context)
    return data['output_path'], html


def write_file(path, html):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    # newline='' — пишем \n как есть, без замены на \r\n в Windows
    with open(path, 'w', encoding='utf-8', newline='') as f:
        f.write(html)


def read_file(path):
    if not os.path.exists(path):
        return None
    with open(path, 'r', encoding='utf-8', newline='') as f:
        return f.read()


def main():
    ap = argparse.ArgumentParser(description='Сборка страниц massash')
    ap.add_argument('pages', nargs='*', help='имена yaml без .yaml (по умолчанию все)')
    ap.add_argument('--check', action='store_true', help='только сравнить с сайтом, ничего не записывать')
    ap.add_argument('--diff', action='store_true', help='вместе с --check: показать отличия')
    ap.add_argument('--out', help='записать результат в эту папку вместо сайта')
    args = ap.parse_args()

    env = Environment(loader=FileSystemLoader(TEMPLATE_DIR), autoescape=False)
    shared = load_shared()
    names = args.pages or page_names()

    same, changed, written = [], [], []
    for name in names:
        rel_path, html = render(env, shared, name)
        site_path = os.path.join(PROJECT_ROOT, rel_path)
        current = read_file(site_path)

        if current == html:
            same.append(rel_path)
        else:
            changed.append(rel_path)
            if args.check and args.diff:
                old = (current or '').splitlines()
                new = html.splitlines()
                print(f'\n===== {rel_path}')
                for line in difflib.unified_diff(old, new, 'сайт', 'сборка', lineterm='', n=1):
                    print(line)

        if args.check:
            continue
        if args.out:
            write_file(os.path.join(os.path.abspath(args.out), rel_path), html)
            written.append(rel_path)
        elif current != html:
            write_file(site_path, html)
            written.append(rel_path)

    print()
    if args.check:
        print(f'Проверка: {len(names)} страниц, совпадают {len(same)}, отличаются {len(changed)}')
        for p in changed:
            print(f'  отличается: {p}')
        sys.exit(1 if changed else 0)
    target = os.path.abspath(args.out) if args.out else PROJECT_ROOT
    print(f'Записано {len(written)} файлов в {target}; без изменений: {len(same) if not args.out else 0}')
    for p in written:
        print(f'  {p}')


if __name__ == '__main__':
    main()
