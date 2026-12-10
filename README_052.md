# KONY STREAM Kodi 0.5.2 — redesign a opravena katalogova navigace

## Instalace bez ztraty dat

V Kodi 20: Doplňky > Instalovat ze souboru ZIP > plugin.video.konystream-0.5.2.zip.
NENI nutne odinstalovat predchozi verzi. Nemeni se Kodi user profile ani `addon_data`.

## Zmeny rozhrani

- Filmovy obraz a text na oddelenych plochach. Zadne prekryti hero textu pres obraz.
- Sirsi ceske nazvy v menu; pri focusu velmi kontrastni svetly vyber.
- Aktivni sekce menu ma tecku, i kdyz se kurzor presune na karty.
- Nyni prochazime 3 stranky po 6 redakcnich radach na uvod,
  dalsi 3 se nacitaji pri kliknuti na Filmy/Serialy/Dokumenty/Zanry.
- Tlacitko dole umoznuje nacitat dalsi stranky z ČT (max. offset 120).
- Pri vice radach pohyb sipkou DOLU ze spodni rady posune na dalsi,
  sipkou NAHORU z horni rady zpet.
- Zanry odpovidaji tematickym titulkovanym radam CT — nejsou kompletnim
  seznamem vsech dostupnych filmu CT.
- Klik na kartu zobrazi detail filmu / serialu, pak seriove sezony, epizody,
  herce a filmografii ze stavajici 0.5.0.
- Prehravani CT z verze 0.4.2 zcela beze zmeny (vcetne HLS/DASH nastaveni).
- TMDB klic zustava ulozen lokalne ve vlastnim nastaveni, neni soucasti ZIP.

## Overeni

- Kodi XML parsovatelne, aktivni nav a vyber fokusovane karty,
  strankovani, return, playback a porovnani geometrii testovano offline.
- Rendering nelze v automatizovanem prostredi spustit v realnem Kodi 20;
  po instalaci proveďte vizualni kontrolu z domovske obrazovky.

## GitHub

KONY_STREAM_GITHUB_052.zip obsahuje repozitar vcetne docs/ a version.json,
po kontrole ve Windows je mozne nahrat obsah do main.
