# KONY STREAM Kodi 0.4.0 – televizní grafické rozhraní

**Vývojová / testovací verze.** První nativní grafické okno Kodi vytvořené podle webového designu
KONY STREAM. Dosavadní přehrávání ČT, oblíbené, historie, nastavení služeb a 14denní politika
bezplatných aktualizací zůstávají zachovány.

## Co je v 0.4.0 nové
- Kodi WindowXMLDialog: vlastní celoobrazovkové menu bez WebView.
- Grafika podle stávajícího webu: fialový pás, logo, horní položky menu, velký hero banner, plakáty a spodní řada.
- Obrázky se načítají z aktuálního katalogu ČT; není nutné stahovat celý katalog.
- Výběr pořadu otevře detail se základními metadaty. Přehrání používá původní HLS/DASH handler 0.3.1.
- Přepínač do původního seznamového režimu: **KONY STREAM → Nastavení → Televizní grafické rozhraní** (vypnout).
- V Kodi v nabídce Doplňky lze i nadále zkontrolovat aktualizace z našeho repozitáře.

**Omezení této etapy:** Filmy/Seriály/Dokumenty jsou tematické výběry z aktuální nabídky ČT,
nikoli úplný archív; integrace Prima+/Oneplay a úplná filmografie TMDB budou doplněny.
Vzhled je navržený pro Full HD i 4K. Skutečné vykreslení musí být ověřeno na Kodi ve Windows/TV.

## Instalace z existujícího GitHub repozitáře
Kodi → Doplňky → Moje doplňky → Repozitáře doplňků → **KONY STREAM Repository**;
pak Dostupné aktualizace / Zkontrolovat aktualizace → **KONY STREAM 0.4.0**.
Repozitář se **neodinstalovává** a není nutné znovu instalovat předchozí verze.

## Obnova klasického menu, pokud grafika nefunguje
Doplňky → Moje doplňky → Doplňky videí → KONY STREAM → Konfigurovat →
**Televizní grafické rozhraní: vypnout**. Následující spuštění otevře původní seznam.
Pokud přepínač není dostupný, původní menu je automatický fallback při chybě vykreslení.



1. Stáhnout [KONY STREAM Repository ZIP](https://jankonecny78-hash.github.io/KONY-STREAM-KODI/repository.konystream-1.0.0.zip).
2. V Kodi: Doplňky → Instalovat ze souboru ZIP → vybrat soubor `repository.konystream-1.0.0.zip`.
3. Doplňky → Instalovat z repozitáře → **KONY STREAM Repository** → Doplňky videí → **KONY STREAM** → Instalovat.
4. Zkontrolovat nastavení aktualizací doplňků (automatická aktualizace nebo upozornění). Kodi dostupnost nových verzí pravidelně kontroluje, ne vždy okamžitě.

## Dosavadní funkce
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
