/* Stuurt oude adressen (Default.aspx?WPID=…) door naar de juiste nieuwe pagina.
   Static Web Apps kan niet op de querystring matchen, daarom gebeurt dit hier. */
(function () {
  'use strict';
  function go() {
    var el = document.getElementById('legacy');
    var map = {};
    try { map = JSON.parse(el.getAttribute('data-map')); } catch (e) { /* naar de startpagina */ }
    var m = /[?&]WPID=(\d+)/i.exec(window.location.search);
    window.location.replace((m && map[m[1]]) || '/');
  }
  if (document.readyState === 'loading') { document.addEventListener('DOMContentLoaded', go); } else { go(); }
})();
