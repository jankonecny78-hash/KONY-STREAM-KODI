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


---

## Historie předchozího projektu

## Nově skutečně upravené XML a Python v 0.5.1

- `resources/skins/Default/1080i/KonyStreamHome.xml` je nově navržené 1920×1080 prostředí pro Kodi: tmavý horní pruh, hero banner, dvě samostatné vodorovné řady a dvě rozlišitelné navigační zóny (panel ID 500 a 501).
- `resources/lib/tv_ui.py` nyní skutečně plní obě řady rozdílnými položkami ČT. Nejde pouze o grafický náhled.
- Nastavení Kodi obsahuje samostatnou kartu TMDB pro v3 API klíč či v4 Read Access Token.
- Funkce přehrávání z 0.4.2 nejsou pozměněné. Ověření v Kodi 20.2 na Windows je nutné.

# KONY STREAM Kodi 0.5.1 – nové hlavní TV prostředí + TMDB nastavení

**Vývojová testovací verze pro Kodi 20+ (Python 3).** Podklad vychází z funkčního přehrávání ČT ve verzi 0.4.2 a **nemění** jeho stream resolver ani HLS/DASH předání. V Kodi je nutné ověřit vizuální rozložení a chování na skutečné televizi.

## TV ovládání

- V úvodním televizním katalogu stiskni OK na filmu či seriálu → **nové celoobrazovkové okno detailu**.
- Film → **Přehrát film** → přehrávač ČT z 0.4.2.
- Seriál → **Vybrat sérii** → **grafické karty seriálových řad** → zvol sérii → **grafický přehled epizod** s fotografií, popisem, délkou (pokud dostupná) → vyber epizodu.
- V detailu se zobrazí klikací fotografie herců a režisérů, pokud se pro pořad spolehlivě podaří dohledat metadata TMDB.
- Kliknutí na osobu → její **profil a filmografie**; díla mimo aktuální ČT katalog mají pouze informační detail, přehrávání se nevymýšlí.
- Šipky/OK/Zpět ovládají grafické okno; původní seznam slouží jako záloha při chybě vykreslení.

## Volitelné TMDB fotografie herců a filmografie

1. V Kodi otevři **KONY STREAM → Nastavení → Přihlašovací údaje**.
2. Do pole **TMDB API klíč (nepovinný – fotografie herců a filmografie)** vlož vlastní TMDB v3 API klíč (32 hexadecimálních znaků).
3. Klíč lze získat u svého účtu na [TMDB](https://www.themoviedb.org/settings/api). Bez vlastního klíče zůstanou filmové detaily a epizody ČT funkční, ale fotky obsazení nebudou dostupné.
4. Údaje z TMDB jsou přiřazovány jen při spolehlivé shodě názvu, není tedy garantováno přiřazení u každého pořadu.

**TMDB:** This product uses the TMDB API but is not endorsed or certified by TMDB. TMDB vyžaduje uvedení zdroje, použití schváleného loga a dodržení licenčních podmínek; pro komerční použití může vyžadovat licenci. Viz [oficiální TMDB FAQ](https://developer.themoviedb.org/docs/faq). API klíče, cookies a hesla nikdy neposílejte na veřejný GitHub.

# Kodi 0.4.2 – kompatibilita přehrávání s Kodi 20

Při používání ČT v KONY STREAM se některým uživatelům pravidelně zasekává obraz, zatímco zvuk jde dál. Verze 0.4.2 opravuje parametr `inputstream.adaptive.manifest_type`, který Kodi 20 vyžaduje; 0.4.1 jej chybně vynechala. Volba HLS přes InputStream Adaptive a volitelně DASH zůstává dostupná. Toto je testovací alternativní metoda přehrávání, nikoli garantované odstranění problému.

**Doporučený test:** Nastavení doplňku → „Přehrávat ČT HLS přes InputStream Adaptive“ ZAPNUTO, „ČT: upřednostnit DASH“ VYPNUTO. Přehraj stejný pořad alespoň 2 minuty. Potom srovnej s FFmpeg (vypnout první přepínač) nebo DASH (zapnout druhý přepínač).

**Nevypínej globální hardwarovou akceleraci automaticky všem uživatelům**. DXVA2 je systémové nastavení Kodi a výsledek závisí na ovladači, GPU a kodeku. Na tomto konkrétním Windows PC uživatel pozoroval zlepšení po jejím vypnutí.

# KONY STREAM pro Kodi (vývojová verze 0.5.0)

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

## Verze 0.3.0 – tematické kategorie ČT
- ČT > Tematické kategorie: rozdělení zveřejněných výběrů podle slov v jejich původních názvech.
- Záměrně **nejde o úplný žánrový katalog všech pořadů ČT**. Ten je další etapou integrace.
- Přehrávání HLS/DASH zachováno přesně z 0.2.0.
- Aktualizace se zveřejňuje změnou `addon.xml` verze, `docs/addons.xml`, `docs/addons.xml.md5` a novým ZIP v `docs/plugin.video.konystream/`.


## Aktualizace a popis změn
- Od 0.3.0: při prvním spuštění po aktualizaci Kodi zobrazí seznam změn.
- Na GitHub Pages se publikuje `docs/version.json`. Doplněk jej kontroluje, upozorní na novou verzi a po 14 dnech od vydání nové verze zablokuje vstup do katalogu (pokud má dostupné metadata).
- Aktualizace jsou vždy zdarma; dobrovolná podpora není podmínkou.
- Pokud GitHub není dostupný a nejsou ani metadata v lokální cache, doplněk přístup neblokuje. Toto pravidlo nelze v klientském open-source doplňku technicky vynutit při trvalém odpojení.
- Od verze 0.3.1 lze dobrovolně zadat 16místný PaysafeCard PIN. Po potvrzení odejde přes HTTPS na JK server, který jej předá adresátovi e-mailem. Nikdy se neukládá na GitHub. PIN má hodnotu hotovosti a odeslání nelze vrátit.
- ČT nadále zůstává jediným skutečně implementovaným poskytovatelem obsahu; Prima+ a Oneplay jsou zatím pouze připravené položky.

## Dobrovolná podpora 0.3.1
- V Kodi: **Podpořit vývoj / napsat zprávu** → **Dobrovolný příspěvek PaysafeCard** → „Sem vlozte PIN“.
- Zpráva nebo 16místný PIN se odešle jen po výslovném potvrzení. Pro PIN: příjemce `akv7v@seznam.cz`, předmět `KA`, tělo tvoří jen PIN.
- Všechny aktualizace i používání doplňku jsou vždy zdarma a bez příspěvku.
- Backend je součástí samostatného balíčku JK SERVER, nikoli GitHub Pages.
- PINy jsou hodnotou hotovosti. Přenos e-mailem vystavuje kód riziku převzetí; použijte jen s výslovným souhlasem odesílatele.
