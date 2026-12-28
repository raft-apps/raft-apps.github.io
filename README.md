# Raft

**<https://raft-apps.github.io>**

A shelf of free, open-source programs people made with AI, sorted in plain language. You can take a whole program, or only one tool from inside it (OCR, speech to text, object detection and others), and copy a ready-made prompt that helps your AI assistant bring it into your own project.

[Versiunea în română este mai jos.](#română)

- No account, no ads, 12 languages.
- Visitors can rate each tool with stars and leave comments.
- The list updates itself every night from GitHub. There is no server to look after and nothing to pay.

## Which projects get in

- they have a clear open-source licence and at least 25 stars;
- they were created in 2025 or later, are more than 30 days old and were updated in the last 120 days;
- there is a public sign of AI work: commits co-signed by Claude, Cursor, Copilot and others, a `CLAUDE.md` or `AGENTS.md` file, or the `vibe-coded` topic;
- they are not about a blocked subject (adult content, piracy, cheating, trading bots and a few others).

Tools are recognised automatically, so some are missed and some are wrong. Nobody reviews the code of the listed projects: check a project before you install it.

## Add, remove or report a project

- **Add yours:** paste its link at <https://raft-apps.github.io/#/add>. Your own project does not need 25 stars.
- **Remove yours:** open it on the site, choose "Report a problem", then "It is my project and I want it removed".
- Both open a GitHub issue here, which a bot answers within minutes.

## Run it on your computer

Open `site/index.html`. To gather the list yourself you need Python 3 and the GitHub CLI (`gh`), signed in; the scripts have no other dependencies.

```
python scripts/update.py                   # everything: gather, look for tools, rebuild the pages
python scripts/update.py --only-build      # only rebuild the pages
python -m unittest discover -s scripts     # tests
```

The full list is at [projects.json](https://raft-apps.github.io/data/projects.json) and the tools at [tools.json](https://raft-apps.github.io/data/tools.json).

To add a language, copy `site/i18n/en.js`, translate it and add the language to `LANGUAGES` in `site/app.js`.

## Licence

The code of this site is under the [MIT licence](LICENSE). The listed projects belong to their authors, each under its own licence. The site was written with Claude Code.

---

# Română

Un raft cu programe gratuite, open source, la care s-a lucrat cu AI. Site-ul este format din fișiere simple, fără server propriu și fără costuri. Doar steluțele și comentariile stau într-o bază de date gratuită (Firebase).

## Cum îl vezi

Online, la <https://raft-apps.github.io>, sau pe calculatorul tău: deschide `site/index.html` cu dublu clic.

Site-ul are două părți:

- **Programe**: proiecte întregi, pe categorii.
- **Instrumente**: părți pe care le poți lua dintr-un program (OCR, detectare de obiecte, voce în text și altele), cu scopul lor (facturi, cărți, ședințe) și fișierele din cod în care se află.

Din listă se pot copia mai multe instrumente odată. Când mai multe fac același lucru, textul îi cere AI-ului să le compare cu proiectul tău și să aleagă singur.

## Ce se întâmplă singur

După publicare, GitHub rulează gratuit doi pași:

- **`update.yml`**: în fiecare noapte adună proiectele, reface paginile și le publică. La fiecare câteva ore aduce și steluțele și comentariile noi. Dacă lipsesc brusc peste 30% din proiecte, se oprește și rămâne site-ul de ieri.
- **`answers.yml`**: răspunde în câteva minute la „Adaugă proiectul tău” și „Raportează”, în limba celui care a trimis.

Ce poți face tu, dar nu ești obligat:

- pui eticheta `hide` pe o raportare: proiectul dispare; eticheta `keep`: rămâne, orice s-ar raporta;
- ștergi un comentariu direct din consola Firebase.

Regulile robotului:

| Situație | Ce face |
|---|---|
| Autorul își trimite proiectul | Intră dacă are licență, descriere și este actualizat; nu are nevoie de 25 de stele |
| Altcineva propune un proiect | Intră doar dacă este din 2025 încoace și se vede public că a fost făcut cu AI |
| Proiect mai nou de 30 de zile | Este acceptat și apare singur când împlinește 30 de zile |
| Autorul cere scoaterea | Dispare la următoarea actualizare |
| Trei oameni diferiți raportează un proiect | Este ascuns (conturile GitHub mai noi de 90 de zile nu se numără) |
| Comentariu cu link, e-mail, telefon sau insulte | Nu apare |
| Trei oameni diferiți raportează un comentariu | Este ascuns |
| Multe steluțe deodată | Se numără cel mult 20 pe zi pentru un instrument |

Fără conturi, voturile repetate și comentariile urâte pot fi limitate, nu oprite de tot.

## Cum rulezi totul pe calculatorul tău

Ai nevoie de Python și de GitHub CLI (`gh`), conectat la contul tău.

```
python scripts/update.py                   # tot: adună, caută instrumentele, reface paginile
python scripts/update.py --only-build      # doar reface paginile, după o modificare
python -m unittest discover -s scripts     # verificări
```

## Cum este publicat

- Site-ul se află la <https://raft-apps.github.io>, din ramura `gh-pages`, pe care o reface `update.yml`.
- Datele de lucru dintre o noapte și alta stau în release-ul `working-data`.
- Etichetele `hide` și `keep` se pun pe raportări, din pagina Issues.

Steluțele și comentariile stau în proiectul Firebase `raft`, pe planul gratuit Spark, cu autentificarea „Anonymous” pornită. Regulile bazei sunt cele din `scripts/firebase-rules.json`; dacă le schimbi, se lipesc din nou în [consola Firebase](https://console.firebase.google.com), la Realtime Database → Rules. Adresa bazei și cheia web sunt în `settings.json`. Cheia este publică prin natura ei: protecția o fac regulile. Dacă golești cele două valori, steluțele și comentariile se ascund de pe site.

## Ce proiecte intră

- au o licență open source clară și cel puțin 25 de stele;
- au fost create din 2025 încoace, sunt mai vechi de 30 de zile și au fost actualizate în ultimele 120 de zile;
- există un semn public că s-a lucrat cu AI: modificări semnate de Claude, Cursor, Copilot etc., un fișier `CLAUDE.md` sau `AGENTS.md`, ori eticheta `vibe-coded`;
- nu țin de subiectele blocate (conținut pentru adulți, piraterie, trișat, boți de tranzacționare și altele).

Regulile sunt la începutul fișierelor `scripts/fetch.py` și `scripts/build.py`. Codul proiectelor nu este verificat, iar site-ul spune asta pe fiecare pagină.

## Cum sunt recunoscute instrumentele

Un instrument apare doar dacă există o dovadă: proiectul folosește o bibliotecă cunoscută pentru el, autorul îl numește în descriere sau etichete, ori README-ul îl numește de cel puțin două ori și există fișiere de cod cu numele lui. Recunoașterea este automată, deci poate greși sau rata ceva. Regulile sunt în `scripts/tools.py`.

Limba contează doar la instrumentele care lucrează cu text sau voce: OCR, voce în text, citire cu voce tare și traducere. Un OCR făcut pentru chineză este ascuns celor care caută pentru română, iar un buton îl poate arăta. Detectarea obiectelor, decuparea fundalului și celelalte apar din orice aplicație, indiferent de limba ei.

## Unde e fiecare lucru

| Loc | Ce conține |
|---|---|
| `site/` | Site-ul care va fi publicat |
| `site/i18n/` | Textele, câte un fișier pentru fiecare limbă |
| `site/data/projects.json` | Lista completă, ușor de citit de un AI |
| `site/data/tools.json` | Instrumentele găsite în fiecare proiect |
| `site/data/comments.json` | Comentariile care au trecut de filtre |
| `scripts/` | Adunarea, filtrarea, robotul de răspunsuri și verificările |
| `.github/workflows/` | Pașii care rulează singuri pe GitHub |
| `data/requests.json` | Proiecte adăugate, ascunse sau păstrate la cerere |
| `settings.json` | Adresa bazei de date pentru steluțe și comentarii |
| `data/` | Fișiere intermediare |

Pentru o limbă nouă: copiază `site/i18n/en.js`, tradu textele și adaugă limba în `LANGUAGES` din `site/app.js`.

## Licența

Codul acestui site are [licența MIT](LICENSE): oricine îl poate folosi și modifica. Proiectele din listă aparțin autorilor lor, fiecare cu licența lui.
