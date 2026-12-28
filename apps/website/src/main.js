const preloader = document.querySelector('#preloader');
const dismissPreloader = () => preloader?.classList.add('done');
window.addEventListener('load', dismissPreloader, { once: true });
setTimeout(dismissPreloader, 2200); // Never trap visitors behind the loader.

const year = document.querySelector('#year');
if (year) year.textContent = new Date().getFullYear();

const config = window.SMARTSPEND_CONFIG || {};
const dashboardUrl = config.dashboardUrl || '/app';
const dashboardLink = document.querySelector('#web-app-link');
if (dashboardLink) dashboardLink.href = dashboardUrl;

const revealItems = document.querySelectorAll('.reveal');
if ('IntersectionObserver' in window) {
  const observer = new IntersectionObserver((entries) => {
    entries.forEach((entry) => {
      if (entry.isIntersecting) {
        entry.target.classList.add('visible');
        observer.unobserve(entry.target);
      }
    });
  }, { threshold: 0.12 });
  revealItems.forEach((element) => observer.observe(element));
} else {
  revealItems.forEach((element) => element.classList.add('visible'));
}

const menu = document.querySelector('.menu-toggle');
const nav = document.querySelector('.desktop-nav');
const setMenuOpen = (open) => {
  nav?.classList.toggle('open', open);
  menu?.setAttribute('aria-expanded', String(open));
  menu?.setAttribute('aria-label', open ? 'Close menu' : 'Open menu');
  if (menu) menu.textContent = open ? '×' : '☰';
};
menu?.addEventListener('click', () => setMenuOpen(menu.getAttribute('aria-expanded') !== 'true'));
nav?.querySelectorAll('a').forEach((link) => link.addEventListener('click', () => setMenuOpen(false)));
document.addEventListener('keydown', (event) => {
  if (event.key === 'Escape') {
    setMenuOpen(false);
    closeDashboard();
  }
  if (event.key === 'Tab' && launcher?.classList.contains('open')) {
    const closeButton = document.querySelector('#app-launcher-close');
    if (event.shiftKey && document.activeElement === closeButton) {
      event.preventDefault();
      closeButton?.focus();
    } else if (!event.shiftKey && document.activeElement === closeButton) {
      event.preventDefault();
      frame?.focus();
    }
  }
});
document.addEventListener('click', (event) => {
  if (nav?.classList.contains('open') && !nav.contains(event.target) && !menu?.contains(event.target)) {
    setMenuOpen(false);
  }
});

const tilt = document.querySelector('.tilt-card');
if (tilt && !matchMedia('(prefers-reduced-motion: reduce)').matches && matchMedia('(hover: hover) and (pointer: fine)').matches) {
  tilt.addEventListener('pointermove', (event) => {
    const rect = tilt.getBoundingClientRect();
    const x = (event.clientX - rect.left) / rect.width - 0.5;
    const y = (event.clientY - rect.top) / rect.height - 0.5;
    tilt.style.transform = `rotateY(${-12 + x * 13}deg) rotateX(${5 - y * 10}deg) translateZ(8px)`;
  });
  tilt.addEventListener('pointerleave', () => {
    tilt.style.transform = 'rotateY(-12deg) rotateX(5deg)';
  });
}

const parallaxItems = [...document.querySelectorAll('[data-parallax]')];
let ticking = false;
if (!matchMedia('(prefers-reduced-motion: reduce)').matches) {
  window.addEventListener('scroll', () => {
    if (ticking) return;
    ticking = true;
    requestAnimationFrame(() => {
      const scrollY = window.scrollY;
      parallaxItems.forEach((element) => {
        const speed = Number(element.dataset.parallax || 0);
        element.style.translate = `0 ${scrollY * speed * 0.22}px`;
      });
      ticking = false;
    });
  }, { passive: true });
}

const launcher = document.querySelector('#app-launcher');
const frame = document.querySelector('#app-launcher-frame');
let dashboardOpener = null;
const openDashboard = () => {
  if (!launcher || !frame) return;
  dashboardOpener = document.activeElement;
  frame.src = dashboardUrl;
  launcher.classList.add('open');
  launcher.setAttribute('aria-hidden', 'false');
  document.body.style.overflow = 'hidden';
  document.querySelector('#app-launcher-close')?.focus();
};
const closeDashboard = () => {
  if (!launcher || !frame || !launcher.classList.contains('open') || launcher.classList.contains('closing')) return;
  launcher.classList.add('closing');
  const finishClose = () => {
    launcher.classList.remove('open', 'closing');
    launcher.setAttribute('aria-hidden', 'true');
    document.body.style.overflow = '';
    frame.src = 'about:blank';
    dashboardOpener?.focus?.();
  };
  launcher.addEventListener('animationend', (event) => {
    if (event.target === launcher && launcher.classList.contains('closing')) finishClose();
  }, { once: true });
  // Fallback for browsers that suppress animations.
  window.setTimeout(finishClose, 500);
};
dashboardLink?.addEventListener('click', (event) => {
  // On Android, prefer the installed SmartSpend app. If it is not installed,
  // return to the website dashboard automatically after a short fallback delay.
  const isAndroid = /Android/i.test(navigator.userAgent);
  if (isAndroid && config.openNativeAppOnAndroid !== false) {
    event.preventDefault();
    let appWasOpened = false;
    const markAppOpened = () => { appWasOpened = true; };
    document.addEventListener('visibilitychange', markAppOpened, { once: true });
    window.location.href = 'com.smartspend.ai://dashboard';
    window.setTimeout(() => {
      document.removeEventListener('visibilitychange', markAppOpened);
      if (!appWasOpened && document.visibilityState === 'visible' && config.embedDashboard !== false) {
        openDashboard();
      }
    }, 1100);
    return;
  }
  if (config.embedDashboard !== false) {
    event.preventDefault();
    openDashboard();
  }
});
window.addEventListener('message', (event) => {
  if (event.origin === window.location.origin && event.data?.type === 'smartspend:close-dashboard') {
    closeDashboard();
  }
});
launcher?.addEventListener('click', (event) => {
  if (event.target === launcher) closeDashboard();
});

const apk = document.querySelector('#apk-download');
const status = document.querySelector('#download-status');
if (apk && status) {
  fetch('/downloads/smartspend-ai.apk', { method: 'HEAD' }).then((response) => {
    if (!response.ok) throw new Error('APK release is not published');
    status.textContent = 'Android APK • Direct download • Latest release';
    status.classList.add('ok');
  }).catch(() => {
    apk.classList.add('is-unavailable');
    apk.removeAttribute('download');
    apk.addEventListener('click', (event) => {
      event.preventDefault();
      status.textContent = 'The APK release has not been uploaded yet. Add the signed APK at public/downloads/smartspend-ai.apk.';
      status.classList.add('warn');
    });
    status.textContent = 'Android APK release is being prepared';
    status.classList.add('warn');
  });
}
