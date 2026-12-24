// The history page: pictures to compare, and short silent films that only play while they are on screen.
for (const figure of document.querySelectorAll('.compare')) {
  const slider = figure.querySelector('input');
  const pair = figure.querySelector('.pair');
  const cut = () => pair.style.setProperty('--cut', `${slider.value}%`);
  slider.addEventListener('input', cut);
  // The picture itself can be dragged too.
  const drag = (event) => {
    const { left, width } = pair.getBoundingClientRect();
    slider.value = ((event.clientX - left) / width) * 100;
    cut();
  };
  pair.style.touchAction = 'pan-y';
  pair.style.cursor = 'ew-resize';
  pair.addEventListener('pointerdown', (event) => { event.preventDefault(); pair.setPointerCapture(event.pointerId); drag(event); });
  pair.addEventListener('pointermove', (event) => { if (pair.hasPointerCapture(event.pointerId)) drag(event); });
  cut();
}

const films = document.querySelectorAll('video');
if (matchMedia('(prefers-reduced-motion: reduce)').matches) {
  for (const film of films) film.controls = true;
} else {
  const watch = new IntersectionObserver((entries) => {
    for (const { target, isIntersecting } of entries) {
      if (isIntersecting) target.play().catch(() => { target.controls = true; });
      else target.pause();
    }
  }, { threshold: 0.35 });
  for (const film of films) { film.preload = 'metadata'; watch.observe(film); }
}
