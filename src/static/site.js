(() => {
  const reduceMotion = window.matchMedia('(prefers-reduced-motion: reduce)').matches;

  // Motion ideas: React Bits Dot Field, Tilted Card, and scroll reveals.
  // The site uses small native effects because its pages are rendered by Jinja.
  const hero = document.querySelector('.hero');
  if (hero && !reduceMotion && window.matchMedia('(pointer: fine)').matches) {
    const record = hero.querySelector('[data-tilt]');
    let frame = 0;
    hero.addEventListener('pointermove', (event) => {
      if (frame) return;
      frame = requestAnimationFrame(() => {
        const box = hero.getBoundingClientRect();
        const x = (event.clientX - box.left) / box.width - .5;
        const y = (event.clientY - box.top) / box.height - .5;
        hero.style.setProperty('--dot-x', `${x * 24}px`);
        hero.style.setProperty('--dot-y', `${y * 18}px`);
        hero.style.setProperty('--glow-x', `${x * 45}px`);
        hero.style.setProperty('--glow-y', `${y * 30}px`);
        hero.style.setProperty('--court-x', `${x * 23}px`);
        hero.style.setProperty('--court-y', `${y * 20}px`);
        record.style.setProperty('--tilt-y', `${x * 15}deg`);
        record.style.setProperty('--tilt-x', `${-y * 12}deg`);
        frame = 0;
      });
    });
  }

  const reveals = document.querySelectorAll('[data-reveal]');
  if (reveals.length) {
    document.body.classList.add('motion-ready');
    if (reduceMotion || !('IntersectionObserver' in window)) {
      reveals.forEach((element) => element.classList.add('is-visible'));
    } else {
      const observer = new IntersectionObserver((entries) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting) {
            entry.target.classList.add('is-visible');
            observer.unobserve(entry.target);
          }
        });
      }, { threshold: .12 });
      reveals.forEach((element) => observer.observe(element));
      window.addEventListener('scroll', () => {
        const orbit = document.querySelector('.data-orbit');
        if (orbit) orbit.style.setProperty('--orbit-y', `${Math.max(-80, Math.min(80, (orbit.getBoundingClientRect().top - window.innerHeight / 2) * -.08))}px`);
      }, { passive: true });
    }
  }

  const code = document.querySelector('.code-input');
  if (code) code.addEventListener('input', () => {
    code.value = code.value.replace(/\D/g, '').slice(0, 6);
  });

  const resend = document.querySelector('[data-resend]');
  if (resend) {
    let seconds = Number(resend.dataset.wait) || 0;
    if (seconds > 0) {
      const started = Date.now();
      const timer = window.setInterval(() => {
        seconds = Math.max(0, Number(resend.dataset.wait) - Math.floor((Date.now() - started) / 1000));
        resend.textContent = seconds ? `Resend in ${seconds}s` : 'Resend code';
        resend.disabled = seconds > 0;
        if (!seconds) clearInterval(timer);
      }, 1000);
    }
  }
})();
