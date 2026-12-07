<!-- Manba: AI Control Plane, tools/lugat/temir-yol-atamalari.md (2026-11-24). Kodlar lug'ati shu fayldan quriladi:
     make bilim-lugat. Yangi kod yoki filial qo'shish/tuzatish — shu yerda, manbasi bilan. -->
# Temir yo'l atamalari va qisqartmalari — tekshirilgan lug'at

Bu lug'at qo'lda tuzilgan va har bir yozuv bilim bazasidagi hujjatdan
tekshirilgan. Avtomatik ajratilgan eski lug'at o'rnini bosadi: unda
ta'riflar matndan tasodifiy kesilgan va bir qismi noto'g'ri edi
(masalan `ШЧ` "Шаровая часть" deb yozilgan edi — bu xato).

Har atama uch yozuvda beriladi: **o'zbekcha — ruscha — inglizcha**.
Sabab: rasmiy hujjatlarning ko'pi rus tilida, savol esa o'zbekcha
beriladi. Ikkala shakl bir joyda tursa, qidiruv ularni bog'laydi.

---

## 1. "Temiryo'linfratuzilma" AJ bo'linmalari

Manba: «Temiryo'linfratuzilma» AJ ustavi, 8-band (railwayinfra.uz).
Ustavda kod kirill yozuvida berilgan; lotin shakli yonida ko'rsatilgan.

### ПЧ (PCh) — temir yo'l masofasi
`ПЧ` = `PCh` — **temir yo'l masofasi** (ruscha: *дистанция пути*,
inglizcha: *permanent way district*). Yo'lning ustki qurilmasini —
rels, shpala, ballast, strelka o'tkazgichlarini — saqlaydigan bo'linma.

| Kod | Filial |
| --- | --- |
| `ПЧ-1` / `PCh-1` | Salar temir yo'l masofasi |
| `ПЧ-2` / `PCh-2` | Toshkent temir yo'l masofasi |
| `ПЧ-3` / `PCh-3` | Qamchiq temir yo'l masofasi |
| `ПЧ-4` / `PCh-4` | Xovos temir yo'l masofasi |
| `ПЧ-5` / `PCh-5` | Jizzax temir yo'l masofasi |
| `ПЧ-6` / `PCh-6` | Qo'qon temir yo'l masofasi |
| `ПЧ-7` / `PCh-7` | **Andijon** temir yo'l masofasi |
| `ПЧ-8` / `PCh-8` | Samarqand temir yo'l masofasi |
| `ПЧ-9` / `PCh-9` | Uchquduq temir yo'l masofasi |
| `ПЧ-10` / `PCh-10` | Buxoro temir yo'l masofasi |
| `ПЧ-11` / `PCh-11` | Ziyovuddin temir yo'l masofasi |
| `ПЧ-12` / `PCh-12` | Qarshi temir yo'l masofasi |
| `ПЧ-13` / `PCh-13` | Termiz temir yo'l masofasi |
| `ПЧ-14` / `PCh-14` | Qashqadaryo temir yo'l masofasi |
| `ПЧ-15` / `PCh-15` | Darband temir yo'l masofasi |
| `ПЧ-16` / `PCh-16` | Qorlitog' temir yo'l masofasi |
| `ПЧ-18` / `PCh-18` | Urganch temir yo'l masofasi |
| `ПЧ-25` / `PCh-25` | Qo'ng'irot temir yo'l masofasi |
| `ПЧ-26` / `PCh-26` | Qoraqalpoq temir yo'l masofasi |

Diqqat: ustavdagi ro'yxatda raqamlar uzluksiz emas — 17, 19–24 yo'q.
Bu hujjatning o'zida shunday; qo'shimcha filial bor-yo'qligini
tasdiqlash uchun yangiroq buyruq kerak.

### ЭЧ (ECh) — elektr ta'minoti masofasi
`ЭЧ` = `ECh` — **elektr ta'minoti masofasi** (*дистанция
электроснабжения*, *power supply district*). Kontakt tarmog'i va
tortish podstansiyalarini saqlaydi.

| Kod | Filial |
| --- | --- |
| `ЭЧ-1` / `ECh-1` | Toshkent elektr ta'minoti masofasi |
| `ЭЧ-2` / `ECh-2` | Xovos elektr ta'minoti masofasi |
| `ЭЧ-3` / `ECh-3` | Qo'qon elektr ta'minoti masofasi |
| `ЭЧ-4` / `ECh-4` | Buxoro elektr ta'minoti masofasi |
| `ЭЧ-5` / `ECh-5` | Qarshi elektr ta'minoti masofasi |
| `ЭЧ-7` / `ECh-7` | Termiz elektr ta'minoti masofasi |
| `ЭЧ-8` / `ECh-8` | Samarqand elektr ta'minoti masofasi |
| `ЭЧ-9` / `ECh-9` | Miskin elektr ta'minoti masofasi |
| `ЭЧ-10` / `ECh-10` | Qo'ng'irot elektr ta'minoti masofasi |

### ШЧ (ShCh) — signallashtirish va aloqa masofasi
`ШЧ` = `ShCh` — **signallashtirish va aloqa masofasi** (*дистанция
сигнализации и связи*, *signalling and telecom district*). Svetofor,
markazlashtirish, blokirovka va aloqa qurilmalarini saqlaydi.

| Kod | Filial |
| --- | --- |
| `ШЧ-1` / `ShCh-1` | Toshkent signallashtirish va aloqa masofasi |
| `ШЧ-3` / `ShCh-3` | Xovos signallashtirish va aloqa masofasi |
| `ШЧ-4` / `ShCh-4` | Qo'qon signallashtirish va aloqa masofasi |
| `ШЧ-5` / `ShCh-5` | Samarqand signallashtirish va aloqa masofasi |
| `ШЧ-6` / `ShCh-6` | Navoiy signallashtirish va aloqa masofasi |
| `ШЧ-7` / `ShCh-7` | Buxoro signallashtirish va aloqa masofasi |
| `ШЧ-8` / `ShCh-8` | Qarshi signallashtirish va aloqa masofasi |
| `ШЧ-9` / `ShCh-9` | Termiz signallashtirish va aloqa masofasi |
| `ШЧ-10` / `ShCh-10` | Urganch signallashtirish va aloqa masofasi |
| `ШЧ-11` / `ShCh-11` | Qo'ng'irot signallashtirish va aloqa masofasi |

### МТУ (MTU) — mintaqaviy temir yo'l uzeli
`МТУ` = `MTU` — **mintaqaviy temir yo'l uzeli** (*региональный
железнодорожный узел*).

| Kod | Filial |
| --- | --- |
| `МТУ-1` / `MTU-1` | Toshkent mintaqaviy temir yo'l uzeli |
| `МТУ-2` / `MTU-2` | Qo'qon mintaqaviy temir yo'l uzeli |
| `МТУ-3` / `MTU-3` | Buxoro mintaqaviy temir yo'l uzeli |
| `МТУ-4` / `MTU-4` | Qo'ng'irot mintaqaviy temir yo'l uzeli |
| `МТУ-5` / `MTU-5` | Qarshi mintaqaviy temir yo'l uzeli |
| `МТУ-6` / `MTU-6` | Termiz mintaqaviy temir yo'l uzeli |

### Boshqa bo'linma kodlari

- `ТЧ` / `TCh` — **lokomotiv deposi** (*локомотивное депо*,
  *locomotive depot*). Lokomotivlarni ta'mirlaydi va saqlaydi.
- `ВЧД` / `VChD` — **vagon deposi** (*вагонное депо*, *car depot*).
- `ВЧН` / `VChN` — vagonlarni texnik xizmat ko'rsatish bo'linmasi.
- `ПМС` / `PMS` — **yo'l mashina stansiyasi** (*путевая машинная
  станция*, *track machine station*). Yo'lni kapital ta'mirlaydi.
- `ОПМС` / `OPMS` — tayanch yo'l mashina stansiyasi.
- `ЦМД` / `TsMD` — diagnostika markazi.
- `НОД` / `NOD` — temir yo'l bo'limi (*отделение дороги*).

---

## 2. Harakatni boshqarish

- `ПТЭ` / `PTE` — **Temir yo'llarni texnik ekspluatatsiya qilish
  qoidalari** (*Правила технической эксплуатации железных дорог*,
  *Rules of Technical Operation*). Harakat xavfsizligining asosiy
  hujjati.
- `ИДП` / `IDP` — Poyezdlar harakati va manyovr ishlari bo'yicha
  yo'riqnoma (*Инструкция по движению поездов и маневровой работе*).
- `ИСИ` / `ISI` — Signalizatsiya bo'yicha yo'riqnoma (*Инструкция по
  сигнализации*).
- `ДСП` / `DSP` — **stansiya navbatchisi** (*дежурный по станции*,
  *station duty officer*). Stansiyada poyezd qabul qilish va
  jo'natishni boshqaradi.
- `ДНЦ` / `DNC` — **poyezd dispetcheri** (*поездной диспетчер*,
  *train dispatcher*). Uchastkadagi harakatni boshqaradi.
- `ТНЦ` / `TNC` — lokomotiv dispetcheri.
- `ЕДС` / `EDS` — yagona dispetcherlik markazi.

---

## 3. Signalizatsiya, markazlashtirish, blokirovka

- `СЦБ` / `SCB` — **signalizatsiya, markazlashtirish va blokirovka**
  (*сигнализация, централизация, блокировка*, *signalling,
  interlocking and blocking*). Harakat xavfsizligini ta'minlovchi
  qurilmalar majmuasi.
- `ЭЦ` / `ETs` — **elektr markazlashtirish** (*электрическая
  централизация*, *electrical interlocking*). Strelka va
  svetoforlarni bir postdan boshqarish.
- `ДЦ` / `DTs` — **dispetcherlik markazlashtirish** (*диспетчерская
  централизация*, *centralized traffic control, CTC*).
- `ГАЦ` / `GATs` — saralash tepaligining avtomatik markazlashtirishi
  (*горочная автоматическая централизация*).
- `АБ` / `AB` — **avtoblokirovka** (*автоблокировка*, *automatic
  block signalling*). Peregonni blok-uchastkalarga bo'lib, svetofor
  bilan himoyalaydi.
- `ПАБ` / `PAB` — yarim avtomat blokirovka.
- `АЛСН` / `ALSN` — **avtomatik lokomotiv signalizatsiyasi**
  (*автоматическая локомотивная сигнализация*, *automatic cab
  signalling*). Yo'ldagi signalni kabinaga uzatadi.
- `КЛУБ` / `KLUB` — xavfsizlikni boshqarish kompleks qurilmasi
  (*комплексное локомотивное устройство безопасности*).
- `САУТ` / `SAUT` — poyezd tezligini avtomatik boshqarish tizimi
  (*система автоматического управления торможением*).
- `РЦ` / `RTs` — **rels zanjiri** (*рельсовая цепь*, *track
  circuit*). Uchastkada vagon bor-yo'qligini aniqlaydi.

---

## 4. Harakat tarkibi

- `МВПС` / `MVPS` — **motor-vagon harakat tarkibi**
  (*моторвагонный подвижной состав*, *multiple unit rolling stock*).
  Elektropoyezd va dizel-poyezdlar; tortish dvigateli alohida
  lokomotivda emas, vagonlarning o'zida.
- `ЭПС` / `EPS` — elektr harakat tarkibi (*электроподвижной состав*).
- `ТЭД` / `TED` — **tortish elektr dvigateli** (*тяговый
  электродвигатель*, *traction motor*).
- `СА-3` / `SA-3` — **avtomatik ulagich** (*автосцепка СА-3*,
  *SA-3 automatic coupler*). Vagon va lokomotivlarni bir-biriga
  avtomatik ulaydi; 1520 mm tarmoqdagi standart ulagich.
- `КП` / `KP` — **g'ildirak jufti** (*колёсная пара*, *wheelset*).
- `ПТОЛ` / `PTOL` — lokomotivlarga texnik xizmat ko'rsatish punkti.

### Vagon turlari

| O'zbekcha | Ruscha | Inglizcha | Vazifasi |
| --- | --- | --- | --- |
| Yopiq vagon | крытый вагон | covered wagon / boxcar | Yomg'irdan saqlanadigan yuk: don, qop, quti |
| Yarim vagon | полувагон | gondola / open wagon | **Tomi yo'q**, ochiq ustki qism: ko'mir, ruda, yog'och. Pastdan tushiriladigan lyuklari bor |
| Platforma | платформа | flatcar | Yon devori past yoki yo'q: quvur, texnika, konteyner |
| Sisterna | цистерна | tank car | Suyuqlik: neft, mazut, kislota, suyultirilgan gaz |
| Xopper | хоппер | hopper car | Sochiluvchi yuk: **sement**, don, mineral o'g'it; pastdan o'zi tushadi |
| Refrijerator | рефрижераторный вагон | refrigerator car | Sovutilgan va muzlatilgan mahsulot |
| Dumpkar | думпкар | dump car | O'zi ag'dariladigan: tuproq, tosh |
| Transportyor | транспортёр | transporter wagon | Og'ir va gabaritdan tashqari yuk |

---

## 5. Yuk tashish hujjatlari

- `ГУ` / `GU` — yuk tashish hujjatlari shakllari turkumi
  (*формы ГУ*). Masalan `ГУ-12` — vagon buyurtmanomasi,
  `ГУ-27` — yuk hujjati (nakladnoy), `ГУ-45` — vagon varaqasi.
- `СМГС` / `SMGS` — **Xalqaro yuk tashish to'g'risidagi bitim**
  (*Соглашение о международном железнодорожном грузовом сообщении*).
- `СМПС` / `SMPS` — Xalqaro yo'lovchi tashish to'g'risidagi bitim.
- `ЕСР` / `ESR` — **yagona tarmoq razmetkasi** (*единая сетевая
  разметка*). Har stansiyaning olti xonali kodi.
- `ОСЖД` / `OSJD` — Temir yo'llar hamkorligi tashkiloti
  (*Организация сотрудничества железных дорог*).
- `МСЖД` / `UIC` — Xalqaro temir yo'llar ittifoqi (*International
  Union of Railways*).

---

## 6. Yo'l xo'jaligi atamalari

| O'zbekcha | Ruscha | Inglizcha |
| --- | --- | --- |
| Rels | рельс | rail |
| Shpala | шпала | sleeper / crosstie |
| Ballast | балласт | ballast |
| Rels izi kengligi | ширина колеи | track gauge |
| Strelka o'tkazgich | стрелочный перевод | turnout / switch |
| Choksiz yo'l | бесстыковой путь | continuous welded rail |
| Yo'lning ustki qurilmasi | верхнее строение пути | track superstructure |
| Peregon | перегон | block section |
| Temir yo'l kesishmasi | железнодорожный переезд | level crossing |
| Saralash tepaligi | сортировочная горка | hump yard |
| Kontakt tarmog'i | контактная сеть | overhead contact line |
| Tortish podstansiyasi | тяговая подстанция | traction substation |
| Gabarit | габарит | gauge (clearance) |
| Shlagbaum | шлагбаум | barrier |

---

## 7. Asosiy texnik ko'rsatkichlar

Har bir qiymat bilim bazasidagi hujjatdan olingan; manbasi yonida.

- **Rels izi kengligi** (*ширина колеи*, *track gauge*): **1520 mm**.
  O'zbekiston temir yo'llari 1520 mm izli tarmoqqa kiradi. Manba:
  «Texnik ekspluatatsiya chog'ida temir yo'l transporti xavfsizligi
  to'g'risida» umumiy texnik reglamenti (192-son, 04.07.2012) — 1-ilovasi
  bevosita «temir yo'llar koleyasi 1520 mm» gabaritlariga bag'ishlangan.
  Shuningdek `O'Z-Y` elektrovozi tavsifi: «1520 mm koleyali temir
  yo'llar uchun».

- **Kontakt tarmog'i kuchlanishi** — elektr ta'minoti kuchlanishi, kontakt
  tarmog'i qanday kuchlanishda ishlaydi (*напряжение контактной сети*):
  O'zbekistonda **o'zgaruvchan tok, 25 kV, 50 Hz**. Manba: `O'Z-Y`
  elektrovozi — «25 kV nominal kuchlanish va 50 Hz chastotali
  o'zgaruvchan tok bilan elektrlashtirilgan 1520 mm koleyali temir
  yo'llarda yo'lovchi poyezdlarini olib yurish uchun mo'ljallangan».
  Texnik reglamentda (192-son) kontakt simi uchun hisobiy qiymat
  **27,5 kV** deb keltirilgan — bu o'sha tizimning yuqori chegarasi.
  Dunyoda ishlatiladigan boshqa tizim — o'zgarmas tok 3 kV — ba'zi
  manbalarda uchraydi, lekin O'zbekiston uchastkalariga tegishli
  ekani bu hujjatlarda tasdiqlanmagan.

  Adashtirmaslik uchun: **825 V o'zgarmas tok** — bu metro kontakt relsi
  va depo qurilmalariga tegishli, magistral temir yo'l kontakt tarmog'iga
  emas. Darsliklarda ikkalasi yonma-yon uchraydi.

- **«Afrosiyob» tezyurar poyezdi**: loyiha tezligi **250 km/soat**
  (Talgo 250). Tijorat qatnovida yo'nalishga qarab pastroq tezlikda
  yuradi.

- **Qamchiq tunneli**: uzunligi **19,2 km**, Angren–Pop liniyasida,
  2016-yil ochilgan. O'rta Osiyodagi eng uzun temir yo'l tunneli.

- **«O'zbekiston temir yo'llari»**: **1994-yil** tashkil etilgan
  (avvalgi nomi — Davlat-aksiyadorlik temir yo'l kompaniyasi, `ГАЖК`).

---

## Eslatma

Quyidagi ikki yozuv eski avtomatik lug'atda **noto'g'ri** edi va
shuning uchun bu yerda to'g'rilandi:

- `ШЧ` — "Шаровая часть" emas. To'g'risi: *дистанция сигнализации
  и связи* — signallashtirish va aloqa masofasi.
- `ГАЖК` — "по отдельному списку" emas. Bu *Государственно-акционерная
  железнодорожная компания* — Davlat-aksiyadorlik temir yo'l
  kompaniyasi, ya'ni "O'zbekiston temir yo'llari" ning eski rasmiy
  shakli.
