Lucrător: agy
Efort: high
Dosar: ~/Desktop/Medicina/Cognito

# Sarcina 50: ce plătește o sesiune Corvus la pornire și ce s-ar putea încărca doar la nevoie

Excepție de la regulile comune: citești protocoalele întregi, dar nu modifici niciun fișier în afară de `Echipa/Jurnal.md`.

Citești: `Protocoale/Nucleu_v*.md` și `Protocoale/Corvus_v*.md` (întregi), `AGENTS.md`, `Materii/Genetica medicala/Harta materiei.md` și ultimele 40 de rânduri din `Harta/Harta_cunoasterii.md`.

**De ce.** O sesiune de studiu Corvus se ține în chat, nu în coadă. La fiecare sesiune asistentul încarcă Nucleul și protocolul Corvus întregi (circa 37 KB de text), plus harta. Andrei vrea consum mai mic fără să piardă calitatea predării. Protocoalele le-a scris Octopus (Claude); tu ești al doilea cititor, de la alt furnizor.

1. **Măsoară:** pentru fiecare secțiune din Nucleu și din Corvus, mărimea ei și când e nevoie de ea: la fiecare sesiune, doar la începutul unei materii, doar la o comandă anume, doar la salvare, niciodată în sesiunile Corvus.
2. **Propune** o împărțire: ce rămâne în ce se citește la pornire și ce trece în fișiere citite doar la nevoie (cu numele comenzii sau al momentului care le cheamă). Estimează cât text s-ar încărca la pornire după împărțire.
3. **Spune ce s-ar putea strica:** regulile care, scoase din pornire, ar fi uitate chiar când contează. Pentru fiecare, cum se evită.
4. **Semnalează** repetițiile și contradicțiile dintre Nucleu și Corvus pe care le vezi în trecere, fără să le repari.

Nu rescrii protocoalele și nu propui reguli noi de predare. Raportul: o intrare la sfârșitul `Echipa/Jurnal.md`, cu titlul `## [data și ora] — Gemini → Andrei și Octopus: consumul unei sesiuni Corvus`, cu un tabel pe secțiuni și cel mult zece rânduri de concluzie. Apoi `git add Echipa/Jurnal.md && git commit -m "Jurnal: consumul unei sesiuni Corvus (Gemini)"`.
