Verificat commitul `ffadfc9` pe copii în /tmp. Se poate aplica: da.
`lot` acceptă o pereche validă și refuză fără scriere lipsa acoperirii, sursa inexistentă și intervalul invers.
`lot --nr 6` a schimbat doar acoperirea din registru, cu toate cele 1.983 de elemente identice. `loturi` a afișat sursa și paginile.
Registrul vechi, cu 27 de loturi fără acoperire, a păstrat integral conținutul JSON la citire și rescriere. Rescrierea elimină newline-ul final, la fel ca înainte de schimbare.
110 teste au trecut cu `python3 -m unittest test_apis test_scripturi_date test_registru test_pregateste`.
Am scris doar raportul. Nu sunt necesare schimbări de protocol.
