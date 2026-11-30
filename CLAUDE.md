# CLAUDE.md — TANPA (Website na Mfumo wa Wanachama)

Faili hili ni "kumbukumbu" ya project. Linasomwa kiotomatiki mwanzoni mwa kila session. Ni chanzo kikuu cha ukweli kuhusu project hii: lisome kwanza, liamini, na liweke likiwa sahihi.

## 🔒 SHERIA ZA KUDUMU (Claude: soma na fuata hizi kila session)

### A. Mwanzo wa session
- Soma faili hili lote kabla ya kufanya kitu chochote.
- Kama sehemu zilizo chini bado zina [placeholders]: chunguza code, jaza kila sehemu, commit na push, kisha nieleze kwa ufupi ulichojaza.
- Kama faili tayari limejazwa: nieleze kwa mistari 3-5 hali ilivyo sasa na hatua inayofuata, kisha niulize tuanze na nini. Usianze kazi kabla sijajibu.
- Usisome files nyingi bila sababu. Soma tu zinazohitajika kwa kazi iliyopo, ili kuokoa token.

### B. Wakati wa kazi
- Fuata Maamuzi muhimu na Conventions zilizo hapa chini. Usizijadili upya bila sababu.
- Ukitaka kufanya kitu kinachopingana na faili hili, niulize kwanza.
- Kabla ya mabadiliko makubwa (kufuta files, kubadilisha database schema, kubadilisha stack, ku-install dependencies mpya), nieleze mpango kwa ufupi na usubiri nikubali.
- Kazi ikiwa na hatua nyingi, fanya hatua moja baada ya nyingine na uthibitishe kila moja inafanya kazi.
- Majibu yawe mafupi na ya moja kwa moja. Usirudie code nzima kama umebadilisha mistari michache tu.

### C. Ku-update faili hili (kiotomatiki)
- Kila unapokamilisha kazi kamili (feature, bug fix, refactor, au badiliko la muundo), update faili hili KABLA ya ku-commit, na mabadiliko yake yaingie kwenye commit ile ile.
- Sehemu za ku-update: Hali ilivyo sasa, Hatua zinazofuata, Maamuzi muhimu, Bugs zinazojulikana, na Stack / Muundo / Commands / Env vars ikiwa zimebadilika.
- Usi-update kwa kila badiliko dogo (typo, mstari mmoja). Ni kwa kila kazi iliyokamilika tu.
- Nikisema "tumemaliza", fanya update ya mwisho, commit, push, kisha nionyeshe kwa ufupi ulichobadilisha.

### D. Ubora wa faili hili
- Andika hali ya sasa tu, sio historia ("leo tulifanya…" hapana).
- Lisizidi mistari ~200. Likikaribia, fupisha na ondoa maelezo yaliyopitwa na wakati.
- Usiguse sehemu ambazo hazijabadilika.
- KAMWE usiweke password, API keys, tokens, au data binafsi humu.

### E. Git
- Commit messages ziwe wazi, kwa mfano: `feat: ongeza login ya Google`, `fix: rekebisha hesabu ya bei`.
- Usi-push kwenye main moja kwa moja. Angalia sehemu ya Conventions.
- Usi-commit `.env` au files zenye siri.

---

## 📌 Project ni nini
Website na mfumo wa wanachama wa **TANPA** (Tanzania Association of Non Physician Anaesthetists), imetengenezwa na JamiiTek.
Kurasa za umma (habari, viongozi, mikutano, picha, mawasiliano) pamoja na portal ya wanachama: kujisajili, kulipa kiingilio na ada ya mwaka, hali Active/Non-Active, ID ya PDF yenye QR, na usajili/malipo ya mikutano yenye badge ya kuingia.
Hii ni project tofauti kabisa na repo ya michango ya harusi (`card`). Zisichanganywe.

## 🛠️ Tech stack
Lugha: Python 3.13
Frontend: Django templates + CSS/JS yetu (`static/css/site.css`, `static/js/site.js`)
Backend: Django 5.2 LTS, admin kwa theme ya `django-unfold`
Database: Supabase Postgres (`DATABASE_URL`); bila hiyo inatumia SQLite
Auth: Django auth; mwanachama anaingia kwa email au namba ya uanachama + password
Hosting / Deploy: Render (`render.yaml` Blueprint + `build.sh`), gunicorn, whitenoise
Huduma za nje: Supabase Storage (uploads zote), AzamPay (mobile money push), SMTP email
PDF / QR: reportlab + qrcode (`members/idcard.py`, `core/pdf/`)

## 📁 Muundo wa project
```
tanpa/       # settings, urls, wsgi/asgi
core/        # kurasa za umma, SiteSettings, Leader, Post, Gallery, Partner, ContactMessage, storage ya Supabase, seed_demo
members/     # Member, Cadre, Sequence (namba TANPA/YYYY/NNNN), portal, ID card PDF, uhakiki wa QR, import_members
payments/    # FeeSchedule, Payment, checkout, AzamPay, risiti, notifications
events/      # Event, EventRegistration, usajili wa mkutano, badge PDF, uhakiki/check-in
dashboard/   # /manage/: wanachama, malipo (thibitisha/kataa), mikutano, usajili
templates/   # HTML (core, members, payments, events, dashboard, admin, registration)
static/      # css, js, fonts, logo, picha za gallery
tests/       # test_flows.py, test_storage.py
```

## ▶️ Jinsi ya ku-run
```
pip install -r requirements.txt
python manage.py migrate && python manage.py seed_demo && python manage.py runserver
python manage.py collectstatic --no-input      # build (build.sh kwenye Render)
python manage.py test tests                    # majaribio 27, yote yanapita
python manage.py import_members members.csv --dry-run
```

## 🔑 Environment variables
Majina tu, bila values. Values zinakaa kwenye `.env` (ambayo haiko kwenye git). Mfano kamili: `.env.example`.

- `DJANGO_SECRET_KEY`, `DJANGO_DEBUG`, `DJANGO_ALLOWED_HOSTS`, `DJANGO_CSRF_TRUSTED_ORIGINS`: msingi wa Django
- `SITE_URL`: URL ya umma inayowekwa kwenye QR za ID na badge
- `DATABASE_URL`: Supabase Postgres (Session pooler)
- `SUPABASE_URL`, `SUPABASE_SERVICE_ROLE_KEY`, `SUPABASE_PUBLIC_BUCKET`, `SUPABASE_PRIVATE_BUCKET`: uploads
- `EMAIL_*`, `DEFAULT_FROM_EMAIL`: reset ya password na risiti
- `PAYMENT_SANDBOX`: kitufe cha "simulate payment" (iwe `false` production)
- `AZAMPAY_ENABLED`, `AZAMPAY_LIVE`, `AZAMPAY_APP_NAME`, `AZAMPAY_CLIENT_ID`, `AZAMPAY_CLIENT_SECRET`, `AZAMPAY_API_KEY`, `AZAMPAY_CALLBACK_TOKEN`: malipo ya simu
- `DJANGO_SUPERUSER_USERNAME/_EMAIL/_PASSWORD`: admin wa kwanza (build.sh)
- `RUN_SEED`, `DJANGO_HSTS_SECONDS`, `DJANGO_SSL_REDIRECT`, `DB_CONN_MAX_AGE`, `LOG_LEVEL`: hiari

## 🧭 Maamuzi muhimu
- Hakuna maudhui ya kubuni: kila kitu ambacho TANPA haijatoa kinabaki kitupu hadi kiwekwe kwenye admin, kwa sababu ni website ya chama halisi.
- Uploads zote ziko Supabase Storage (`tanpa-media` umma, `tanpa-private` siri kwa signed links), kwa sababu Render haina disk ya kudumu.
- Namba ya uanachama inatolewa baada ya kiingilio kuthibitishwa tu, kwa sababu mwanachama halisi ni aliyelipa.
- Hali Active = kiingilio + ada ya mwaka huu imelipwa; Non-active = mwaka huu haujalipwa; pia Pending na Suspended.
- ID ya PDF inapatikana kwa Active tu; QR inafungua ukurasa wa uhakiki unaoonyesha hali ya sasa, kwa sababu PDF inaweza kughushiwa.
- Malipo ya benki/Lipa namba yanathibitishwa kwa mkono na mweka hazina, kwa sababu AzamPay inahitaji KYC na bado haijajaribiwa live.
- Callback ya AzamPay inalindwa kwa token kwenye URL, ili POST za ovyo zikataliwe.
- Ada zinawekwa kwa kila mwaka kupitia FeeSchedule kwenye admin, si kwenye code.

## 📐 Conventions
Naming: snake_case kwa Python, PascalCase kwa models, TextChoices kwa status/aina
Mtindo wa code: logic ya biashara kwenye models/QuerySets (mfano `MemberQuerySet`), views ziwe nyembamba; maandishi ya website yanahaririwa kwenye SiteSettings
Lugha ya UI: Kiingereza (`LANGUAGE_CODE = en-us`), timezone Africa/Dar_es_Salaam
Git workflow: kazi kwenye branch, kisha PR/merge kwenda `main`
Epuka: kubuni maudhui ya TANPA; kuweka data halisi za wanachama kwenye git; kuonyesha simu/email kwenye kurasa za umma; kuamini callback ya malipo bila kuithibitisha; `PAYMENT_SANDBOX=true` production

## ✅ Hali ilivyo sasa
Imekamilika:
- Kurasa za umma: home, about, membership na ada, mikutano, habari, gallery, contact
- Usajili wa mwanachama, portal, login kwa email/namba, reset ya password, historia ya malipo na risiti
- Hali Active/Non-active/Pending/Suspended, ID card PDF (mbele/nyuma) yenye QR na ukurasa wa uhakiki
- Mikutano: usajili (bei ya mwanachama/asiye mwanachama), malipo, badge PDF yenye QR, check-in
- Malipo: AzamPay push, benki/Lipa namba kwa slip, taslimu kwa staff, sandbox
- Admin (Unfold): launch checklist, KPIs, chati, export CSV/Excel; dashboard ya `/manage/`
- `import_members` kwa orodha ya zamani, `seed_demo` kwa maudhui halisi ya kuanzia
- Deploy ya Render + Supabase imeandaliwa; majaribio 27 yanapita

Inaendelea:
- Kusubiri maudhui na akaunti kutoka TANPA (angalia chini)

## 🐛 Bugs zinazojulikana
- AzamPay haijajaribiwa kwenye akaunti halisi: ijaribiwe sandbox kabla ya kwenda live.
- Render free plan inalala baada ya ~15 dk; callback za AzamPay zinahitaji plan ya Starter.

## 🎯 Hatua zinazofuata (kwa kipaumbele)
1. Kupata kutoka TANPA: maelezo ya chama, dira/dhima, cadres, viongozi na picha, mawasiliano, ada, ada za mikutano, akaunti ya benki/Lipa namba
2. Akaunti ya AzamPay merchant (KYC) na kujaribu sandbox
3. Kuunda Supabase project (DB + buckets) na ku-deploy Render
4. Kuingiza orodha ya wanachama waliopo kwa `import_members`
5. Domain `tanpa.co.tz` + DNS + `SITE_URL`, na barua pepe za ofisi
6. Kumaliza launch checklist kwenye admin, kupima, kutoa mafunzo, kukabidhi

Ilisasishwa mwisho: 30 Novemba 2026 (Claude ataisasisha kila update).
