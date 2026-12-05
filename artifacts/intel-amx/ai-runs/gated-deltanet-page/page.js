(function () {
  "use strict";
  var FN = {
    sigmoid: function (z) { return 1 / (1 + Math.exp(-z)); },
    silu: function (z) { return z / (1 + Math.exp(-z)); },
    softplus: function (z) { return Math.log(1 + Math.exp(z)); }
  };
  function fmt(v, d) {
    var s = v.toFixed(d);
    if (parseFloat(s) === 0) { s = (0).toFixed(d); }
    return s.replace("-", String.fromCharCode(8722));
  }
  function setup(panel) {
    var svg = panel.ownerSVGElement;
    var d = panel.dataset;
    var fn = FN[d.fn];
    var zmin = +d.zmin, zmax = +d.zmax, px0 = +d.px0, px1 = +d.px1, py0 = +d.py0, py1 = +d.py1, v0 = +d.v0, v1 = +d.v1;
    var hov = panel.querySelector(".hov"), xh = panel.querySelector(".xh"), dot = panel.querySelector(".dot");
    var tip = panel.querySelector(".tip"), t1 = panel.querySelector(".t1"), t2 = panel.querySelector(".t2");
    var hit = panel.querySelector(".hit");
    var z = 0;
    function show() {
      var x = px0 + (z - zmin) / (zmax - zmin) * (px1 - px0);
      var v = fn(z);
      var y = py0 - (v - v0) / (v1 - v0) * (py0 - py1);
      xh.setAttribute("x1", x); xh.setAttribute("x2", x);
      dot.setAttribute("cx", x); dot.setAttribute("cy", y);
      var tx = x + 12;
      if (tx + 150 > px1 + 6) { tx = x - 162; }
      var ty = y - 52;
      if (ty < py1 - 4) { ty = y + 12; }
      tip.setAttribute("transform", "translate(" + tx.toFixed(1) + "," + ty.toFixed(1) + ")");
      t1.textContent = "z = " + fmt(z, 2);
      t2.textContent = d.label + " = " + fmt(v, 4);
      hov.setAttribute("visibility", "visible");
    }
    function hide() { hov.setAttribute("visibility", "hidden"); }
    function fromPointer(ev) {
      var pt = svg.createSVGPoint();
      pt.x = ev.clientX; pt.y = ev.clientY;
      var m = svg.getScreenCTM();
      if (!m) { return; }
      var p = pt.matrixTransform(m.inverse());
      var zz = zmin + (p.x - px0) / (px1 - px0) * (zmax - zmin);
      z = Math.max(zmin, Math.min(zmax, Math.round(zz * 20) / 20));
      show();
    }
    hit.addEventListener("pointermove", fromPointer);
    hit.addEventListener("pointerdown", fromPointer);
    hit.addEventListener("pointerleave", function () { if (document.activeElement !== hit) { hide(); } });
    hit.addEventListener("focus", show);
    hit.addEventListener("blur", hide);
    hit.addEventListener("keydown", function (ev) {
      var step = ev.shiftKey ? 1 : 0.25;
      if (ev.key === "ArrowLeft") { z = Math.max(zmin, z - step); }
      else if (ev.key === "ArrowRight") { z = Math.min(zmax, z + step); }
      else if (ev.key === "Home") { z = zmin; }
      else if (ev.key === "End") { z = zmax; }
      else { return; }
      ev.preventDefault();
      show();
    });
  }
  var panels = document.querySelectorAll("g.fnpanel");
  for (var i = 0; i < panels.length; i++) { setup(panels[i]); }

  /* A link to a row inside a folded list opens the list first. */
  function openFor(hash) {
    if (!hash || hash.length < 2) { return; }
    var el = document.getElementById(decodeURIComponent(hash.slice(1)));
    if (!el) { return; }
    var p = el, changed = false;
    while (p) {
      if (p.tagName === "DETAILS" && !p.open) { p.open = true; changed = true; }
      p = p.parentElement;
    }
    if (changed) { el.scrollIntoView({ block: "center" }); }
  }
  window.addEventListener("hashchange", function () { openFor(location.hash); });
  document.addEventListener("click", function (ev) {
    var a = ev.target.closest ? ev.target.closest('a[href^="#"]') : null;
    if (a) { setTimeout(function () { openFor(a.getAttribute("href")); }, 0); }
  });
  openFor(location.hash);
})();
