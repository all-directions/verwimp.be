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

  /* ---------- Belgische wettelijke feestdagen ---------- */
  function pasen(j) { // Paaszondag, anonieme Gregoriaanse methode
    var a = j % 19, b = Math.floor(j / 100), c = j % 100, d = Math.floor(b / 4), e = b % 4;
    var f = Math.floor((b + 8) / 25), g = Math.floor((b - f + 1) / 3);
    var h = (19 * a + b - d - g + 15) % 30, i = Math.floor(c / 4), k = c % 4;
    var l = (32 + 2 * e + 2 * i - h - k) % 7, m = Math.floor((a + 11 * h + 22 * l) / 451);
    var n = h + l - 7 * m + 114;
    return j + '-' + String(Math.floor(n / 31)).padStart(2, '0') + '-' + String(n % 31 + 1).padStart(2, '0');
  }
  var feestCache = {};
  function feestdagenVan(j) {
    if (!feestCache[j]) {
      var p = pasen(j), lijst = {};
      lijst[j + '-01-01'] = 'Nieuwjaar';
      lijst[plusDagen(p, 1)] = 'Paasmaandag';
      lijst[j + '-05-01'] = 'Dag van de Arbeid';
      lijst[plusDagen(p, 39)] = 'Hemelvaart';
      lijst[plusDagen(p, 50)] = 'Pinkstermaandag';
      lijst[j + '-07-21'] = 'Nationale feestdag';
      lijst[j + '-08-15'] = 'O.L.V.-Hemelvaart';
      lijst[j + '-11-01'] = 'Allerheiligen';
      lijst[j + '-11-11'] = 'Wapenstilstand';
      lijst[j + '-12-25'] = 'Kerstmis';
      feestCache[j] = lijst;
    }
    return feestCache[j];
  }

  /* ---------- open of gesloten ---------- */
  // Uitzondering op de gewone uren: een sluiting uit config.json of een feestdag.
  function uitzondering(data, iso) {
    for (var i = 0; i < data.sluitingen.length; i++) {
      var s = data.sluitingen[i];
      if (iso >= s.van && iso <= s.tot) { return { titel: s.titel, soort: 'sluiting' }; }
    }
    if (data.feestdagen && (data.openOpFeestdag || []).indexOf(iso) < 0) {
      var naam = feestdagenVan(iso.slice(0, 4))[iso];
      if (naam) { return { titel: naam, soort: 'feestdag' }; }
    }
    return null;
  }
  function gewoneUren(data, iso) { return data.uren[(weekdag(iso) + 6) % 7] || []; }
  function urenOp(data, iso) { return uitzondering(data, iso) ? [] : gewoneUren(data, iso); }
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
  function datumTekst(iso) {
    var d = new Date(iso + 'T12:00:00Z');
    return DAGEN[d.getUTCDay()] + ' ' + d.getUTCDate() + ' ' + MAANDEN[d.getUTCMonth()];
  }
  function statusTekst(data) {
    var u = uitzondering(data, nu.datum);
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
    var reden = u ? 'Gesloten (' + (u.soort === 'feestdag' ? u.titel : u.titel.toLowerCase()) + ')' : 'Nu gesloten';
    if (!v) { return { open: false, tekst: reden }; }
    return { open: false, tekst: reden + '. Weer open ' + dagNaam(v.iso, v.dagen) + ' vanaf ' + tijd(v.start) };
  }

  var data = null;
  document.querySelectorAll('.status[data-hours]').forEach(function (el) {
    try {
      data = data || JSON.parse(el.getAttribute('data-hours'));
      var st = statusTekst(data);
      el.querySelector('.status__text').textContent = st.tekst;
      el.classList.toggle('is-open', st.open);
      el.hidden = false;
    } catch (e) { /* zonder status blijft de urentabel gewoon zichtbaar */ }
  });

  /* ---------- vandaag markeren in de urentabel (ook tijdens verlof of op een feestdag) ---------- */
  var vandaagIdx = (weekdag(nu.datum) + 6) % 7; // 0 = maandag (volgorde in de tabel)
  var vandaagUitz = data ? uitzondering(data, nu.datum) : null;
  document.querySelectorAll('table.hours').forEach(function (t) {
    var rij = t.tBodies[0] && t.tBodies[0].rows[vandaagIdx];
    if (!rij) { return; }
    rij.classList.add('is-today');
    if (vandaagUitz && rij.cells[1]) {
      rij.classList.add('is-exception');
      rij.cells[1].textContent = 'gesloten (' + (vandaagUitz.soort === 'feestdag' ? vandaagUitz.titel : vandaagUitz.titel.toLowerCase()) + ')';
    }
  });

  /* ---------- eerstvolgende feestdag (binnen 14 dagen) onder de urentabel ---------- */
  if (data && data.feestdagen) {
    for (var dd = 1; dd <= 14; dd++) {
      var iso = plusDagen(nu.datum, dd);
      var uz = uitzondering(data, iso);
      // alleen feestdagen op een dag dat de winkel normaal open is, en niet al tijdens een verlof
      if (uz && uz.soort === 'feestdag' && gewoneUren(data, iso).length) {
        document.querySelectorAll('.hours-note').forEach(function (n) {
          n.textContent = 'Gesloten op ' + datumTekst(iso) + ' (' + uz.titel + ').';
          n.hidden = false;
        });
        break;
      }
    }
  }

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
