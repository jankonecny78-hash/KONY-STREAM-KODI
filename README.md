# KONY STREAM pro Kodi (vývojová verze 0.2.0)

Neoficiální testovací doplněk pro Kodi 19+ (Python 3). Projekt je ve vývoji. Přehrávání ČT zatím **nebylo potvrzeno na všech zařízeních**. Prima+ a Oneplay zatím **nemají funkční přihlášení ani přehrávání**, pouze konfiguraci.

## Instalace a aktualizace přes vlastní Kodi repozitář

1. Stáhnout [KONY STREAM Repository ZIP](https://jankonecny78-hash.github.io/KONY-STREAM-KODI/repository.konystream-1.0.0.zip).
2. V Kodi: Doplňky → Instalovat ze souboru ZIP → vybrat soubor `repository.konystream-1.0.0.zip`.
3. Doplňky → Instalovat z repozitáře → **KONY STREAM Repository** → Doplňky videí → **KONY STREAM** → Instalovat.
4. Zkontrolovat nastavení aktualizací doplňků (automatická aktualizace nebo upozornění). Kodi dostupnost nových verzí pravidelně kontroluje, ne vždy okamžitě.

## Aktuálně implementováno
- Katalog ČT, epizody, oblíbené a historie.
- HLS / DASH předání do přehrávače (testovací).
- Samostatný test přehrávání veřejného videa a základní diagnostika.
- Nastavení služeb Prima+ a Oneplay jako připravené formuláře; integrace teprve vzniknou.

## Vývoj a vydávání

- Zdrojové soubory: `plugin.video.konystream/`
- Generátory: `tools/build_release.py`, `tools/build_repository.py`
- Publikovaná data pro GitHub Pages: `docs/`
- **Na GitHubu nastavte Settings → Pages → Deploy from a branch → main /docs**.
- Před novým vydáním upravte číslo verze v `plugin.video.konystream/addon.xml`, spusťte `python VYDAT_NOVOU_VERZI.py` a nahrajte změněný obsah `docs/` a zdroje na GitHub.
- Do veřejného repozitáře nedávejte hesla, API klíče, cookies ani soukromé soubory serveru.

## Poznámka
Neoficiální projekt, nespojený s ČT, Oneplay ani Prima+. Dostupnost streamů podléhá omezením poskytovatelů a podpoře přehrávače.
