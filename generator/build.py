#!/usr/bin/env python3
"""Сборка сайта massash.

Что собирается:
  1. Страницы из generator/content/*.yaml (шаблоны generator/templates/*.html).
  2. Общие блоки в ручных страницах: всё между маркерами
         <!-- @block footer -->  ...  <!-- @endblock -->
     заменяется на generator/templates/blocks/footer.html.
     В маркере можно передать параметры: <!-- @block footer reviews_url="#reviews" -->
     Остальной текст ручной страницы не трогается.

Запуск (из корня проекта или из любой папки):
    python generator/build.py --check            проверка: собрать в памяти и сравнить с файлами сайта, ничего не записывает
    python generator/build.py --check --diff     то же + показать отличия построчно
    python generator/build.py --out D:/tmp/site  записать собранные страницы в другую папку (сайт не трогается)
    python generator/build.py                    пересобрать сайт (записывает только изменившиеся файлы)
    python generator/build.py training_osanka    только указанные страницы: имя yaml без .yaml
    python generator/build.py index.html         или путь ручной страницы

Файлы в content/, начинающиеся с "_", — общие данные, а не страницы.
Они доступны во всех шаблонах под своим именем: _crosssell.yaml -> crosssell.
"""
import argparse
import difflib
import glob
import os
import re
import sys

import yaml
from jinja2 import Environment, FileSystemLoader

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(SCRIPT_DIR)
CONTENT_DIR = os.path.join(SCRIPT_DIR, 'content')
TEMPLATE_DIR = os.path.join(SCRIPT_DIR, 'templates')

# Папки, где ручные страницы не ищем
SKIP_DIRS = {'generator', '_archive', '.git', '.claude', '.kilo', '.gigacode', 'assets', 'node_modules'}

# Версия общих файлов стилей, скриптов и иконок сайта (?v=...). Меняйте её после правки
# css/variables.css, css/main.css, css/legal.css, js/main.js или favicon (favicon.svg, favicon-32.png,
# apple-touch-icon.png) — браузеры посетителей загрузят новые файлы.
# build.py проставляет её на всех страницах сайта, включая ручные.
ASSET_VERSION = '2026120404'
ASSET_RE = re.compile(r'(/(?:css/variables\.css|css/main\.css|css/legal\.css|js/main\.js'
                      r'|assets/image/favicon\.svg|assets/image/favicon-32\.png|assets/image/apple-touch-icon\.png)\?v=)\d+')

BLOCK_RE = re.compile(
    r'(<!-- @block (\w+)((?:\s+\w+="[^"]*")*)\s*-->)(.*?)(<!-- @endblock -->)',
    re.DOTALL,
)
PARAM_RE = re.compile(r'(\w+)="([^"]*)"')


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


def rub(n):
    """3500 -> '3 500 ₽' (обычный пробел, как на сайте)."""
    return f'{int(n):,}'.replace(',', ' ') + ' ₽'


def plural(n, forms):
    if n % 10 == 1 and n % 100 != 11:
        return forms[0]
    if 2 <= n % 10 <= 4 and not 12 <= n % 100 <= 14:
        return forms[1]
    return forms[2]


def prepare_services(shared):
    """_services.yaml -> svc (услуга по id) и svc_groups (группы прайса специалиста)."""
    data = shared.get('services')
    if not data:
        return
    groups = data['groups']
    by_id = {}
    for s in data['services']:
        g = groups[s['group']]
        for key in ('price_title', 'price_text', 'cta', 'fact_label'):
            s.setdefault(key, g[key])
        rows = s.get('rows') or data['grids'].get(s.get('grid'), [])
        s['rows'] = rows
        s['has_at'] = any('at' in r for r in rows)
        s['has_home'] = any('home' in r for r in rows)
        s['two_cols'] = s['has_at'] and s['has_home']
        if s.get('on_request') or not rows:
            s['from_text'] = 'по запросу'
        else:
            ref = next((r for r in rows if r.get('time') == '60 мин'), rows[0])
            s['from_price'] = ref.get('at', ref.get('home'))
            # одна цена на все форматы — без «от»
            s['single_price'] = len({r[k] for r in rows for k in ('at', 'home') if k in r}) == 1
            s['from_text'] = ('' if s['single_price'] else 'от ') + rub(s['from_price'])
            s.setdefault('list_duration', ref['time'])
        # подпись под ценой в плитках и карточках: «60 мин · м. Аэропорт»
        if s.get('online'):
            where = data['price_place']['online']
        elif s['has_at']:
            where = data['price_place']['at']
        elif s['has_home']:
            where = data['price_place']['home']
        else:
            where = ''
        if s.get('on_request'):
            s['price_sub'] = s.get('duration', '') if rows else ''
        else:
            s['price_sub'] = ' · '.join(x for x in (s.get('list_duration', ''), where) if x)
        if s.get('place'):
            s['place'] = data['places'][s['place']]
        elif s.get('online'):
            s['place'] = data['places']['online']
        elif s['has_at']:
            s['place'] = data['places']['both']
        else:
            s['place'] = data['places']['home']
        if s['id'] in by_id:
            raise ValueError(f'_services.yaml: id {s["id"]} повторяется')
        by_id[s['id']] = s
    svc_groups = {}
    for key, g in groups.items():
        items = [s for s in data['services'] if s['group'] == key and s.get('pricelist', True)]
        # цена плитки раздела: самая низкая цена 60 мин у специалиста (без онлайн)
        at60 = [r['at'] for s in items if not s.get('online')
                for r in s['rows'] if r.get('time') == '60 мин' and 'at' in r]
        svc_groups[key] = dict(g, key=key, services_list=items,
                               tags=[s for s in items if s.get('tag')],
                               from_text='от ' + rub(min(at60)),
                               price_sub='60 мин · ' + data['price_place']['at'],
                               count_label=f'{len(items)} {plural(len(items), g["count_forms"])}')
    shared['svc'] = by_id
    shared['svc_groups'] = svc_groups


def yaml_pages():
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


def shared_faq_answer(shared, item_id, section=None, lead=None, extra=None, da=None, table=None):
    """Ответ общего вопроса из _faq_shared.yaml.
    Для visit на страницах массажа и реабилитации (группы с table_note: true)
    добавляется текст про массажный стол; table="yes"/"no" включает/выключает его явно.
    lead  — своя фраза страницы перед общим текстом (тогда начальное «Да, » общего текста убирается);
    da="no" — убрать начальное «Да, » без своей фразы;
    extra — своя фраза страницы после общего текста."""
    answer = shared['faq_shared'][item_id]['a']
    if (lead or da == 'no') and answer.startswith('Да, '):
        answer = answer[4].upper() + answer[5:]
    if lead:
        answer = lead + ' ' + answer
    services = shared.get('services') or {}
    group = (services.get('groups') or {}).get(section) or {}
    with_table = group.get('table_note') if table is None else table == 'yes'
    if item_id == 'visit' and with_table:
        answer += ' ' + services['table_note']
    if extra:
        answer += ' ' + extra
    return answer


def expand_shared_faq(data, shared):
    """Строки «- shared: <id>» в списке FAQ страницы -> вопрос и ответ из _faq_shared.yaml.
    Ключи пишутся в обоих вариантах шаблонов: q/a и question/answer."""
    section = None
    if data.get('service') and data['service'] in shared.get('svc', {}):
        section = shared['svc'][data['service']]['group']
    for key in ('faq', 'faqs'):
        items = data.get(key)
        if not items:
            continue
        for i, item in enumerate(items):
            if not isinstance(item, dict) or 'shared' not in item:
                continue
            item_id = item['shared']
            if item_id not in shared.get('faq_shared', {}):
                raise ValueError(f'{data.get("output_path")}: нет вопроса {item_id} в _faq_shared.yaml')
            q = item.get('q') or item.get('question') or shared['faq_shared'][item_id]['q']
            a = shared_faq_answer(shared, item_id, section)
            items[i] = {'q': q, 'a': a, 'question': q, 'answer': a}


def render_yaml_page(env, shared, name):
    data = load_yaml(os.path.join(CONTENT_DIR, f'{name}.yaml'))
    expand_shared_faq(data, shared)
    context = dict(shared)
    context.update(data)
    html = env.get_template(pick_template(data)).render(**context)
    return data['output_path'], html


def hand_pages(generated_paths):
    """Ручные .html-страницы с маркерами @block (кроме страниц из yaml)."""
    found = []
    for dirpath, dirnames, filenames in os.walk(PROJECT_ROOT):
        rel_dir = os.path.relpath(dirpath, PROJECT_ROOT)
        if rel_dir == '.':
            dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for fn in filenames:
            if not fn.endswith('.html'):
                continue
            rel = os.path.normpath(os.path.join(rel_dir, fn)).replace('\\', '/')
            if rel in generated_paths:
                continue
            text = read_file(os.path.join(PROJECT_ROOT, rel))
            if text and ('<!-- @block ' in text or ASSET_RE.search(text)):
                found.append(rel)
    return sorted(found)


def render_hand_page(env, shared, rel_path):
    html = read_file(os.path.join(PROJECT_ROOT, rel_path))

    def replace(m):
        name, params = m.group(2), dict(PARAM_RE.findall(m.group(3)))
        context = dict(shared)
        context.update(params)
        block = env.get_template(f'blocks/{name}.html').render(**context).strip('\n')
        return f'{m.group(1)}\n{block}\n{m.group(5)}'

    return rel_path, BLOCK_RE.sub(replace, html)


def set_asset_version(html):
    return ASSET_RE.sub(lambda m: m.group(1) + ASSET_VERSION, html)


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
    ap = argparse.ArgumentParser(description='Сборка сайта massash')
    ap.add_argument('pages', nargs='*', help='имена yaml без .yaml или пути ручных страниц (по умолчанию всё)')
    ap.add_argument('--check', action='store_true', help='только сравнить с сайтом, ничего не записывать')
    ap.add_argument('--diff', action='store_true', help='вместе с --check: показать отличия')
    ap.add_argument('--out', help='записать результат в эту папку вместо сайта')
    args = ap.parse_args()

    env = Environment(loader=FileSystemLoader(TEMPLATE_DIR), autoescape=False)
    env.filters['rub'] = rub
    shared = load_shared()
    env.globals['shared_faq_answer'] = lambda item_id, **kw: shared_faq_answer(shared, item_id, **kw)
    prepare_services(shared)
    shared['asset_version'] = ASSET_VERSION

    all_yaml = yaml_pages()
    generated_paths = {load_yaml(os.path.join(CONTENT_DIR, f'{n}.yaml'))['output_path'] for n in all_yaml}
    if args.pages:
        names = [p for p in args.pages if not p.endswith('.html')]
        hands = [p.replace('\\', '/') for p in args.pages if p.endswith('.html')]
    else:
        names = all_yaml
        hands = hand_pages(generated_paths)

    jobs = [render_yaml_page(env, shared, n) for n in names]
    jobs += [render_hand_page(env, shared, p) for p in hands]
    jobs = [(p, set_asset_version(h)) for p, h in jobs]

    same, changed, written = [], [], []
    for rel_path, html in jobs:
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
    total = f'{len(jobs)} страниц ({len(names)} из yaml, {len(hands)} ручных с блоками)'
    if args.check:
        print(f'Проверка: {total}, совпадают {len(same)}, отличаются {len(changed)}')
        for p in changed:
            print(f'  отличается: {p}')
        sys.exit(1 if changed else 0)
    target = os.path.abspath(args.out) if args.out else PROJECT_ROOT
    print(f'Собрано {total}. Записано {len(written)} файлов в {target}')
    for p in written:
        print(f'  {p}')


if __name__ == '__main__':
    main()
