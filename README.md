# Kodi 0.4.2 – kompatibilita přehrávání s Kodi 20

Při používání ČT v KONY STREAM se některým uživatelům pravidelně zasekává obraz, zatímco zvuk jde dál. Verze 0.4.2 opravuje parametr `inputstream.adaptive.manifest_type`, který Kodi 20 vyžaduje; 0.4.1 jej chybně vynechala. Volba HLS přes InputStream Adaptive a volitelně DASH zůstává dostupná. Toto je testovací alternativní metoda přehrávání, nikoli garantované odstranění problému.

**Doporučený test:** Nastavení doplňku → „Přehrávat ČT HLS přes InputStream Adaptive“ ZAPNUTO, „ČT: upřednostnit DASH“ VYPNUTO. Přehraj stejný pořad alespoň 2 minuty. Potom srovnej s FFmpeg (vypnout první přepínač) nebo DASH (zapnout druhý přepínač).

**Nevypínej globální hardwarovou akceleraci automaticky všem uživatelům**. DXVA2 je systémové nastavení Kodi a výsledek závisí na ovladači, GPU a kodeku. Na tomto konkrétním Windows PC uživatel pozoroval zlepšení po jejím vypnutí.

# KONY STREAM pro Kodi (vývojová verze 0.4.2)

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
