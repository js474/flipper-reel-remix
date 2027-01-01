# Trial-Reels Tagesplanung (Betriebsanleitung)

Wird von der geplanten Aufgabe "Trial-Reels Planung" gelesen (alle 3 Tage, am 1., 4., 7. ... des Monats um 20:41, plant MORGEN bis MORGEN+2). Dort steht der Ablauf, hier die festen Regeln.

## Raster (Metricool Best Time Instagram, Stand 13.11.2026)
- 12:00 Feed-Trial (Aufgabe "Feed-Reel als Trial Reel", weitere Quellen 14:00 und 16:00)
- Remix: ab 01.01.2027 nur 18:02 (1 pro Tag), steht in state.json unter slots.remix (15:01 ab 25.12.2026 freigegeben).
- REGEL (Johannes 19.12.2026): Zwischen zwei Trial Reels liegen immer mindestens 3 Stunden und 1 Minute (slots.min_gap_minutes = 181), egal aus welcher Quelle. Raster: 12:00 Feed-Trial, 15:01, 18:02, 21:03. plan.py vergibt keinen Slot, der näher als 181 Minuten an einem fremden Trial (--busy) oder einem eigenen Trial des Tages liegt. Fremde Trials auf anderen Uhrzeiten werden auf den nächsten Rasterplatz verschoben (nur Uhrzeit, Inhalt bleibt).
- Alt: Feste Zeiten, keine Rotation. Die Feed-Trial-Aufgabe legt erst morgens am selben Tag 1 bis 3 Trials an (12, 14, 16 Uhr), die Planung sieht sie vorher nicht; deshalb bleibt Remix bei höchstens 2 pro Tag. Belegt 16.12.: 12, 14, 18 Uhr veröffentlicht, 19 Uhr abgelehnt (4 im 24-h-Fenster mit 15.12. 20 Uhr).
- HARTE GRENZE: Die Instagram-API veröffentlicht höchstens 4 Trial Reels in 24 Stunden (rollierend), jeder weitere endet mit "You reached maximum number of trial reels that is allowed to be published by Content Publishing API" (belegt 13.12. bis 15.12.2026). Seit 29.12.2026 wurden aber schon der 3. Trial in 24 h abgelehnt. Daher ab 01.01.2027 slots.max_trials = 2 inklusive Feed-Trial und aller fremden TRIAL_REEL des Tages. Gleiche Uhrzeiten jeden Tag halten jedes 24-h-Fenster bei 4.
- Fremde TRIAL_REEL (Feed-Trial 12:00, die 20-Uhr-Serie vom 11.12. bis 19.12.) zählen über --others und belegen ihren Slot über --busy.
- Entscheidung Johannes 01.01.2027: 2 sehr gute Trials pro Tag (Feed-Trial 12:00 plus 1 Remix 18:02), nur stärkste Varianten (V1, V10, V6). Trial Reels werden nie als normales REEL gepostet, instagramData.type bleibt TRIAL_REEL. Einzige Ausnahme ist der geplante Sieger-Repost um 15:00, der ein normales Reel ist.

## Lanes
- Höchstens 6 Lanes (slots.max_lanes) gleichzeitig. Jede Lane bekommt pro Tag höchstens einen Slot.
- Abstand (slots.gap_days = 2): Zuerst kommen Lanes dran, die am Vortag nicht liefen, dann die, die am längsten nicht liefen. Reicht das nicht, füllen Lanes vom Vortag auf.
- Ein Inhalt läuft nie zweimal am selben Tag. Gesperrt (block) sind Tage, an denen derselbe Inhalt als Feed-Reel, Feed-Trial oder Repost läuft, plus der Tag davor und danach.
- Die Uhrzeit rotiert täglich (plan.py), damit jede Variante in verschiedenen Slots läuft.

## Varianten (render.py)
V1 Peak vorne + Original | V3 +10 % Sättigung | V4 unnötiges Ende weg | V5 zweiter Peak als Hook
V6 Text-Hook Zahl | V7 Text-Hook Meinung | V8 Text-Hook Fehler | V9 Ergebnis zuerst + "So sah es vorher aus"
V10 15-s-Cut | V11 Loop-Ende | V12 Zoom erste Sekunde | V13 eingebrannte Untertitel (nur wenn das Original noch keine hat, Job-Feld "subs": true)
V2 (1 % schneller) entfällt ab 13.11.2026.
Ab 15.12.2026 nur noch die 4 stärksten Varianten pro Reel, Reihenfolge: V1, V10, V6, V9 (V1 und V10 gewinnen laut variant_wins am häufigsten; plan.py add-lane filtert den Rest weg).
Job-Feld "only": ["V1","V10","V6","V9"].

## Eigenständigkeit und Auflösung (uniq.py, ab 15.12.2026)
- Jede Variante bekommt einen eigenen Bild- und Tonabdruck, reproduzierbar aus einem Seed (run, Reel, Variante): Zoom 8 bis 16 % mit versetztem Ausschnitt und 0,6 bis 1,4 Grad Drehung oder (etwa jede dritte) Rahmen-Layout über unscharfem Hintergrund, Farbe (Kontrast, Helligkeit, Sättigung, Gamma, Farbton), Filmkorn, Tempo 0,95 bis 1,05, Tonhöhe plus/minus 2 bis 4 %, Klang-EQ, Metadaten entfernt.
- Auflösung 1920 x 3412 bei 16 Mbit/s. Das ist die maximale Breite, die die Instagram-API annimmt (1920 px, 300 MB, 25 Mbit/s). Echtes 4K (2160 x 3840) lehnt die API ab. Instagram spielt Reels ohnehin in 1080 x 1920 aus.
- render.py ruft uniq.make für jede Variante auf. Bestehende Dateien: Workflow finish.yml (Job {"run","sizes":["hq"],"items":[{"src","name","seed"}]}), Release "uniq-<run>-<run-id>".
- Lehnt Metricool eine 1920er Datei ab: finish.yml mit "sizes": ["sd"] laufen lassen und die _sd.mp4 nehmen.

## Captions
- Jeder Trial einer Lane bekommt eine andere erste Zeile (rotiert durch hook_line und hooks), einen anderen Text (Original-Caption und caption_alts im Wechsel) und eine andere Hashtag-Zeile (Reihenfolge rotiert, ein Tag fällt weg). Macht plan.py.
- caption_alts: 2 eigene Umformulierungen der Original-Caption pro neuer Lane (gleiche Fakten, anderer Einstieg, andere Satzfolge, CTA-Zeilen und Hashtags bleiben). Gleiche Schreibregeln wie Hooks.
- Bei V6 und V7 steht der Text-Hook im Bild, die erste Zeile ist dann abwechselnd Hook oder Hook-Frage.
- Darunter die Original-Caption. Keine Links und Domains (plan.py entfernt sie).
- Hooks: Deutsch, Du-Form, max. 10 Wörter, keine Gedankenstriche, keine Floskeln, nie "Coaching", nach Doppelpunkt groß.
  Hook 1 Zahl/Preis, Hook 2 Meinung/Frage, Hook 3 Fehler/Warnung. Nur Aussagen, die im Reel vorkommen.

## Erster Kommentar
- Jede Lane hat in state.json das Feld "comments": 2 bis 3 Sätze, je 80 bis 220 Zeichen. plan.py day gibt pro Trial "first_comment" aus und rotiert durch die Liste.
- Beim Anlegen (add-lane) Pflicht, sonst bricht plan.py ab. Quelle: Transkript des Reels (vidIQ) und Original-Caption. Nur Aussagen, die im Reel vorkommen.
- Inhalt: ein konkretes Detail zum Thema (Zahl, Preis, Praxisregel), möglichst nicht schon in Hook oder Caption. Wir-Form.
- Verboten: Fragen (auch hypothetische), Links, Domains, Hashtags, Emojis, "Kommentiere ..." (der CTA steht schon in der Caption), Floskeln, Gedankenstriche. Nach Doppelpunkt groß.
- Beim Einplanen in Metricool: firstCommentText = first_comment. Gilt auch für den Sieger-Repost (dann einen der comments nehmen).

## Auswertung und Repost
- 3 Tage nach dem letzten Trial einer Lane: Metricool-Analytics (IGRE) je Trial, Sieger = meiste Shares + Saves, dann niedrigere Skip-Rate, dann Views.
- Sieger-Variante läuft als normales Reel um 15:00 auf Instagram, Facebook, YouTube, TikTok, Threads und X (kein Pinterest).
- variant_wins in state.json zählt, welcher Variantentyp wie oft gewinnt.

## Neue Reels
- Kandidaten: Instagram-Reels der letzten 12 Monate, Score Shares + Saves (IGRE21 + IGRE12), mindestens 1000 Views (IGRE23).
- Nicht: Inhalte, die gerade in einer Lane laufen oder in den letzten 60 Tagen liefen; reine Musik-Reels; Reels ohne MP4 in Metricool (direkt in Instagram gepostet).
- Gleiches Video mit umformulierter Caption gibt es oft mehrfach: Gleiches Thema in der ersten Captionzeile = gleicher Inhalt, nur einmal nehmen.
- vidIQ-Prompt: siehe Aufgabe. Peaks bei 0,0 s sind wertlos (dann den zweiten Peak als Peak 1 nehmen).
