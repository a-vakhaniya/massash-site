# CLAUDE.md — massash-site

## Эталонный файл
massage/klassicheskiy/index.html — эталон дизайна и структуры.
Новые страницы создаются через генератор (generator/), не копированием вручную.

## Сквозные блоки (эталон: massage/klassicheskiy/index.html)
- Хедер — точная копия
- Футер — точная копия
- Блок формы записи — точная копия
- Стили кружков FAQ +/− — точная копия
- Карусель отзывов — точная копия JS и CSS

## Стек и стили
- Цвета (токены в css/main.css, `:root`; в css/variables.css те же цвета под именами `--color-*`):
  фон `--bg` #F9F6F0, поверхность `--surface` #F5F5F5, акцент `--green` #3D7A6B (наведение `--green-dark` #336859),
  второй акцент `--terra` #B5522A, текст `--text` #1C1915, вторичный текст `--muted` #8A7E6F, рамки `--border` #EEEBE7
- Общие стили — только в css/main.css. `<style>` на странице — только для того, что есть лишь на ней.
  Отличия типа страницы — через класс на `<body>` и `:where(.класс)` в конце main.css (раздел «ОТЛИЧИЯ ТИПОВ СТРАНИЦ»)
- Шрифты: serif заголовки, sans-serif текст
- Кружки +/−: стиль из index.html (главная)
- Карусель отзывов: JS из index.html
- Блок контактов: телефон → email → адрес → часы
- Футер: email после телефона

## Мобильная версия (max-width: 768px)
- Карусель — одна карточка, свайп, dots
- FAQ кружки — стиль как на index.html
- Форма — не ломается в колонку

## SEO (обязательно для каждой новой страницы)
- Title: [Услуга] в Москве — [уточнение] | massash
- H1: главный высокочастотный запрос
- Meta description: 150-160 символов
- Canonical: прописать

## Юридический фильтр (Александр не врач)
❌ лечение, диагностика, медицинская помощь
✅ восстановление, коррекция, работа с, снятие, укрепление

## Генератор страниц

### Запуск
python generator/build.py                  пересобрать сайт (пишет только изменившиеся файлы)
python generator/build.py [имя_yaml]       только указанная страница (имя yaml без .yaml)
python generator/build.py --check          проверка: собрать в памяти и сравнить с сайтом, ничего не пишет
python generator/build.py --check --diff   то же + отличия построчно

### Пути — только абсолютные
/css/variables.css, /css/main.css, /js/main.js, /assets/image/favicon.svg

### Фото
Hero (массаж): /assets/image/general/hero.jpg
Методология: /assets/image/services/[раздел]/[название].jpg

### Зафиксированные CSS-стандарты шаблона
.service-zones-inner: display:grid; grid-template-columns:repeat(2,1fr); gap:48px; align-items:stretch
.service-zones-inner > div: display:flex; flex-direction:column
.zones-list: flex:1
.service-zones-h2: min-height:52px
.service-zones-sub: min-height:56px
Hero-фото: object-position: center 30%
НЕ использовать инлайн style= на заголовках в шаблоне
