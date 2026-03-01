// intersection observer for fade-in sections
const observer = new IntersectionObserver((entries) => {
  entries.forEach(e => {
    if (e.isIntersecting) {
      e.target.classList.add('visible');
    }
  });
}, { threshold: 0.2 });
document.addEventListener('DOMContentLoaded', () => {
  document.querySelectorAll('.section-fade').forEach(el => observer.observe(el));
});
