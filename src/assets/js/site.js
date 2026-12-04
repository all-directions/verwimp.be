/* DHZ Verwimp — openingsstatus, sluitingen, promoties, fotogalerij. Geen externe scripts. */
(function () {
  'use strict';

  var DAGEN = ['zondag', 'maandag', 'dinsdag', 'woensdag', 'donderdag', 'vrijdag', 'zaterdag'];
  var MAANDEN = ['januari', 'februari', 'maart', 'april', 'mei', 'juni', 'juli', 'augustus',
    'september', 'oktober', 'november', 'december'];

  /* ---------- tijd in België ---------- */
  function nuInBrussel() {
    var parts = {};
    new Intl.DateTimeFormat('en-GB', {
      timeZone: 'Europe/Brussels', year: 'numeric', month: '2-digit', day: '2-digit',
      hour: '2-digit', minute: '2-digit', hour12: false
    }).formatToParts(new Date()).forEach(function (p) { parts[p.type] = p.value; });
    var datum = parts.year + '-' + parts.month + '-' + parts.day;
    var uur = parseInt(parts.hour, 10) % 24;
    return { datum: datum, minuten: uur * 60 + parseInt(parts.minute, 10) };
  }
  function plusDagen(iso, n) {
    var d = new Date(iso + 'T12:00:00Z');
    d.setUTCDate(d.getUTCDate() + n);
    return d.toISOString().slice(0, 10);
  }
  function weekdag(iso) { return new Date(iso + 'T12:00:00Z').getUTCDay(); } // 0 = zondag
  function min(t) { var p = t.split(':'); return parseInt(p[0], 10) * 60 + parseInt(p[1], 10); }
  function tijd(t) { var p = t.split(':'); return parseInt(p[0], 10) + '.' + p[1]; }

  var nu = nuInBrussel();

  /* ---------- verlopen sluitingen en promoties verbergen (ook zonder nieuwe build) ---------- */
  document.querySelectorAll('.closure[data-tot], .promos[data-tot]').forEach(function (el) {
    if (el.getAttribute('data-tot') < nu.datum) { el.remove(); }
  });
  if (document.querySelector('.promos') === null && document.querySelector('body.home')) {
    var promoLink = document.querySelector('.header-links__promo');
    if (promoLink) { promoLink.remove(); }
  }

  /* ---------- vandaag markeren in de urentabellen ---------- */
  var vandaagIdx = (weekdag(nu.datum) + 6) % 7; // 0 = maandag (volgorde in de tabel)
  document.querySelectorAll('table.hours').forEach(function (t) {
    var rij = t.tBodies[0] && t.tBodies[0].rows[vandaagIdx];
    if (rij) { rij.classList.add('is-today'); }
  });

  /* ---------- open of gesloten ---------- */
  function sluiting(data, iso) {
    for (var i = 0; i < data.sluitingen.length; i++) {
      var s = data.sluitingen[i];
      if (iso >= s.van && iso <= s.tot) { return s; }
    }
    return null;
  }
  function urenOp(data, iso) {
    if (sluiting(data, iso)) { return []; }
    return data.uren[(weekdag(iso) + 6) % 7] || [];
  }
  function volgendeOpening(data, vanafIso) {
    for (var i = 1; i <= 45; i++) {
      var iso = plusDagen(vanafIso, i);
      var u = urenOp(data, iso);
      if (u.length) { return { iso: iso, start: u[0][0], dagen: i }; }
    }
    return null;
  }
  function dagNaam(iso, dagen) {
    if (dagen === 1) { return 'morgen'; }
    var d = new Date(iso + 'T12:00:00Z');
    var naam = DAGEN[d.getUTCDay()];
    if (dagen < 7) { return naam; }
    return naam + ' ' + d.getUTCDate() + ' ' + MAANDEN[d.getUTCMonth()];
  }
  function statusTekst(data) {
    var s = sluiting(data, nu.datum);
    var uren = urenOp(data, nu.datum);
    for (var i = 0; i < uren.length; i++) {
      var a = min(uren[i][0]), b = min(uren[i][1]);
      if (nu.minuten >= a && nu.minuten < b) {
        return { open: true, tekst: 'Nu open tot ' + tijd(uren[i][1]) };
      }
      if (nu.minuten < a) {
        return { open: false, tekst: i === 0 ? 'Vandaag open vanaf ' + tijd(uren[i][0])
          : 'Middagpauze, terug open om ' + tijd(uren[i][0]) };
      }
    }
    var v = volgendeOpening(data, nu.datum);
    var reden = s ? 'Gesloten (' + s.titel.toLowerCase() + ')' : 'Nu gesloten';
    if (!v) { return { open: false, tekst: reden }; }
    return { open: false, tekst: reden + '. Weer open ' + dagNaam(v.iso, v.dagen) + ' vanaf ' + tijd(v.start) };
  }
  document.querySelectorAll('.status[data-hours]').forEach(function (el) {
    try {
      var data = JSON.parse(el.getAttribute('data-hours'));
      var st = statusTekst(data);
      el.querySelector('.status__text').textContent = st.tekst;
      el.classList.toggle('is-open', st.open);
      el.hidden = false;
    } catch (e) { /* zonder status blijft de urentabel gewoon zichtbaar */ }
  });

  /* ---------- fotogalerij ---------- */
  function lightbox() {
    if (typeof window.GLightbox !== 'function' || !document.querySelector('.glightbox')) { return; }
    window.GLightbox({ selector: '.glightbox', touchNavigation: true, loop: false, zoomable: true });
    // "Bekijk alle foto's" opent de galerij bij de eerste foto
    document.querySelectorAll('[data-open]').forEach(function (a) {
      a.addEventListener('click', function (e) {
        var first = document.querySelector('.glightbox[data-gallery="' + a.getAttribute('data-open') + '"]');
        if (first) { e.preventDefault(); first.click(); }
      });
    });
  }
  if (document.readyState === 'complete') { lightbox(); } else { window.addEventListener('load', lightbox); }
})();
