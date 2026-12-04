# verwimp.be: statische versie

Vervangt de oude VB.NET-site van Doe Het Zelf Verwimp (`Default.aspx?Menu=…&MIID=…&WPID=…`, inhoud uit de
SQL-database `DHZ`) door gewone HTML-bestanden op Cloudflare (Workers, alleen statische bestanden). Er draait geen servercode meer en er is
geen database meer nodig. De site is nu één eenvoudige pagina met een nieuw ontwerp, met hetzelfde logo en dezelfde kleuren.

## Opbouw

Eén pagina, zonder menu (ontwerp "Etalage"). Van boven naar onder: foto met de status "nu open/gesloten", een band
met cijfers, de melding van een sluiting (geel), de afdelingen als mozaïek van tegels (Winkel, Toonzaal, Werkplaats,
Magazijn), de promoties als kaarten, eventueel een vacature, en tot slot openingsuren, contact en bereikbaarheid.
Bovenaan staan links naar Promoties en de Bestelbon en het telefoonnummer.

| Map/bestand | Wat |
|---|---|
| `content/home.html` | Titel, beschrijving voor Google en de titel + inleiding boven de tegels. |
| `content/cijfers.html` | De cijferband onder de foto (5000 m², …). De laatste is blauw. |
| `content/afdelingen/*.html` | Eén tegel per afdeling. Het cijfer vooraan bepaalt de volgorde. **Hier pas je tekst aan.** |
| `content/promoties.html` | De promoties als kaarten, met periode en einddatum. |
| `content/vacature.html` | Tekst van de vacature (alleen zichtbaar als `"vacature": true`). |
| `content/bereikbaarheid.html` | Tekst onder de parkingfoto. |
| `static/fotos/pagina/<afdeling>/` | Foto's per afdeling. Eén is de foto op de tegel, alle foto's openen via "… foto's". |
| `config.json` | Openingsuren, sluitingen (verlof), feestdagen, vacature aan/uit, contactgegevens, `noindex` (testmodus). |
| `src/layout.html` | Header en footer. |
| `src/oude-adressen.json` | Oude WPID's → blok op de pagina (wordt niet meer aangepast). |
| `src/assets/` | CSS, JavaScript, lettertypes (Barlow, OFL-licentie), logo en GLightbox (MIT). |
| `build.py` | Bouwt `site/` (Python 3, geen extra packages). |
| `wrangler.jsonc` | Instellingen voor Cloudflare (projectnaam `verwimp-be`, map `site/`, 404-pagina). |
| `site/` | Resultaat. Wordt door GitHub Actions gebouwd en staat niet in Git. Pas het nooit rechtstreeks aan. |

Een afdelingsbestand begint met een kop:

```html
<!--
titel: Werkplaats
anker: werkplaats               (adres van de tegel: verwimp.be/#werkplaats)
tegel: kleur                    (groot = donker met foto, 2×2 | breed = foto + tekst naast elkaar |
                                 kleur = blauw zonder foto | foto = foto met tekstkaart erop)
fotos: pagina/werkplaats        (fotomap onder static/fotos/)
hoofdfoto: dsc_0174.jpg         (de foto op de tegel; zonder deze regel de eerste foto van de map)
-->
<p>Korte tekst.</p>
<ul class="chips"><li>label</li>…</ul>       (labels, zoals bij de Winkel)
<ol class="steps"><li>stap</li>…</ol>        (genummerde stappen, zoals bij de Werkplaats)
```

Het mozaïek is gemaakt voor deze volgorde: groot, breed, kleur, foto. Een andere volgorde of een vijfde tegel kan,
maar kijk dan lokaal of het nog mooi in elkaar past.

**Werkwijze:** maak een branch van `main` → pas aan → `python3 build.py` → bekijk lokaal met
`npx wrangler dev` (http://localhost:8787, met dezelfde headers en redirects als Cloudflare; Node.js nodig) →
pull request → merge naar `main`.
Een pull request krijgt automatisch een eigen preview-adres. Na de merge bouwt en publiceert GitHub Actions de site.

### Veelvoorkomende wijzigingen

- **Verlof of sluitingsdag:** voeg een regel toe aan `sluitingen` in `config.json`:
  `{ "titel": "Kerstverlof", "van": "2027-12-24", "tot": "2028-01-03" }`.
  Het gele blok verschijnt automatisch vanaf `sluitingVooraf` dagen (60) voor de start, met de datum waarop de
  winkel weer open is. Na de einddatum verdwijnt het vanzelf, ook zonder nieuwe build. Tijdens de sluiting meldt de
  status "Gesloten (kerstverlof). Weer open dinsdag 5 januari vanaf 9.00", en in de urentabel staat bij vandaag
  "gesloten (kerstverlof)".
- **Feestdagen:** met `"feestdagen": true` is de winkel automatisch gesloten op de Belgische wettelijke feestdagen
  (Nieuwjaar, Paasmaandag, 1 mei, Hemelvaart, Pinkstermaandag, 21 juli, 15 augustus, 1 en 11 november, Kerstmis).
  Pasen en de dagen die ervan afhangen worden elk jaar zelf berekend. De status meldt dan bv. "Gesloten (Paasmaandag)",
  en tot 14 dagen vooraf staat onder de urentabel "Gesloten op maandag 29 maart (Paasmaandag)". Toch open op een
  feestdag? Zet de datum in `openOpFeestdag`, bv. `["2027-11-11"]`.
- **Openingsuren:** `openingsuren` in `config.json`. Een dag zonder uren (`[]`) is een sluitingsdag.
  De status ("Nu open tot 18.00", "Middagpauze, terug open om 13.00") volgt hier automatisch uit.
- **Promoties:** pas `content/promoties.html` aan: `periode` en de einddatum `tot` in de kop, en per promotie een
  kaart `<li><strong>-10%</strong> Omschrijving <span>extra uitleg</span></li>`. Een vaste prijs krijgt een witte
  kaart: `<li class="price"><strong>€ 35,95</strong> Betonplex 21 mm <span>per plaat</span></li>`.
  Na de einddatum verdwijnt het blok vanzelf, samen met de link bovenaan.
  Zijn er geen promoties, verwijder dan het bestand.
- **Vacature tonen:** zet `"vacature": true` in `config.json`. De tekst staat in `content/vacature.html`.
- **Foto toevoegen of vervangen:** zet de foto (jpg, liefst max. 1600 px) in `static/fotos/pagina/<afdeling>/`.
  Alle foto's in die map komen in de galerij (eerst de hoofdfoto, dan alfabetisch op bestandsnaam).
- **Nieuwe bestelbon:** vervang `static/documenten/bestelbon.pdf` (zelfde naam houden).

`build.py` meldt het als een foto of fotomap ontbreekt, als een link nergens naartoe wijst of als de promoties verlopen zijn.

## Oude adressen

- `/Default.aspx?…&WPID=…` (ook `default.aspx`) is een HTML-bestand dat in de browser doorstuurt naar het juiste blok
  (127 WPID's: alle winkelafdelingen naar `/#winkel`, alle magazijnafdelingen naar `/#magazijn`, contact en parking
  naar `/#contact`, …). Cloudflare kan in `_redirects` niet op de querystring matchen, daarom gebeurt dit met JavaScript.
  Een onbekende WPID gaat naar `/`.
- `/UserFiles/File/PDF/Bestelbon.pdf` (ook met kleine letters) → 301 naar `/documenten/bestelbon.pdf`.
- Alle andere oude adressen geven de 404-pagina, met een knop naar de website.

## Publiceren

1. Cloudflare Worker `verwimp-be` (gratis plan), alleen statische bestanden. Testadres: `verwimp-be.<account>.workers.dev`.
2. GitHub-secrets: `CLOUDFLARE_API_TOKEN` (sjabloon *Edit Cloudflare Workers*) en eventueel `CLOUDFLARE_ACCOUNT_ID`
   (alleen nodig als het token toegang heeft tot meer dan één account).
3. Push naar `main` → workflow `.github/workflows/cloudflare.yml` bouwt `site/` en publiceert.
   Een pull request krijgt een eigen preview-adres (`pr-<nummer>-verwimp-be.<account>.workers.dev`), dat als
   commentaar in de pull request verschijnt. De live site blijft daarbij ongemoeid.
4. Headers en redirects staan in `site/_headers` en `site/_redirects`, die `build.py` maakt.
5. Het domein koppel je in Cloudflare: *Workers & Pages → verwimp-be → Settings → Domains & Routes → Add → Custom
   domain* (`verwimp.be` en `www.verwimp.be`). Cloudflare zet de DNS-records en het certificaat zelf.
6. Zolang `"noindex": true` in `config.json` staat, stuurt de site `X-Robots-Tag: noindex` en blokkeert
   `robots.txt` alles. Zet het op `false` bij het live zetten.

## DNS (vastgelegd op 3-12-2026, vóór de migratie)

| Naam | Type | Waarde |
|---|---|---|
| `@` | NS | `ns3.ads1.be`, `ns4.ads1.be` + 3 × BuddyNS (`*.pro.ns.buddyns.com`) |
| `@` | A | `62.148.172.192` (Plesk) |
| `www`, `ftp` | CNAME | `verwimp.be` |
| `mail`, `webmail` | A | `62.148.172.192` |
| `@` | MX | Google Workspace: `aspmx.l.google.com` (10), `alt1/alt2` (20), `alt3/alt4` (30) |
| `@` | TXT | `v=spf1 a mx include:spf.brevo.com ~all` |
| `@` | TXT | `brevo-code:…` (verificatie Brevo) |
| `brevo1._domainkey`, `brevo2._domainkey` | CNAME | `b1/b2.verwimp-be.dkim.brevo.com` |
| `_dmarc` | TXT | `v=DMARC1; p=none; rua=mailto:rua@dmarc.brevo.com` |
| DS, AAAA, CAA | – | geen (DNSSEC staat uit) |

TTL overal 21600 s (6 uur). Aandachtspunten bij de verhuis naar Cloudflare:

- **SPF mist Google.** Mail via Google Workspace staat niet in het SPF-record. Voorstel:
  `v=spf1 include:_spf.google.com include:spf.brevo.com ~all` (zonder `a` en `mx`: `a` wijst na de proxy naar
  Cloudflare, en `mx` zijn de ontvangstservers van Google).
- Er is **geen DKIM voor Google** (`google._domainkey` ontbreekt). Aan te maken in de Google Admin-console.
- `mail`, `webmail` en `ftp` wijzen naar de Plesk-server en zijn niet nodig voor Google Workspace: weghalen na de migratie.
- De Brevo-CNAME's blijven **zonder proxy** (grijze wolk).

## Bewuste wijzigingen tegenover de oude site

- **Eén pagina in plaats van ruim 120.** De oude site had per (onder)afdeling een pagina met een titel en een paar
  foto's, en die info was niet meer up-to-date. Nu staat per afdeling een omschrijving met een lijst van wat u er
  vindt, zonder merken of specifieke producten. Geen menu meer.
- **Nieuw ontwerp**, met hetzelfde logo en dezelfde kleuren. Het logo is opnieuw getekend als SVG (scherp op elk
  scherm), op basis van `images/LogoDHZ.gif`. Lettertypes: Barlow Condensed (titels, zoals de lichtletters op de gevel)
  en Barlow, lokaal gehost. Geel (`#FFC72C`) is alleen voor sluitingen, zodat die meteen opvallen.
- **Openingsstatus**: bovenaan en bij de openingsuren staat live of de winkel nu open is, volgens `config.json` en de
  Belgische tijd. Vandaag is in de urentabel gemarkeerd.
- **Promoties staan meteen op de pagina** en verdwijnen na hun einddatum.
- **Teksten herschreven** zonder de inhoud te veranderen: tikfouten verbeterd ("Hermee", "Openinguren", …),
  zinnen vlotter gemaakt. De zin over de jaarlijkse opendeurdagen is weggelaten (laatste editie in de back-up: 2017).
- **Weggelaten:** de "360° weergave"-links (Flash), Google Analytics (oude `ga.js`), de ingebedde Google Maps-kaart
  (nu een knop "Route in Google Maps", geen cookies van Google), het beheerscherm (`Tools_v2`) en alle foto's van de
  afzonderlijke afdelingen en opendeurdagen.
- **Geen externe scripts of fonts**; jQuery, MooTools en Slimbox zijn weg (GLightbox voor de foto's).
  Security headers via `_headers`: CSP, HSTS, X-Frame-Options en nosniff.
- `googlehostedservice.html` (oude verificatie van Google Workspace) is behouden voor de zekerheid.

## Aandachtspunt voor de oude server

In de `web.config` van de oude site staat het wachtwoord van de SQL-login `loginDHZ` in leesbare tekst. Zet na de
migratie de site in Plesk uit en schakel die login uit of wijzig het wachtwoord, zeker als ze ook voor andere
databases gebruikt wordt.
