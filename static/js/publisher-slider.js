document.addEventListener("DOMContentLoaded", () => {
  const slider = document.querySelector("[data-publisher-slider]");
  if (!slider || !window.Swiper) return;

  const controls = slider.closest("section").querySelector("[data-publisher-controls]");
  const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)");
  const loop = slider.querySelectorAll(".swiper-slide").length > 4;
  const swiper = new Swiper(slider, {
    slidesPerView: 2,
    spaceBetween: 12,
    breakpoints: {
      768: { slidesPerView: 3, spaceBetween: 20 },
      1024: { slidesPerView: 4, spaceBetween: 20 },
    },
    loop,
    rewind: !loop,
    speed: reducedMotion.matches ? 0 : 500,
    autoplay: {
      enabled: !reducedMotion.matches,
      delay: 3000,
      pauseOnMouseEnter: true,
      disableOnInteraction: false,
      waitForTransition: !reducedMotion.matches,
    },
    a11y: { slideRole: "listitem", slideLabelMessage: "ناشر {{index}} از {{slidesLength}}" },
  });

  function updatePlayback() {
    controls.hidden = swiper.isLocked;
    const playing = !reducedMotion.matches && !swiper.isLocked && !slider.querySelector(":focus-visible");
    if (playing !== swiper.autoplay.running) {
      if (playing) swiper.autoplay.start();
      else swiper.autoplay.stop();
    }
  }

  controls.querySelector("[data-prev]").addEventListener("click", () => swiper.slidePrev());
  controls.querySelector("[data-next]").addEventListener("click", () => swiper.slideNext());
  slider.addEventListener("focusin", updatePlayback);
  slider.addEventListener("focusout", () => requestAnimationFrame(updatePlayback));
  reducedMotion.addEventListener("change", () => {
    swiper.params.speed = reducedMotion.matches ? 0 : 500;
    swiper.params.autoplay.waitForTransition = !reducedMotion.matches;
    updatePlayback();
  });
  swiper.on("lock unlock", updatePlayback);
  updatePlayback();
});
