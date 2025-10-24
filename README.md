# Uherské Hradiště – Most (Webcam) Lane Monitor

Automatické vyhodnocování, zda se na mostě jezdí všemi pruhy (na základě veřejného snímku kamery).

- Zdrojový snímek: `http://webcam.supronet.eu/images/data/all_image/aktual/uhmormost.jpg`
- Perioda kontroly: **každých 10 minut** (GitHub Actions)
- Výstup: `docs/status.json`, `docs/latest.jpg`, `docs/annotated.jpg` a jednoduchá webová stránka `docs/index.html` (vhodné pro GitHub Pages).

## Jak to funguje
1. GitHub Actions stáhne snímek kamery.
2. `monitor.py` provede jednoduchou detekci „provozu v pruhu“ v definovaných oblastech (ROI) pomocí změny textury/pohybových indikátorů (edge density + kontrast) a skóre prahu.
3. Výsledek zapíše do `docs/status.json` a vytvoří `docs/annotated.jpg` s vykreslenými pruhy (zelený = aktivní, červený = neaktivní).
4. Stránka `docs/index.html` načte `status.json` a zobrazí stav.

## Rychlý start
1. Vytvoř nový GitHub repo a nahraj všechny soubory z tohoto balíčku.
2. V repo přejdi na **Settings → Pages** a nastav „Deploy from branch: `main`“ a folder `docs/`.
3. (Volitelné) Uprav `config.yaml` – hlavně souřadnice ROI obdélníků pro jednotlivé pruhy:
   - Otevři poslední `docs/latest.jpg` v prohlížeči,
   - uprav souřadnice (x, y, w, h) tak, aby každý obdélník pokrýval konkrétní jízdní pruh,
   - commitni změnu; workflow se spustí příště automaticky.
4. Hotovo: stránka na GitHub Pages bude ukazovat poslední stav.

## Lokální spuštění
```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python monitor.py
```
Výstupy najdeš v `docs/`.

## Nastavení metrik
- `edge_threshold`, `lane_score_threshold` v `config.yaml` určují citlivost.
- Pokud máš falešně pozitivní/negativní detekce, uprav **ROI** a případně prahy.

## Poznámky
- Analýza je **heuristická** (rychlá, bez těžkých AI modelů) – pro konzistentní úhel a scénu je spolehlivá.
- Kamera se aktualizuje každých ~10 minut; workflow je nastaveno na 10 min.
- Pokud dočasně chybí síť, skript selže tiše a zkusí to při dalším běhu.
