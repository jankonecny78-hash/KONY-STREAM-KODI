# Vydání KONY STREAM 0.4.0 na GitHub

Repozitář: https://github.com/jankonecny78-hash/KONY-STREAM-KODI

1. V počítači rozbal balíček `KONY_STREAM_GITHUB_040.zip`.
2. V GitHub repozitáři otevři **Add file → Upload files**.
3. Nahraj soubory a složky z rozbaleného archivu do **kořene repozitáře**.
   Důležité jsou `plugin.video.konystream/`, `docs/`, `tools/`, `tests/`, `README.md`.
   Zachovej stejné cesty. `docs/` není potřeba vyprázdnit – nové soubory přepiš.
4. Zkontroluj, že se v přehledu uploadu objeví:
   - `docs/addons.xml`
   - `docs/addons.xml.md5`
   - `docs/version.json`
   - `docs/plugin.video.konystream/plugin.video.konystream-0.4.0.zip`
   - `plugin.video.konystream/addon.xml`
   - `plugin.video.konystream/resources/lib/tv_ui.py`
   - `plugin.video.konystream/resources/skins/Default/1080i/KonyStreamHome.xml`
5. Klikni **Commit changes** přímo na větvi `main`.
6. GitHub Pages už je nastavený `main /docs`; musí se znovu zveřejnit po commitu.
7. Ověř v prohlížeči:
   https://jankonecny78-hash.github.io/KONY-STREAM-KODI/version.json
   `latest_version` musí být `0.4.0`.
8. V Kodi: Doplňky → Moje doplňky → Repozitáře doplňků → KONY STREAM Repository →
   **Zkontrolovat aktualizace**. Aktualizaci doplňku pak nainstaluj.

KONZERVATIVNÍ VARIANTA: Pokud webový GitHub upload nepřepíše starší soubor,
zkontroluj přímo `docs/addons.xml` na webu GitHubu, případně použij GitHub Desktop.

Neukládej do GitHubu žádné heslo ani PIN. Aktualizace jsou vždy zdarma.
