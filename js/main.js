/* ── COOKIE BANNER ── */
(function () {
  var KEY = 'massash_cookie_ok';
  try {
    if (localStorage.getItem(KEY) === '1') return;
  } catch (e) { /* storage unavailable: show banner */ }
  function initCookieBanner() {
    if (document.querySelector('.cookie-banner')) return;
    var bar = document.createElement('div');
    bar.className = 'cookie-banner';
    bar.setAttribute('role', 'region');
    bar.setAttribute('aria-label', 'Уведомление о cookie');
    bar.innerHTML = '<p class="cookie-banner-text">Сайт использует файлы cookie и Яндекс Метрику для статистики посещений. Подробнее в <a href="/privacy.html">Политике конфиденциальности</a>.</p>' +
      '<button type="button" class="cookie-banner-btn">Хорошо</button>';
    // Пока плашка видна, отступ снизу на её высоту, чтобы она не перекрывала контент
    function padBody() {
      var bottom = parseFloat(getComputedStyle(bar).bottom) || 0;
      document.body.style.paddingBottom = (bar.offsetHeight + bottom) + 'px';
    }
    bar.querySelector('.cookie-banner-btn').addEventListener('click', function () {
      try { localStorage.setItem(KEY, '1'); } catch (e) { /* just hide */ }
      window.removeEventListener('resize', padBody);
      document.body.style.paddingBottom = '';
      if (bar.parentNode) bar.parentNode.removeChild(bar);
    });
    document.body.appendChild(bar);
    padBody();
    window.addEventListener('resize', padBody);
  }
  if (document.readyState === 'loading') {
    document.addEventListener('DOMContentLoaded', initCookieBanner);
  } else {
    initCookieBanner();
  }
})();

// Reviews carousel
(function() {
  const track = document.getElementById('reviews-track');
  if (!track) return;
  const cards = track.querySelectorAll('.review-card');
  const total = cards.length;
  let idx = 0;

  function isMobile() { return window.innerWidth <= 768; }

  function getCardWidth() {
    const wrap = track.parentElement;
    if (isMobile()) return wrap.offsetWidth;
    const gap = 20;
    return (wrap.offsetWidth - gap * 2) / 3;
  }

  function update() {
    const w = getCardWidth();
    if (isMobile()) {
      cards.forEach(c => { c.style.width = w + 'px'; c.style.flexBasis = w + 'px'; });
      track.style.transform = `translateX(-${idx * w}px)`;
    } else {
      cards.forEach(c => { c.style.width = ''; c.style.flexBasis = ''; });
      track.style.transform = `translateX(-${idx * (w + 20)}px)`;
    }
    updateDots();
  }

  const prevBtn = document.getElementById('rev-prev');
  const nextBtn = document.getElementById('rev-next');
  if (prevBtn) prevBtn.addEventListener('click', () => {
    if (idx > 0) { idx--; update(); }
  });
  if (nextBtn) nextBtn.addEventListener('click', () => {
    const visible = isMobile() ? 1 : 3;
    if (idx < total - visible) { idx++; update(); }
  });

  window.addEventListener('resize', () => {
    const visible = isMobile() ? 1 : 3;
    idx = Math.min(idx, Math.max(0, total - visible));
    rebuildDots();
    update();
  });

  // Dots
  let dotsContainer = null;

  function rebuildDots() {
    if (!isMobile()) {
      if (dotsContainer) { dotsContainer.remove(); dotsContainer = null; }
      return;
    }
    if (!dotsContainer) {
      dotsContainer = document.createElement('div');
      dotsContainer.className = 'reviews-dots';
      track.parentElement.insertAdjacentElement('afterend', dotsContainer);
    }
    dotsContainer.innerHTML = '';
    for (let i = 0; i < total; i++) {
      const dot = document.createElement('button');
      dot.className = 'reviews-dot' + (i === idx ? ' active' : '');
      dot.setAttribute('aria-label', 'Отзыв ' + (i + 1));
      (function(i) {
        dot.addEventListener('click', () => { idx = i; update(); });
      })(i);
      dotsContainer.appendChild(dot);
    }
  }

  function updateDots() {
    if (!dotsContainer) return;
    dotsContainer.querySelectorAll('.reviews-dot').forEach((d, i) => {
      d.classList.toggle('active', i === idx);
    });
  }

  // Touch/swipe
  let touchStartX = 0;
  track.addEventListener('touchstart', e => {
    touchStartX = e.touches[0].clientX;
  }, { passive: true });
  track.addEventListener('touchend', e => {
    if (!isMobile()) return;
    const delta = touchStartX - e.changedTouches[0].clientX;
    if (Math.abs(delta) < 40) return;
    if (delta > 0 && idx < total - 1) { idx++; update(); }
    else if (delta < 0 && idx > 0) { idx--; update(); }
  });

  rebuildDots();
  update();
})();

// «Читать полностью» у отзывов
(function () {
  function toggleReview(btn) {
    var text = btn.previousElementSibling;
    var isExpanded = text.style.webkitLineClamp === 'unset';
    text.style.webkitLineClamp = isExpanded ? '4' : 'unset';
    text.style.overflow = isExpanded ? 'hidden' : 'visible';
    btn.textContent = isExpanded ? 'Читать полностью →' : 'Свернуть ↑';
  }
  document.querySelectorAll('.review-text').forEach(function (el) {
    var btn = document.createElement('button');
    btn.textContent = 'Читать полностью →';
    btn.addEventListener('click', function () { toggleReview(btn); });
    btn.style.cssText = 'font-size:0.8rem;color:#2d6a4f;cursor:pointer;background:none;border:none;padding:4px 0;display:block;margin-top:6px;';
    el.parentNode.insertBefore(btn, el.nextSibling);
  });
})();

/* ── МЕНЮ: бургер (≤768) и подменю «Услуги» ──
   Раздел страницы (класс active) задаёт шапка, скрипт его не меняет.
   Подменю: на десктопе открывается наведением (CSS) и кликом/Enter/пробелом (класс open). */
(function () {
  var nav = document.querySelector('.nav-links');
  if (!nav) return;
  var burger = document.querySelector('.burger-btn');
  var dd = nav.querySelector('.nav-dropdown');
  var toggle = dd && dd.querySelector('.nav-dropdown-toggle');
  var mobile = window.matchMedia('(max-width: 768px)');

  function isSubOpen() { return !!dd && dd.classList.contains('open'); }
  function setSub(open) {
    if (!dd) return;
    dd.classList.toggle('open', open);
    toggle.setAttribute('aria-expanded', open ? 'true' : 'false');
  }
  function isNavOpen() { return nav.classList.contains('open'); }
  function setNav(open) {
    nav.classList.toggle('open', open);
    if (burger) burger.setAttribute('aria-expanded', open ? 'true' : 'false');
    if (!open) setSub(false);
  }

  if (burger) burger.addEventListener('click', function () { setNav(!isNavOpen()); });

  if (toggle) {
    toggle.addEventListener('click', function (e) {
      e.preventDefault();
      setSub(!isSubOpen());
    });
    // пробел у ссылки сам клик не даёт и прокручивает страницу
    toggle.addEventListener('keydown', function (e) {
      if (e.key === ' ' || e.key === 'Spacebar') { e.preventDefault(); setSub(!isSubOpen()); }
    });
    // десктоп: открытое кликом подменю закрывается, когда мышь ушла, как при наведении
    dd.addEventListener('mouseleave', function () { if (!mobile.matches) setSub(false); });
    // фокус ушёл из подменю (Tab) — закрыть
    dd.addEventListener('focusout', function (e) {
      if (e.relatedTarget && !dd.contains(e.relatedTarget)) setSub(false);
    });
  }

  // выбор пункта меню закрывает меню
  nav.addEventListener('click', function (e) {
    var a = e.target.closest('a');
    if (a && a !== toggle) setNav(false);
  });

  // тап или клик вне меню
  document.addEventListener('click', function (e) {
    if (!isNavOpen() && !isSubOpen()) return;
    if (nav.contains(e.target) || (burger && burger.contains(e.target))) return;
    setNav(false);
  });

  // Esc: сначала подменю, затем бургер
  document.addEventListener('keydown', function (e) {
    if (e.key !== 'Escape' && e.key !== 'Esc') return;
    if (isSubOpen()) { setSub(false); toggle.focus(); }
    else if (isNavOpen()) { setNav(false); if (burger) burger.focus(); }
  });

  // переход через 768 px — всё закрыть
  var onBreakpoint = function () { setNav(false); };
  if (mobile.addEventListener) mobile.addEventListener('change', onBreakpoint);
  else if (mobile.addListener) mobile.addListener(onBreakpoint);
})();

/* ── FAQ, прайс специалиста, кнопки прокрутки, лайтбокс (делегирование) ── */
(function () {
  // FAQ страниц услуг: открыт один ответ
  function toggleFaq(btn) {
    var item = btn.closest('.faq-item');
    var wrap = item.querySelector('.faq-a-wrap');
    var isOpen = item.classList.contains('open');
    document.querySelectorAll('.faq-item.open').forEach(function (el) {
      el.classList.remove('open');
      el.querySelector('.faq-a-wrap').style.maxHeight = '0';
      var q = el.querySelector('.faq-q');
      if (q) q.setAttribute('aria-expanded', 'false');
    });
    if (!isOpen) {
      item.classList.add('open');
      wrap.style.maxHeight = wrap.scrollHeight + 'px';
      btn.setAttribute('aria-expanded', 'true');
    }
  }
  // открыт/закрыт по классу .open у родителя
  function toggleOpen(btn, parentSel) {
    var box = btn.closest(parentSel);
    btn.setAttribute('aria-expanded', box.classList.toggle('open') ? 'true' : 'false');
  }

  // начальное состояние aria-expanded
  [['.faq-q', '.faq-item'], ['.sp-faq-q', '.sp-faq-item'], ['.sp-svc-group-header', '.sp-svc-group']].forEach(function (p) {
    document.querySelectorAll(p[0]).forEach(function (btn) {
      var box = btn.closest(p[1]);
      if (box) btn.setAttribute('aria-expanded', box.classList.contains('open') ? 'true' : 'false');
    });
  });

  var lightbox = document.getElementById('lightbox');
  var lightboxImg = document.getElementById('lightbox-img');
  function openLightbox(src) {
    lightboxImg.src = src;
    lightbox.classList.add('open');
    document.body.style.overflow = 'hidden';
  }
  function closeLightbox() {
    lightbox.classList.remove('open');
    document.body.style.overflow = '';
  }

  document.addEventListener('click', function (e) {
    var t = e.target;
    var el;
    if ((el = t.closest('.faq-q'))) { toggleFaq(el); return; }
    if ((el = t.closest('.sp-faq-q'))) { toggleOpen(el, '.sp-faq-item'); return; }
    if ((el = t.closest('.sp-svc-group-header'))) { toggleOpen(el, '.sp-svc-group'); return; }
    if ((el = t.closest('[data-scroll-to]'))) {
      // кнопка «Записаться», «Как проходит» и др.: плавная прокрутка к секции без смены адреса
      var target = document.getElementById(el.getAttribute('data-scroll-to'));
      if (target) { e.preventDefault(); target.scrollIntoView({ behavior: 'smooth' }); }
      return;
    }
    if (lightbox) {
      if ((el = t.closest('[data-lightbox]'))) { openLightbox(el.getAttribute('data-lightbox')); return; }
      // клик по фону или по × закрывает, по самой картинке — нет
      if (lightbox.contains(t) && t !== lightboxImg) closeLightbox();
    }
  });

  if (lightbox) {
    document.addEventListener('keydown', function (e) {
      if ((e.key === 'Escape' || e.key === 'Esc') && lightbox.classList.contains('open')) closeLightbox();
    });
  }
})();