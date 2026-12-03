/* Motor común de animación — CAI Launch. GSAP + ScrollTrigger + SplitText + Lenis. */
(function () {
  var RM = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  window.__RM = RM;
  gsap.registerPlugin(ScrollTrigger, SplitText);

  var lenis = null;
  if (!RM && window.Lenis) {
    lenis = new Lenis({ lerp: 0.11 });
    lenis.on('scroll', ScrollTrigger.update);
    gsap.ticker.add(function (t) { lenis.raf(t * 1000); });
    gsap.ticker.lagSmoothing(0);
  }
  window.__lenis = lenis;

  // Enlaces internos con desplazamiento suave
  document.querySelectorAll('a[href^="#"]').forEach(function (a) {
    a.addEventListener('click', function (e) {
      var id = a.getAttribute('href');
      if (id.length < 2) return;
      var t = document.querySelector(id);
      if (!t) return;
      e.preventDefault();
      if (lenis) lenis.scrollTo(t, { offset: -72, duration: 1.2 }); else t.scrollIntoView();
    });
  });

  // Barra de progreso de lectura
  var bar = document.querySelector('.progress');
  if (bar) gsap.to(bar, { scaleX: 1, ease: 'none', scrollTrigger: { start: 0, end: 'max', scrub: 0.3 } });

  // Navegación compacta al bajar
  var nav = document.querySelector('.nav');
  if (nav) ScrollTrigger.create({ start: 40, onEnter: function () { nav.classList.add('scrolled'); }, onLeaveBack: function () { nav.classList.remove('scrolled'); } });

  // Botón flotante de WhatsApp: aparece después del inicio
  var fab = document.querySelector('.fab');
  if (fab) ScrollTrigger.create({ start: function () { return window.innerHeight * 0.7; }, onEnter: function () { fab.classList.add('on'); }, onLeaveBack: function () { fab.classList.remove('on'); } });

  // Títulos: palabra por palabra desde el desenfoque
  document.fonts.ready.then(function () {
    if (!RM) {
      document.querySelectorAll('[data-split]').forEach(function (el) {
        // Separación propia en palabras: conserva los espacios en cualquier navegador
        var txt = el.textContent.replace(/\s+/g, ' ').trim(), words = [];
        el.setAttribute('aria-label', txt); el.textContent = '';
        txt.split(' ').forEach(function (w, i) {
          var sp = document.createElement('span'); sp.className = 'sw'; sp.setAttribute('aria-hidden', 'true');
          sp.style.display = 'inline-block'; sp.style.marginRight = '.26em'; sp.textContent = w; el.appendChild(sp); words.push(sp);
          el.appendChild(document.createTextNode('\u200B'));
        });
        gsap.from(words, {
          opacity: 0, filter: 'blur(10px)', yPercent: 35, stagger: 0.055, duration: 0.95, ease: 'power3.out',
          scrollTrigger: { trigger: el, start: 'top 86%' }
        });
      });
    }
    ScrollTrigger.refresh();
  });

  // Secciones fijas por pasos: en escritorio se fijan; en celular quedan apiladas
  var mm = gsap.matchMedia();
  mm.add('(min-width: 900px) and (prefers-reduced-motion: no-preference)', function () {
    document.querySelectorAll('[data-steps]').forEach(function (sec) {
      sec.classList.remove('flat');
      var st = Array.prototype.slice.call(sec.querySelectorAll('.st'));
      var n = st.length, cur = -1;
      var set = function (i) {
        if (i === cur) return; cur = i;
        sec.dataset.k = i;
        st.forEach(function (s, j) { s.classList.toggle('on', j === i); s.classList.toggle('done', j < i); });
        sec.dispatchEvent(new CustomEvent('step', { detail: i }));
      };
      set(0);
      ScrollTrigger.create({
        trigger: sec.querySelector('.pin'), start: 'top top', end: '+=' + (n * 75) + '%', pin: true, scrub: true,
        onUpdate: function (s) {
          sec.dispatchEvent(new CustomEvent('prog', { detail: s.progress }));
          set(Math.min(n - 1, Math.floor(s.progress * n * 0.9999)));
        }
      });
    });
    return function () { document.querySelectorAll('[data-steps]').forEach(function (sec) { sec.classList.add('flat'); }); };
  });
  mm.add('(max-width: 899px), (prefers-reduced-motion: reduce)', function () {
    document.querySelectorAll('[data-steps]').forEach(function (sec) {
      sec.classList.add('flat');
      sec.querySelectorAll('.st').forEach(function (s) { s.classList.add('on'); });
      setTimeout(function(){ sec.dispatchEvent(new CustomEvent('flat')); }, 0);
    });
  });

  // Dentro de un marco (página de propuesta): los enlaces externos abren afuera
  if (window.self !== window.top) {
    document.querySelectorAll('a[href^="http"], a[href^="mailto:"], a[href^="tel:"]').forEach(function (a) { a.target = '_blank'; a.rel = 'noopener'; });
  }

  // Animaciones de las secciones de abajo
  if (!RM) document.fonts.ready.then(function () {
    var up = function (sel, o) {
      document.querySelectorAll(sel).forEach(function (el) {
        gsap.from(el, Object.assign({ y: 26, opacity: 0, duration: 1, ease: 'power3.out', scrollTrigger: { trigger: el, start: 'top 88%' } }, o || {}));
      });
    };
    // Rótulos: se destapan de izquierda a derecha
    document.querySelectorAll('.sec .kicker, .sig .kicker, .hz .kicker, .lift .kicker, .cons .kicker, .loan .kicker').forEach(function (el) {
      gsap.fromTo(el, { clipPath: 'inset(0 100% 0 0)' }, { clipPath: 'inset(0 0% 0 0)', duration: 1.1, ease: 'power3.inOut', scrollTrigger: { trigger: el, start: 'top 90%' } });
    });
    up('.sec .lead, .hz .lead, .loan .lead', { delay: .15 });
    // Franja de datos: entra en cascada con una línea que se dibuja
    var facts = document.querySelector('.facts');
    if (facts) {
      var rule = document.createElement('i');
      rule.setAttribute('aria-hidden', 'true');
      rule.style.cssText = 'position:absolute;left:0;right:0;top:-1px;height:1px;background:var(--accent);transform-origin:0 50%;transform:scaleX(0)';
      facts.style.position = 'relative'; facts.appendChild(rule);
      var tl = gsap.timeline({ scrollTrigger: { trigger: facts, start: 'top 90%' } });
      tl.to(rule, { scaleX: 1, duration: 1.2, ease: 'expo.inOut' })
        .from(facts.querySelectorAll('.fact'), { y: 22, opacity: 0, stagger: .09, duration: .8, ease: 'power3.out' }, .25)
        .to(rule, { opacity: 0, duration: .8 }, 1.4);
    }
    // Buscador: la caja crece y los atajos saltan
    var search = document.querySelector('.search');
    if (search) {
      gsap.from(search.querySelector('input'), { scaleX: .82, opacity: 0, transformOrigin: '0 50%', duration: 1.1, ease: 'expo.out', scrollTrigger: { trigger: search, start: 'top 88%' } });
      gsap.from(search.querySelectorAll('.chip'), { scale: .5, opacity: 0, stagger: .06, duration: .6, ease: 'back.out(2.4)', delay: .3, scrollTrigger: { trigger: search, start: 'top 88%' } });
    }
    // Grupos de trámites: la línea se dibuja y los ítems entran uno por uno
    document.querySelectorAll('.tg').forEach(function (g, gi) {
      var h = g.querySelector('h3'), lis = g.querySelectorAll('li');
      var t = gsap.timeline({ scrollTrigger: { trigger: g, start: 'top 86%' }, delay: (gi % 4) * .08 });
      t.from(h, { clipPath: 'inset(0 100% 0 0)', duration: .9, ease: 'power3.inOut' })
       .from(lis, { x: -18, opacity: 0, stagger: .045, duration: .55, ease: 'power2.out' }, .35);
    });
    // Tarjetas: suben con un leve giro, en tanda
    ScrollTrigger.batch('.card, .pcard, .pc, .brows li', {
      start: 'top 88%',
      onEnter: function (els) { gsap.fromTo(els, { y: 60, opacity: 0, rotateX: -12, transformPerspective: 900 }, { y: 0, opacity: 1, rotateX: 0, stagger: .1, duration: 1.1, ease: 'expo.out', overwrite: true }); }
    });
    gsap.set('.card, .pcard, .pc, .brows li', { opacity: 0 });
    // Contacto: la dirección se destapa línea por línea
    document.querySelectorAll('.addr').forEach(function (el) {
      var s = new SplitText(el, { type: 'lines', mask: 'lines', aria: 'auto' });
      gsap.from(s.lines, { yPercent: 110, duration: 1.2, stagger: .12, ease: 'expo.out', scrollTrigger: { trigger: el, start: 'top 88%' } });
    });
    ScrollTrigger.batch('.hours tr, .clist li', {
      start: 'top 92%',
      onEnter: function (els) { gsap.fromTo(els, { x: 24, opacity: 0 }, { x: 0, opacity: 1, stagger: .07, duration: .7, ease: 'power3.out', overwrite: true }); }
    });
    gsap.set('.hours tr, .clist li', { opacity: 0 });
    up('#contacto .row, .people + *, .t-empty', { delay: .2 });
    // Pie: el nombre entra cuando aparece
    up('.foot .wrap > *', { y: 14, stagger: .1 });
    // Elementos grandes con un poco de profundidad al bajar
    [['.paper', -6], ['.bld', -8], ['.panel', -6], ['.path-wrap', -4]].forEach(function (p) {
      var el = document.querySelector(p[0]);
      if (el) gsap.fromTo(el, { yPercent: -p[1] }, { yPercent: p[1], ease: 'none', scrollTrigger: { trigger: el, start: 'top bottom', end: 'bottom top', scrub: true } });
    });
    // Botones que se acercan al cursor (solo con mouse)
    if (window.matchMedia('(hover: hover) and (pointer: fine)').matches) {
      document.querySelectorAll('.btn, .fab').forEach(function (b) {
        var xt = gsap.quickTo(b, 'x', { duration: .5, ease: 'power3.out' }), yt = gsap.quickTo(b, 'y', { duration: .5, ease: 'power3.out' });
        b.addEventListener('mousemove', function (e) { var r = b.getBoundingClientRect(); xt((e.clientX - r.left - r.width / 2) * .25); yt((e.clientY - r.top - r.height / 2) * .35); });
        b.addEventListener('mouseleave', function () { xt(0); yt(0); });
      });
    }
    ScrollTrigger.refresh();
  });


  // 3D diferido: se carga después del contenido o con la primera interacción
  (function () {
    if (!document.querySelector('[data-o3d]')) return;
    var meta = document.querySelector('meta[name="o3d-src"]');
    var src = meta ? meta.content : '../assets/js/obj3d.js', done = false;
    function go() {
      if (done) return; done = true;
      var s = document.createElement('script'); s.src = src; s.async = true; document.head.appendChild(s);
    }
    ['pointerdown', 'pointermove', 'keydown', 'wheel', 'touchstart', 'scroll'].forEach(function (e) { addEventListener(e, go, { once: true, passive: true }); });
    addEventListener('load', function () { setTimeout(go, 9000); });
  })();

  // Movimientos sutiles sobre lo que ya existe
  if (!window.__RM && window.gsap) {
    document.querySelectorAll('[data-float]').forEach(function (el, i) {
      gsap.to(el, { y: -6, duration: 3.2 + (i % 3) * 0.4, ease: 'sine.inOut', yoyo: true, repeat: -1, delay: i * 0.3 });
    });
    if (matchMedia('(hover: hover) and (pointer: fine)').matches) {
      document.querySelectorAll('.card, .pcard, .pc, .tg, .stop, .dev, .fact').forEach(function (el) {
        el.style.transformStyle = 'preserve-3d';
        el.addEventListener('pointermove', function (e) {
          var r = el.getBoundingClientRect(), x = (e.clientX - r.left) / r.width - 0.5, y = (e.clientY - r.top) / r.height - 0.5;
          gsap.to(el, { rotationY: x * 4, rotationX: -y * 4, transformPerspective: 900, duration: 0.6, ease: 'power3.out' });
        });
        el.addEventListener('pointerleave', function () { gsap.to(el, { rotationY: 0, rotationX: 0, duration: 0.8, ease: 'power3.out' }); });
      });
    }
    document.querySelectorAll('.kicker').forEach(function (k) {
      gsap.fromTo(k, { letterSpacing: '0.02em' }, { letterSpacing: '0.08em', ease: 'none', scrollTrigger: { trigger: k, start: 'top 90%', end: 'top 40%', scrub: true } });
    });
  }

  // Recorrido automático (para la página de propuesta): ?tour=1
  if (lenis && /[?&]tour=1/.test(location.search)) {
    var stopped = false, timers = [];
    var later = function (fn, ms) { timers.push(setTimeout(fn, ms)); };
    var halt = function () {
      stopped = true; timers.forEach(clearTimeout); timers = [];
      lenis.scrollTo(lenis.scroll, { immediate: true, force: true });
      try { window.parent.postMessage({ tour: 'stopped' }, '*'); } catch (e) {}
    };
    var loop = function () {
      if (stopped) return;
      var max = document.documentElement.scrollHeight - window.innerHeight;
      var speed = window.innerWidth < 700 ? 300 : 420;
      lenis.scrollTo(max, { duration: Math.max(8, max / speed), easing: function (t) { return t; }, force: true,
        onComplete: function () {
          if (stopped) return;
          later(function () { lenis.scrollTo(0, { duration: 2.2, force: true }); later(loop, 3600); }, 2200);
        } });
    };
    ['wheel', 'touchstart', 'keydown', 'mousedown'].forEach(function (ev) { window.addEventListener(ev, function () { if (!stopped) halt(); }, { passive: true }); });
    window.addEventListener('message', function (e) {
      if (!e.data || !e.data.tour) return;
      if (e.data.tour === 'stop' && !stopped) halt();
      if (e.data.tour === 'play' && stopped) { stopped = false; loop(); }
    });
    later(loop, 3000);
  }

  // Buscador de trámites
  var q = document.querySelector('#q');
  if (q) {
    var items = Array.prototype.slice.call(document.querySelectorAll('[data-t]'));
    var groups = Array.prototype.slice.call(document.querySelectorAll('.tg'));
    var empty = document.querySelector('.t-empty');
    var ew = empty && empty.querySelector('a');
    var norm = function (s) { return s.toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, ''); };
    var run = function () {
      var n = norm(q.value.trim()), any = 0;
      items.forEach(function (i) { var m = !n || norm(i.dataset.t).indexOf(n) > -1; i.hidden = !m; if (m) any++; });
      groups.forEach(function (g) { g.hidden = !g.querySelector('[data-t]:not([hidden])'); });
      if (empty) empty.hidden = any > 0;
      if (ew) ew.href = ew.dataset.base + encodeURIComponent('Hola, quisiera consultar por: ' + q.value.trim());
      ScrollTrigger.refresh();
    };
    q.addEventListener('input', run);
    document.querySelectorAll('.chip[data-q]').forEach(function (c) {
      c.addEventListener('click', function () {
        q.value = c.dataset.q; run();
        document.querySelectorAll('.chip[data-q]').forEach(function (x) { x.setAttribute('aria-pressed', String(x === c)); });
      });
    });
  }
})();
