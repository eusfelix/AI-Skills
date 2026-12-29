# Examples of current Romanian

## Corrections that depend on meaning

| Received | Corrected | Check |
| --- | --- | --- |
| Serverele care le-am verificat | Serverele pe care le-am verificat | We checked the servers. They are the direct object. |
| Serverele pe care au răspuns | Serverele care au răspuns | The servers answered. They are the subject. |
| Fiecare dintre cele trei copii de siguranță au fost verificate. | Fiecare dintre cele trei copii de siguranță a fost verificată. | The subject „fiecare” takes a singular verb. |
| Va rog sa-mi spuneti daca sa rezolvat. | Vă rog să-mi spuneți dacă s-a rezolvat. | „S-a rezolvat” describes a past action. |
| Nu fii îngrijorat. | Nu fi îngrijorat. | „Fii atent”, „nu fi neatent”, „să fii atent”, „vei fi atent”. |
| Sau oprit ambele sau doar una? | S-au oprit ambele sau doar una? | „S-au” belongs to the verb. „Sau” introduces the alternative. |
| Aș dorii să știu. | Aș dori să știu. | The conditional uses the infinitive „a dori”. |
| Bună Andrei, | Bună, Andrei! | Separate the vocative with a comma. Never separate subject and predicate. |

Use ș and ț with a comma below in ordinary text. Keep the spelling of proper names. Never add diacritics by global replacement. „Fata” can mean a particular girl and „fața” can mean the face. In „Fata a spălat fața de masă” both forms are correct.

## One fact, three audiences

The source says that the installation stopped, the previous version is running and the cause is not established.

- Technical colleague — „Instalarea s-a oprit. Rulează în continuare versiunea anterioară. Încă nu știm de ce a eșuat actualizarea.”
- Client — „Actualizarea nu s-a încheiat. Aplicația folosește în continuare versiunea anterioară. Cauza este încă necunoscută.”
- Interface — „Actualizare nereușită. Versiunea anterioară este încă activă.”

Do not add „datele sunt în siguranță”, „nu a existat nicio întrerupere” or a repair deadline without evidence.

## Technical messages and localization

- “Please find attached the invoice” → „Vă trimit factura în atașament.”
- “The job timed out after 30 seconds” → „Execuția a depășit limita de 30 de secunde.” An expired wait does not prove that the operation on the server stopped.
- “Click Save to apply changes” → „Apasă pe «Save» pentru a aplica modificările.” When the interface really shows „Salvează”, use that label.
- „Reîncearcă peste {count} secunde” must keep the variable exactly. If the system supports plurals, check „o secundă”, „2 secunde”, „20 de secunde” and „101 secunde”.
- A Romanian report can show `1234.50 EUR` as „1.234,50 EUR”. In a JSON numeric field keep the syntax of the format. For a date such as “03/04” do not guess the order of month and day.

For a disputed form check the relevant entry in [DOOM³](https://doom.lingv.ro/) when you have access. Do not claim to have consulted a source you did not open.
