# kodi-addon-deutschlandfunk
KODI Addon für Deutschlandfunk, Deutschlandfunk Kultur und Deutschlandfunk Nova für Livestream und Podcasts

Dieses Projekt stellt ein Addon für das KODI Mediacenter bereit, mit dem die Radioprogramme des Deutschlandfunks gehört werden können. Es können sowohl die Live Streams vom Deutschlandfunk, Deutschlandfunk Kultur und Deutschlandfunk Nova als auch sämtliche Podcasts der Sender bezogen werden.

## Features
* Live-Streams der Radiosender Deutschlandfunk, Deutschlandfunk Kultur und Deutschlandfunk Nova
* Streamen aller Podcasts dieser Sender
* Aktuelle abspielbare Beiträge von den Startseiten der drei Sender
* Themen aus der Navigation von Deutschlandfunk und Deutschlandfunk Nova sowie von der Deutschlandfunk-Kultur-Startseite

Themen sind nach Titel sortiert. Deutschlandfunk- und Nova-Beiträge erscheinen nach
Veröffentlichungsdatum (neueste zuerst), Kultur-Beiträge in der Reihenfolge
der Startseite. Nova lädt die Artikelseiten, um die Veröffentlichungsdaten zu
ermitteln; Beiträge ohne ermittelbares Datum stehen am Ende.

## Tests
`python -m unittest discover -s tests -v` führt auch Live-Integrationstests
für die aktuellen Beiträge und Themen aller drei Sender aus.
Dafür sind Internetzugang,
`requests` und `beautifulsoup4` erforderlich. Die Tests laden die echten
Startseiten, prüfen die geparsten Einträge und geben die Ladezeit aus. Änderungen
an den Senderseiten oder Netzwerkprobleme können die Tests fehlschlagen lassen.
Als Richtwert sollte ein Menü bei guter Verbindung innerhalb von 10 Sekunden
erscheinen; dies ist keine garantierte Obergrenze. Der verwendete HTTP-Client
setzt derzeit keinen Timeout, sodass eine blockierte Anfrage länger warten kann.

## Installation
Das Addon befindet sich in den offiziellen Addon Repository für Kodi und kann direkt daraus installiert werden.

## Versionshinweise
### 3.0.0 (2026-12-05)
* Aktuelle abspielbare Empfehlungen von den Startseiten aller drei Sender hinzugefügt.
* Themenmenüs für alle drei Sender hinzugefügt.
* Sendermenüs neu geordnet: Livestream, Aktuelles, Themen, Podcasts.


## Disclaimer
Dieses Add-on ist ein unabhängiges Drittprojekt und wird nicht von Deutschlandradio bereitgestellt oder unterstützt. Es greift auf Audio- und Programminhalte der Angebote Deutschlandfunk, Deutschlandfunk Kultur und Deutschlandfunk Nova zu, die von Deutschlandradio (Körperschaft des öffentlichen Rechts) bereitgestellt werden. Urheber- und Nutzungsrechte an einzelnen Inhalten liegen bei Deutschlandradio und/oder den jeweiligen Rechteinhabern. Bitte beachten Sie die Nutzungsbedingungen der jeweiligen Inhalte und verwenden Sie diese nur im rechtlich zulässigen Rahmen. Angaben zu Deutschlandradio finden Sie im [Impressum](https://www.deutschlandfunk.de/impressum-100.html).

Es gelten außerdem die Regelungen der MIT License:

```
MIT License

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```
