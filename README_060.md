# KONY STREAM Kodi 0.6.0 – CINEMA (testovací vydání)

## Instalace

1. V Kodi: Doplňky → Instalovat ze souboru ZIP.
2. Vybrat `plugin.video.konystream-0.6.0.zip`.
3. Není nutné odinstalovat 0.5.2. Nezasahuje do uživatelských nastavení ani do uloženého TMDB klíče.
4. Zkontrolovat KONY STREAM → Domů. Ověřit šipky, žánry, dvě řady obalů, více výběrů, detail filmu a přehrávání stejné ČT epizody jako dříve.

## Nové hlavní rozhraní

- Zcela nový soubor `resources/skins/Default/1080i/KonyStreamCinema.xml` a logika `resources/lib/tv_cinema.py`.
- Pouze levý panel: Domů, Filmy, Seriály, Dokumenty, Žánry, Můj seznam, Historie, Hledat, Nastavení. Žádné duplikované horní menu.
- Trvale zvýrazněná aktivní sekce; výrazná fialová fokusovaná položka, včetně ovládání ovladačem.
- Velký obraz ČT pořadu, detail a přímé spuštění filmu nebo detail seriálu.
- Devět žánrových dlaždic dostupných i uvnitř sekcí.
- Dvě obrazovkové vodorovné řady svislých karet, další se posouvají dolů.
- Oficiální TMDB plakát, pokud byl v minulosti nalezen a uložen **na základě přesné shody titulu**. Jinak obrázek ČT vyplní svislou kartu ořezem bez deformace.
- Načítá více skutečných redakčních výběrů ČT, ne jen 10 karet z jedné stránky. Další výběry lze načíst tlačítkem.

## Stav služeb a omezení

- **ČT iVysílání:** Připojeno. Používá stávající veřejná data ČT; jde o tematické výběry ČT, nikoli celý archiv.
- **Prima+/iPrima a Oneplay:** Vlevo připravené pozice; konektory nejsou součástí 0.6.0. Kliknutí zobrazuje informaci „připravujeme“. Není vytvářen nepravý obsah ani nefunkční přehrávání.
- **Žánry:** U ČT jsou nyní vybrané jen podle skutečných tematických výběrů nebo již načtených metadat pořadů. Nejde o kompletní filtry všech filmů podle všech žánrů; další plnění katalogu je samostatná etapa.
- **Detaily filmů a seriálů:** Ponechána již existující grafická implementace 0.5.2; po ověření této hlavní obrazovky budeme navrhovat detailní stránku zvlášť, jak bylo domluveno.
- **Přehrávání:** Kód HLS/DASH z 0.4.2 (s kompatibilitou Kodi 20) nezměněn. Doporučené nastavení z testu: InputStream Adaptive pro HLS zapnuto, DASH upřednostnit vypnuto, DXVA2 na ověřeném Windows PC vypnuto.
- Bez svého TMDB klíče běží katalog ČT dál. Klíč zůstává uložen jen v Kodi nastavení uživatele a není součástí ZIP ani GitHubu.

## Základní kontrola před vydáním na GitHub

Spustit `python -m unittest discover -s tests -v`. Testy neznamenají, že XML již bylo vizuálně zobrazené v reálném Kodi 20.
Po screenshotu z Kodi případně upravíme fokusu a rozměry před zveřejněním na GitHub.
