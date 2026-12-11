# CLAUDE.md — TANPA website & member portal

Faili hili ni "kumbukumbu" ya project. Linasomwa kiotomatiki mwanzoni mwa kila session. Ni chanzo kikuu cha ukweli kuhusu project hii: lisome kwanza, liamini, na liweke likiwa sahihi.

## 🔒 Sheria za kudumu (Claude: soma na fuata hizi kila session)

**A. Mwanzo wa session**
- Soma faili hili lote kabla ya kufanya kitu chochote.
- Kama sehemu zilizo chini bado zina [placeholders]: chunguza code, jaza kila sehemu, commit na push, kisha nieleze kwa ufupi ulichojaza.
- Kama faili tayari limejazwa: nieleze kwa mistari 3-5 hali ilivyo sasa na hatua inayofuata, kisha niulize tuanze na nini. Usianze kazi kabla sijajibu.
- Usisome files nyingi bila sababu. Soma tu zinazohitajika kwa kazi iliyopo, ili kuokoa token.

**B. Wakati wa kazi**
- Fuata Maamuzi muhimu na Conventions zilizo hapa chini. Usizijadili upya bila sababu.
- Ukitaka kufanya kitu kinachopingana na faili hili, niulize kwanza.
- Kabla ya mabadiliko makubwa (kufuta files, kubadilisha database schema, kubadilisha stack, ku-install dependencies mpya), nieleze mpango kwa ufupi na usubiri nikubali.
- Kazi ikiwa na hatua nyingi, fanya hatua moja baada ya nyingine na uthibitishe kila moja inafanya kazi.
- Majibu yawe mafupi na ya moja kwa moja. Usirudie code nzima kama umebadilisha mistari michache tu.

**C. Ku-update faili hili (kiotomatiki)**
- Kila unapokamilisha kazi kamili (feature, bug fix, refactor, au badiliko la muundo), update faili hili KABLA ya ku-commit, na mabadiliko yake yaingie kwenye commit ile ile.
- Sehemu za ku-update: Hali ilivyo sasa, Hatua zinazofuata, Maamuzi muhimu, Bugs zinazojulikana, na Stack / Muundo / Commands / Env vars ikiwa zimebadilika.
- Usi-update kwa kila badiliko dogo (typo, mstari mmoja). Ni kwa kila kazi iliyokamilika tu.
- Nikisema "tumemaliza", fanya update ya mwisho, commit, push, kisha nionyeshe kwa ufupi ulichobadilisha.

**D. Ubora wa faili hili**
- Andika hali ya sasa tu, sio historia.
- Lisizidi mistari ~200. Likikaribia, fupisha na ondoa maelezo yaliyopitwa na wakati.
- Usiguse sehemu ambazo hazijabadilika.
- KAMWE usiweke password, API keys, tokens, au data binafsi humu.

**E. Git**
- Commit messages ziwe wazi, kwa mfano: `feat: ongeza login ya Google`, `fix: rekebisha hesabu ya bei`.
- Usi-push kwenye `main` moja kwa moja. Angalia sehemu ya Conventions.
- Usi-commit `.env` au files zenye siri.

## 📌 Project ni nini
Website na mfumo wa wanachama wa **Tanzania Association of Non Physician Anaesthetists (TANPA)**, imetengenezwa na **JamiiTek**. Wanachama wanajisajili, wanalipa kiingilio na ada ya mwaka, wanapata namba ya uanachama na ID card ya PDF yenye QR ya kuhakiki, na wanajisajili kwa mikutano. Staff wanasimamia kila kitu kupitia admin.

## 🛠️ Tech stack
- Lugha: Python 3.13 (Render), HTML/CSS/JS bila framework ya frontend
- Frontend: Django templates, `static/css/site.css`, `static/js/site.js` (vanilla JS)
- Backend: Django 5.2 LTS; admin ni django-unfold 0.111 (inahitaji Python ≥3.13)
- Database: Supabase Postgres kupitia `DATABASE_URL` (Session pooler); SQLite ikiwa haipo (dev)
- Storage: Supabase Storage, `core/storage.py` (bucket public `tanpa-media`, private `tanpa-private` kwa slip za malipo)
- Auth: Django auth (login kwa email au namba ya uanachama)
- Hosting / Deploy: Render (`render.yaml` Blueprint, `build.sh`, gunicorn, health check `/healthz`)
- Huduma za nje: ClickPesa (malipo makuu: USSD push + ukurasa wa kadi, sandbox kwanza), AzamPay (mbadala, haijawashwa), SMTP email, ReportLab + qrcode (PDF)

## 📁 Muundo wa project
```
tanpa/       # settings (env vars, Supabase, Unfold sidebar), urls, wsgi
core/        # SiteSettings, Leader, Post, GalleryImage, Partner, ContactMessage; storage ya Supabase; PDF helpers; seed_demo
members/     # Member, Cadre, usajili, portal, ukurasa wa kadi, idcard.py (PDF), verify, import_members
payments/    # FeeSchedule, Payment, checkout, clickpesa.py, azampay.py, webhooks, receipts
events/      # Event, EventRegistration, usajili wa mikutano, badge PDF, check-in
dashboard/   # kurasa za staff ndani ya admin (members DB, payments, events) + dashboard callback
templates/   # templates zote (admin/index.html = dashboard ya admin)
static/      # css (site.css, admin.css), js, fonts (OFL, kwa PDF), img (logo, picha za mkutano)
tests/       # test_flows.py, test_storage.py
```

## ▶️ Jinsi ya ku-run
```
pip install -r requirements.txt
python manage.py migrate && python manage.py seed_demo      # --members = data ya majaribio tu, si production
python manage.py runserver
python manage.py test tests
```
Production build (Render): `./build.sh` (install, collectstatic, migrate, superuser, seed_demo).

## 🔑 Environment variables
Majina tu. Orodha kamili na maelezo: `.env.example` na `render.yaml`.
- `DJANGO_SECRET_KEY`, `DJANGO_DEBUG`, `DJANGO_ALLOWED_HOSTS`, `DJANGO_CSRF_TRUSTED_ORIGINS`, `SITE_URL` (URL ya QR kwenye kadi)
- `DATABASE_URL`: Supabase Postgres
- `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY` (secret key, server tu), `SUPABASE_PUBLIC_BUCKET`, `SUPABASE_PRIVATE_BUCKET`
- `DJANGO_SUPERUSER_USERNAME` / `_EMAIL` / `_PASSWORD`: admin wa kwanza (build.sh)
- `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `EMAIL_USE_TLS`, `DEFAULT_FROM_EMAIL`
- `CLICKPESA_ENABLED`, `CLICKPESA_LIVE` (`false` = sandbox), `CLICKPESA_CLIENT_ID`, `CLICKPESA_API_KEY`, `CLICKPESA_CHECKSUM_KEY`, `CLICKPESA_BASE_URL` (hiari); webhook: `<SITE_URL>/callbacks/clickpesa/`
- `PAYMENT_SANDBOX` (lazima `false` production), `AZAMPAY_ENABLED`, `AZAMPAY_LIVE`, `AZAMPAY_APP_NAME`, `AZAMPAY_CLIENT_ID`, `AZAMPAY_CLIENT_SECRET`, `AZAMPAY_API_KEY`, `AZAMPAY_CALLBACK_TOKEN`
- Hiari: `RUN_SEED`, `DB_CONN_MAX_AGE`, `LOG_LEVEL`, `DJANGO_HSTS_SECONDS`, `DJANGO_SSL_REDIRECT`. Render inaweka `RENDER_EXTERNAL_HOSTNAME` yenyewe.

## 🧭 Maamuzi muhimu
- Hakuna maudhui ya kubuni: kila taarifa ambayo TANPA haijatoa inabaki wazi na kuingizwa kupitia admin; sehemu tupu zinajificha au zinaonyesha "coming soon".
- Data halisi ya TANPA inaingizwa kwa data migration inayojaza tu sehemu zilizo wazi, ili isifute kilichoandikwa kwenye admin.
- Vision na mission rasmi ni za "TANPA Official History Profile" (PDF); core values 8 za awali zinabaki.
- Active = kiingilio (20,000) kimelipwa; ada ya mwaka (50,000) haizuii Active, portal inamkumbusha; admin inaiita "Annual fee unpaid".
- ID card inafunguliwa kwa ada ya kitambulisho TZS 25,000, mara moja tu (`Payment.Purpose.CARD`, `FeeSchedule.card_fee`).
- Namba ya uanachama `TANPA/YYYY/NNNN`, inatolewa mara moja kiingilio kikithibitishwa.
- ID card: mbele Design 1 "Classic Official", nyuma Design 2 "Vital Signs" yenye QR halisi; kadi hiyo hiyo inaonyeshwa kwenye website (inageuka).
- Kadi haionyeshi email, simu, NIDA wala tarehe ya kuzaliwa, kwa usalama wa taarifa binafsi.
- Design: mandhari ya "vital signs" kwa rangi za logo; ECG inatumika tu pale yenye maana (Home hero, Verify, ID card, 404, admin), sio kila sehemu; kila sehemu ya kijani giza ina rangi moja (hakuna gradient/glow); gridi ya nyuma imefifishwa; logo watermarks zinabaki.
- Maneno: taarifa fupi zenye maana, si "story"; mteja huidhinisha maneno kabla hayajaandikwa.
- Django 5.2 + Python 3.13 kwa sababu django-unfold 0.111 inazihitaji.
- Ada za mkutano: bango rasmi ndilo chanzo (video ya mwaliko ina ada tofauti za members/non-members, mteja amechagua za bango).
- Malipo ya simu: ClickPesa ndiyo gateway kuu (AzamPay inatumika tu ClickPesa ikiwa imezimwa). Webhook haiaminiwi peke yake: kila mara tunauliza API ya ClickPesa (`sync()`), na kiasi lazima kilingane, vinginevyo inaenda kwa treasurer. Kila jaribio lina orderReference yake `<reference>X<n>`.

## 📐 Conventions
- Naming: snake_case (Python), CSS classes fupi kwa sehemu (`tp-*` = admin, `idc-*` = kadi, `j-*` = hatua 4).
- Mtindo wa code: Django views za kawaida (function views); CSS mpya inaongezwa mwisho wa `site.css` kwa sehemu yenye kichwa.
- Lugha ya UI: Kiingereza; mawasiliano na mteja ni Kiswahili.
- Git workflow: kazi kwenye branch `claude/new-session-sqpt0s`; inasukumwa `main` (Render auto-deploy) tu mteja akisema "sukuma".
- Kabla ya kubadilisha design/maneno: tengeneza mockup/screenshot (simu na laptop 1366×768) mteja aone kwanza.
- Epuka: kubuni maudhui, `seed_demo --members` kwenye production, `PAYMENT_SANDBOX=true` au `DJANGO_DEBUG=true` live, kugusa mpangilio wa simu unaporekebisha desktop.

## ✅ Hali ilivyo sasa
Imekamilika:
- Website ya umma (Home, About, Membership, Conferences, News, Gallery, Contact, Verify), design ya vital signs, responsive simu na laptop
- Usajili (wizard ya hatua 4), portal ya mwanachama, ukurasa wa kadi (`/portal/card/`), PDF ya ID card, verify kwa namba au QR
- Malipo: ClickPesa (USSD push + ukurasa wa kadi/bank, webhook yenye checksum, polling) imeandikwa, inasubiri keys za sandbox; Lipa/bank kwa uthibitisho wa treasurer, cash ya ofisini, sandbox ya majaribio; AzamPay (mbadala)
- Kurasa za malipo v2: tiketi ya kiasi, njia za kulipa kama tabs (Mobile money, Card & more, Lipa/bank, Test), simu inayokisia mtandao kwa namba, ukurasa wa kusubiri wenye simu + hatua 3 (polling kila 3s), risiti yenye stempu ya "Paid" na print
- Mikutano: usajili, malipo, badge PDF, check-in
- Admin (Unfold): dashboard v2 (hero moja ya kijani, quick actions 5, checklist yenye pete ya maendeleo, KPI kwa Fraunces), kitufe cha "Menu" chenye neno (`templates/unfold/helpers/welcomemsg.html`), dock ya chini kwenye simu/tablet (`templates/admin/base_site.html`), rangi za base zenye kijani (dark mode haina navy), members DB, export CSV, logout inayoonekana
- Deploy: Render + Supabase Postgres + Supabase Storage (live: tanpa.onrender.com)
- About: historia, vision/mission za PDF rasmi, core values 8, strategic commitments, timeline ya mikutano 1–5, waanzilishi 17, muundo wa uongozi (organogram), motto; vyote vinahaririwa kwenye Website settings
- Mkutano wa 5 (5–7 May 2027, PSSF Millennium Tower-1, Dar es Salaam) umewekwa kama mkutano ujao (usajili bado umefungwa)
- Cadres 3 (Nurse, Clinical Officer, Assistant Medical Officer), ada 2026 (kiingilio 20,000, ada ya mwaka 50,000), email na P.O. Box ya TANPA: zinaingizwa kwa data migration
- Kitufe cha kuona/kuficha password kwenye fomu zote za password (site.js)
- Mtiririko wa malipo: kiingilio 20,000 → Active + namba; ada ya mwaka 50,000 (kikumbusho kwenye portal); kitambulisho 25,000 (mara moja) → ID card
- Header: laptop = menu ya "editorial" (namba 01–06) yenye mega menu ya Membership (+ kadi ya mkutano ujao kutoka `next_event` context); simu = dock ya chini kama app (Home, Events, Verify, Portal, Menu) + menu ya skrini nzima (`partials/header.html`)
- Home: maandishi mafupi (who we are = aya ya kwanza ya historia + takwimu 2018/17/4; ID card = feature chips 4); vision/mission zinaonekana About tu; vichwa (h1, h2) kwa Fraunces, maneno ya msisitizo kwa Instrument Serif italic
- Portal: layout moja `members/_portal.html` (header fupi ya mwanachama, menu ya pembeni laptop / tabs zinazoteleza simu); Overview = takwimu 4 + orodha ya "To do" + kadi + mikutano + taarifa; Payments = jumla + orodha; `/portal/security/` = kubadili password (meter + match), password haionyeshwi kamwe (imesimbwa)
- Premium: page header mpya (logo watermark, ph-bar), Conferences featured + countdown, empty states (dot pattern), Add to calendar kwenye mkutano, fomu nyeupe, Join yenye rail ya muhtasari, ada kama "njia ya malipo" 01→02→03 (`core/_fees.html`, Home + Membership), status timeline, gallery hover, portal tiles
- Kasi: context ya site (SiteSettings + mkutano ujao) ina cache ya 30s (inafutwa ikihifadhiwa), badges za admin mara moja kwa request, picha za static ni WebP, picha mpya za admin zinapunguzwa zenyewe (`core/images.py`, max 1920px / 900px picha za mtu), prefetch ya kurasa kwa speculation rules
- Vitufe: `static/js/busy.js` (website + admin) huonyesha spinner na kuzuia kubonyeza mara 2
- Viongozi 9 (Patron, President, VP, General Secretary, Deputy Gen. Secretary, Treasurer, Asst. Treasurer, Publicity Sec., Deputy Publicity Sec.) wameingizwa kwa migrations `core/0007_leaders` + `0009` pamoja na picha zilizokatwa 3:4 (`core/leader_photos/`); About inawapanga kwa ngazi (`Leader.tier` kutoka jina la cheo): Patron (kadi kubwa ya kijani) → Executive leadership (President, VP) → Executive committee, zikiunganishwa kwa mstari wa organogram (`ld-*`); simu = kadi 2 kwa safu
- Mkutano wa 5: theme, workshop topics na akaunti ya NMB (inawasha tab ya bank kwenye checkout), kutoka bango rasmi (`core/0008`)
- Mikutano: jedwali la ada (`EventFee`: makundi, early/late, TZS/USD, members_only) linalobadilika lenyewe baada ya `Event.early_until`; usajili unamwacha mtu achague kundi (USD haiwezi kulipwa online); `Event.poster` + `Event.promo_video` (video ya mwaliko ndani ya fremu ya simu, `#invite`; kitufe "Watch the invitation" kwenye Home). Mkutano wa 5 umejazwa ada 6 za bango + video (`events/0003`, faili `events/promo/`)
- Tests 45 zinapita (zikiwemo 7 za ClickPesa na 3 za jedwali la ada)

Inaendelea:
- Premium redesign: kurasa zote zimepandishwa kwenye branch; inasubiri mteja aone na aseme "sukuma"
- Kujaza kupitia admin: simu, namba ya Lipa (bank ya NMB tayari)

## 🐛 Bugs zinazojulikana
- ClickPesa haijajaribiwa dhidi ya sandbox halisi (container ya dev haifikii api za ClickPesa); jaribio la kwanza ni kwenye Render.
- AzamPay haijajaribiwa dhidi ya akaunti halisi.

## 🎯 Hatua zinazofuata (kwa kipaumbele)
1. Kupakia bango la mkutano wa 5 kwenye admin (Events → Poster & video); kufungua usajili wa mkutano
2. TANPA kujaza kwenye admin: simu, namba ya Lipa
3. ClickPesa: TANPA kufungua akaunti → keys za sandbox kwenye Render env (`CLICKPESA_ENABLED=true`, `CLICKPESA_LIVE=false`) + webhook URL → kujaribu → KYC → `CLICKPESA_LIVE=true`
4. Email (SMTP) kwa password reset na risiti
5. Domain `tanpa.co.tz` kwenye Render, kisha `SITE_URL=https://tanpa.co.tz`; Render plan Starter ikienda live
6. Hiari: sahihi ya Katibu/Mwenyekiti kwenye kadi; Mr/Ms/Dr kwenye jina la kadi (kusubiri uamuzi)

_Ilisasishwa mwisho: 2026-12-11_
