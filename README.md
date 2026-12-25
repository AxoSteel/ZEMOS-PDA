# ZEMOS PDA

Samodzielna aplikacja okienkowa w stylu terenowego PDA dla Arch Linux. Interfejs powstał w Pythonie i Qt 6. Do wyboru są motywy Zona, Bursztyn, Arktyka i Emisja. Pliki otwierają się w oknie ZEMOS, a nie w programach domyślnych systemu.

![Pulpit ZEMOS PDA w motywie Zona](pulpit.png)

## Instalacja na Arch Linux

W sesji graficznej wykonaj poniższe polecenia. Do sklonowania prywatnego repozytorium potrzebujesz dostępu do niego w GitHubie.

```bash
sudo pacman -Syu --needed git python pyside6 qt6-webengine qt6-multimedia qt6-multimedia-ffmpeg qt6-svg glib2 xdg-utils libreoffice-fresh
git clone https://github.com/AxoSteel/ZEMOS-PDA.git
cd ZEMOS-PDA
./install.sh
```

Po instalacji **otwórz ZEMOS PDA z menu aplikacji systemu**. Nie potrzebujesz otwartego terminala. Możesz przypiąć ikonę do panelu. Jeśli pobierasz ZIP, rozpakuj go i uruchom `sh install.sh` w katalogu projektu. Instalator działa bez sudo, dodaje ikonę, pozycję w menu i obsługę „Otwórz za pomocą ZEMOS PDA”. Nie zmienia domyślnych programów systemu.

Pakiet `libreoffice-fresh` (lub `libreoffice-still`) jest używany wyłącznie jako bezokienkowy renderer plików ODG. Pozostałe formaty obsługuje Qt wewnątrz aplikacji.

## Obsługa

- **Pulpit** pokazuje czas, datę, wolne miejsce na partycji katalogu domowego i dekoracyjny radar. Przyciski prowadzą do plików, przeglądarki i gier.
- **Foldery** obsługują wpisywanie ścieżek, dwuklik oraz Enter. Po otwarciu pliku widok przełącza się na wbudowany podgląd w tej samej zakładce. Przycisk „← Foldery” wraca do listy i zatrzymuje multimedia. Nie otwiera się osobne okno innego programu.
- **Przeglądarka** otwiera Google w domyślnej przeglądarce. Dodaj własne zakładki HTTP lub HTTPS. Dwuklik otwiera zakładkę. Motyw i zakładki są zapisywane lokalnie w ustawieniach Qt, zwykle w ~/.config/ZEMOS/PDA.conf.
- **Aplikacje** wyszukują zainstalowane programy, w tym Discord i Steam, na podstawie wpisów .desktop. Wybierz „Gry Steam”, aby wyświetlić lokalne instalacje z manifestów Steam. Po instalacji gry kliknij „Odśwież”. Uruchamianie wymaga obsługi adresów steam:// przez klienta Steam. Przycisk „Biblioteka Steam” otwiera pełną bibliotekę w kliencie.

## Wbudowane przeglądarki plików

| Format | Obsługa w ZEMOS |
|---|---|
| TXT, MD, CSV, LOG, JSON, XML, skrypty | Podgląd tekstu, w tym polskich znaków, bez wykonywania kodu |
| MP3, WAV, FLAC, OGG | Odtwarzacz z pauzą, przewijaniem i głośnością |
| MP4, MKV, WEBM | Odtwarzacz wideo w zakładce Foldery |
| PDF | Wielostronicowy podgląd i zmiana powiększenia |
| ODG | Rendering w tle do tymczasowego PDF, który jest wyświetlany w ZEMOS; oryginał nie jest zmieniany |
| PNG, JPG, WEBP, BMP i inne obsługiwane obrazy | Wbudowany podgląd graficzny |

Obsługa kodeków zależy od backendu Qt Multimedia. Pliki nieobsługiwane pokazują komunikat z informacją o formacie; nie są przekazywane do innych aplikacji. Funkcje Przeglądarki i Aplikacji nadal uruchamiają wybrane przez użytkownika programy i gry zgodnie z przeznaczeniem.

## Testy i aktualizacja

`/usr/bin/python3 -m unittest -v` uruchamia testy bez ekranu. Testy obejmują rzeczywiste pliki tekstowe, obraz, PDF, ładowanie MP3/MP4 (z zainstalowanym ffmpeg) i ścieżkę renderowania ODG. Test procesu ODG wykorzystuje kontrolowany renderer testowy; podgląd prawdziwego ODG wymaga działającego LibreOffice.

Aby zaktualizować poprzednią wersję, najpierw zainstaluj zależności z pierwszego polecenia, a w katalogu repozytorium wykonaj `git pull --ff-only && ./install.sh`. Motyw i zakładki zostaną zachowane. Aby odinstalować, usuń ~/.local/bin/zemos-pda, ~/.local/share/zemos-pda i ~/.local/share/applications/zemos-pda.desktop (lub odpowiednie ścieżki w XDG_DATA_HOME).
