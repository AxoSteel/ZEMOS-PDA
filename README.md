# ZEMOS PDA

Polski pulpit w stylu terenowego PDA dla Arch Linux. Interfejs powstał w Pythonie i Qt 6. Do wyboru są motywy Zona, Bursztyn, Arktyka i Emisja.

![Pulpit ZEMOS PDA w motywie Zona](pulpit.png)

## Instalacja na Arch Linux

W sesji graficznej wykonaj poniższe polecenia. Do sklonowania prywatnego repozytorium potrzebujesz dostępu do niego w GitHubie.

```bash
sudo pacman -Syu --needed git python pyside6 glib2 xdg-utils
git clone https://github.com/AxoSteel/ZEMOS-PDA.git
cd ZEMOS-PDA
./install.sh
~/.local/bin/zemos-pda
```

Jeśli pobierasz ZIP, rozpakuj go i zamiast klonowania otwórz terminal w katalogu z plikiem zemos.py. Uruchom `sh install.sh`. Instalator działa bez sudo i dodaje ZEMOS PDA do menu aplikacji. Projekt możesz też uruchomić bez instalacji poleceniem `/usr/bin/python3 zemos.py`.

## Obsługa

- **Pulpit** pokazuje czas, datę, wolne miejsce na partycji katalogu domowego i dekoracyjny radar. Przyciski prowadzą do plików, przeglądarki i gier.
- **Foldery** obsługują wpisywanie ścieżek, dwuklik oraz Enter. TXT, MP3, MP4, PDF, ODG i inne formaty otwierają się w programach przypisanych w systemie. Jeśli brakuje programu, możesz zainstalować np. Mousepad, mpv, Okular lub LibreOffice Draw (pakiet libreoffice-fresh).
- **Przeglądarka** otwiera Google w domyślnej przeglądarce. Dodaj własne zakładki HTTP lub HTTPS. Dwuklik otwiera zakładkę. Motyw i zakładki są zapisywane lokalnie w ustawieniach Qt, zwykle w ~/.config/ZEMOS/PDA.conf.
- **Aplikacje** wyszukują zainstalowane programy, w tym Discord i Steam, na podstawie wpisów .desktop. Wybierz „Gry Steam”, aby wyświetlić lokalne instalacje z manifestów Steam. Po instalacji gry kliknij „Odśwież”. Uruchamianie wymaga obsługi adresów steam:// przez klienta Steam. Przycisk „Biblioteka Steam” otwiera pełną bibliotekę w kliencie.

## Testy i aktualizacja

`/usr/bin/python3 -m unittest -v` uruchamia testy bez ekranu. Wywołania zewnętrznych aplikacji są symulowane.

Aby zaktualizować instalację z Git, wykonaj w katalogu projektu `git pull --ff-only && ./install.sh`. Aby odinstalować, usuń ~/.local/bin/zemos-pda i ~/.local/share/applications/zemos-pda.desktop.
