(function () {
  // Mobile menu
  var btn = document.querySelector(".menu-btn");
  var nav = document.getElementById("site-nav");
  if (btn && nav) {
    btn.addEventListener("click", function () {
      var open = nav.classList.toggle("open");
      btn.setAttribute("aria-expanded", open ? "true" : "false");
    });
  }

  // Product gallery thumbnails
  var main = document.getElementById("gallery-main");
  document.querySelectorAll(".thumb").forEach(function (t) {
    t.addEventListener("click", function () {
      if (main) main.src = t.dataset.src;
      document.querySelectorAll(".thumb").forEach(function (x) { x.classList.remove("on"); });
      t.classList.add("on");
    });
  });

  // Cart quantity: submit when changed
  document.querySelectorAll("[data-autosubmit]").forEach(function (el) {
    el.addEventListener("change", function () { el.form.submit(); });
  });
})();
