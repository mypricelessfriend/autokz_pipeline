# Cleaning log

## 1. Действия и допущения

|   Этап | Действие                                                                                                                                     |   Затронуто | Обоснование                                                                                                                                                                                                                                                               |
|-------:|:---------------------------------------------------------------------------------------------------------------------------------------------|------------:|:--------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------|
|      1 | Строк в сырых данных                                                                                                                         |       39966 |                                                                                                                                                                                                                                                                           |
|      1 | Полных дубликатов в сырых данных (все 25 столбцов)                                                                                           |       18698 | информативно; строки без ID сделки                                                                                                                                                                                                                                        |
|      1 | Удалены столбцы: Наименование дилерского центра, Форма расчета, Сегмент, Сегментация Eng, Локализация производства, Тип клиента, Модификация |           7 | нет аналитической ценности/много пропусков (Форма расчета 65% NaN, Сегмент 17%, Тип клиента 18%)                                                                                                                                                                          |
|      1 | Удалены полностью пустые строки                                                                                                              |           0 |                                                                                                                                                                                                                                                                           |
|      2 | Исправлен сдвиг столбцов (fuel→engine, engine→transmission, transmission→drive)                                                              |          37 | Renault Duster/Sandero; топливо восстановить нельзя -> NaN                                                                                                                                                                                                                |
|      2 | Удалены строки с quantity=NaN и total_price=0 (цена в прайсе, продажи нет)                                                                   |           6 | не транзакция; сумма продаж 0                                                                                                                                                                                                                                             |
|      2 | country -> ALPHA-3                                                                                                                           |       39960 | UNK: 0; 'Корея' принята как KOR (Южная)                                                                                                                                                                                                                                   |
|      2 | fuel_type -> F/D/E/HYB                                                                                                                       |       36780 | регистр/пробелы нормализованы                                                                                                                                                                                                                                             |
|      2 | Некорректные значения fuel_type ('0','1,6','2') -> NaN                                                                                       |           3 | числа вместо топлива                                                                                                                                                                                                                                                      |
|      2 | Пропуски fuel_type оставлены NaN (без импутации)                                                                                             |        3180 | нет основания                                                                                                                                                                                                                                                             |
|      2 | drive_type -> 4WD/2WD/FWD/RWD (неявные дубликаты)                                                                                            |       35549 | 4WD=Полный/AWD/quattro/4Motion/4x4; FWD=FF/Передний; RWD=Задний; 2WD — без указания оси                                                                                                                                                                                   |
|      2 | drive_type мусор ('0','#Н/Д','Астана') -> NaN                                                                                                |         122 |                                                                                                                                                                                                                                                                           |
|      2 | Проверка total_price = price*quantity: расхождений                                                                                           |           0 |                                                                                                                                                                                                                                                                           |
|      2 | Обоснование порога опта 20                                                                                                                   |         143 | 93.1% строк имеют qty=1; p99=10, p99.5=16, p99.9=31; порог 20 лежит выше p99.5 и отсекает 0.36% строк, дающих 8.1% единиц (допущение, не статистический тест)                                                                                                             |
|      2 | Возвраты (quantity<0) СОХРАНЕНЫ, флаг is_return                                                                                              |           1 | бизнес-событие: уменьшает чистые продажи                                                                                                                                                                                                                                  |
|      2 | Оптовые сделки (quantity>=20) СОХРАНЕНЫ, флаг is_bulk                                                                                        |         143 | 4381 ед.; напр. Skoda Octavia 100 ед. (БИПЭК АВТО, парк такси/корпоратив), Lada 4x4 115 ед.; реальные корпоративные заказы                                                                                                                                                |
|      2 | sale_date = последний день месяца; year/month удалены                                                                                        |       39960 |                                                                                                                                                                                                                                                                           |
|      2 | Слияние компаний: «Mercur Autos» -> «Mercur Auto»                                                                                            |           4 | ручная проверка                                                                                                                                                                                                                                                           |
|      2 | Слияние компаний: «Astana Motors » -> «Astana Motors»                                                                                        |        2774 | ручная проверка                                                                                                                                                                                                                                                           |
|      2 | Слияние компаний: «Автокапитал» -> «Autokapital»                                                                                             |          33 | ручная проверка                                                                                                                                                                                                                                                           |
|      2 | Слияние компаний: «Hino Motors » -> «Hino Motors Kazakhstan»                                                                                 |           2 | ручная проверка                                                                                                                                                                                                                                                           |
|      2 | Слияние компаний: «Хино Моторс Казахстан» -> «Hino Motors Kazakhstan»                                                                        |          39 | ручная проверка                                                                                                                                                                                                                                                           |
|      2 | Слияние компаний: «ММС Рус» -> «MMC RUS»                                                                                                     |         408 | ручная проверка                                                                                                                                                                                                                                                           |
|      2 | Слияние компаний: «Каспиан Моторс» -> «Caspian Motors»                                                                                       |           1 | ручная проверка                                                                                                                                                                                                                                                           |
|      2 | Слияние компаний: «Равон Моторс Казахстан» -> «Ravon Motors Kazakhstan»                                                                      |         947 | ручная проверка                                                                                                                                                                                                                                                           |
|      2 | Слияние компаний: «Ravon Motors Kazakstan» -> «Ravon Motors Kazakhstan»                                                                      |         559 | ручная проверка                                                                                                                                                                                                                                                           |
|      2 | Слияние компаний: «Hyundai Com Trans Kazakhstan » -> «Hyundai Com Trans Kazakhstan»                                                          |         155 | ручная проверка                                                                                                                                                                                                                                                           |
|      2 | Слияние компаний: «ТОО "Eurasia Motor Zhaik"» -> «Eurasia Motor Zhaik»                                                                       |          15 | ручная проверка                                                                                                                                                                                                                                                           |
|      2 | Fuzzy-кандидат НЕ объединён: «Astana Motors» ~ «Caspian Motors»                                                                              |           0 | разные юрлица/нет подтверждения                                                                                                                                                                                                                                           |
|      2 | Fuzzy-кандидат НЕ объединён: «Hino Motors Kazakhstan» ~ «Ravon Motors Kazakhstan»                                                            |           0 | разные юрлица/нет подтверждения                                                                                                                                                                                                                                           |
|      2 | engine_volume: ',' -> '.', удалены L/MPI/GDI/CRDI/T и т.п.                                                                                   |       35685 |                                                                                                                                                                                                                                                                           |
|      2 | Jaguar I-Pace '400 Л.С.' -> NaN                                                                                                              |           3 | 400 — мощность (л.с.), у электромобиля объёма ДВС нет                                                                                                                                                                                                                     |
|      2 | '88 KWH' -> NaN (электромобиль)                                                                                                              |          10 | ёмкость батареи, а не объём                                                                                                                                                                                                                                               |
|      2 | Chevrolet Niva: нереалистичный объём -> 1.7                                                                                                  |          25 | паттерн x,7 = автозаполнение Excel; значение = модальное для модели; 542 строки Niva имеют 1,7                                                                                                                                                                            |
|      2 | Volkswagen Polo: нереалистичный объём -> 1.6                                                                                                 |           4 | паттерн x,7 = автозаполнение Excel; значение = модальное для модели                                                                                                                                                                                                       |
|      2 | Isuzu NMR: нереалистичный объём -> 3.0                                                                                                       |           5 | паттерн x,7 = автозаполнение Excel; значение = модальное для модели                                                                                                                                                                                                       |
|      2 | Оставлены без изменений объёмы >8 л у некоммерческих (с пометкой)                                                                            |           0 | проверка вручную                                                                                                                                                                                                                                                          |
|      2 | region/area -> Каждое Слово С Заглавной ('г.Алматы' -> 'Город Алматы')                                                                       |       39960 |                                                                                                                                                                                                                                                                           |
|      2 | transmission -> Автомат/Механика                                                                                                             |       36657 | AMT/DSG/DCT/PDK/CVT/Tiptronic = автомат                                                                                                                                                                                                                                   |
|      2 | Porsche Cayenne '8' -> Автомат (допущение)                                                                                                   |           5 | 8-ступенчатый Tiptronic, механики у модели нет                                                                                                                                                                                                                            |
|      2 | Неоднозначные transmission ('4WD','TDI','Передний','#Н/Д','0') -> NaN                                                                        |          48 | привод/двигатель вместо КПП                                                                                                                                                                                                                                               |
|      2 | model_year: удалены неразрывные пробелы ('2 019'->2019), Int64                                                                               |       39459 | NaN: 501                                                                                                                                                                                                                                                                  |
|      1 | Явные дубликаты после очистки (флаг is_duplicate) — сохранены                                                                                |       23522 | 23590 ед. (43.8% рынка). Нет ID сделки: строки qty=1 с одной ценой — отдельные продажи. Строгий режим: --drop-duplicates. Число больше, чем в сырых данных (18 698), т.к. после удаления 7 столбцов и унификации написаний (компании, привод, КПП) совпадает больше строк |

## 2. Замены значений: было -> стало (rows = затронуто строк)

| column       | old                            | new                            |   rows |
|:-------------|:-------------------------------|:-------------------------------|-------:|
| area         | г.Алматы                       | Город Алматы                   |  11177 |
| area         | г.Нур-Султан                   | Город Нур-Султан               |   8243 |
| area         | Южно-Казахстанская область     | Южно-Казахстанская Область     |   2880 |
| area         | Костанайская область           | Костанайская Область           |   2494 |
| area         | Атырауская область             | Атырауская Область             |   2164 |
| area         | Карагандинская область         | Карагандинская Область         |   2075 |
| area         | Экспорт область                | Экспорт Область                |   1810 |
| area         | Мангистауская область          | Мангистауская Область          |   1495 |
| area         | Западно-Казахстанская область  | Западно-Казахстанская Область  |   1493 |
| area         | Восточно-Казахстанская область | Восточно-Казахстанская Область |   1452 |
| area         | Актюбинская область            | Актюбинская Область            |   1351 |
| area         | Павлодарская область           | Павлодарская Область           |   1301 |
| area         | Кызылординская область         | Кызылординская Область         |    554 |
| area         | Северо-Казахстанская область   | Северо-Казахстанская Область   |    508 |
| area         | Акмолинская область            | Акмолинская Область            |    471 |
| area         | Алматинская область            | Алматинская Область            |    268 |
| area         | Жамбылская область             | Жамбылская Область             |    205 |
| area         | Туркестанская область          | Туркестанская Область          |     19 |
| company      | Astana Motors                  | Astana Motors                  |   2774 |
| company      | Равон Моторс Казахстан         | Ravon Motors Kazakhstan        |    947 |
| company      | Ravon Motors Kazakstan         | Ravon Motors Kazakhstan        |    559 |
| company      | ММС Рус                        | MMC RUS                        |    408 |
| company      | Hyundai Com Trans Kazakhstan   | Hyundai Com Trans Kazakhstan   |    155 |
| company      | Хино Моторс Казахстан          | Hino Motors Kazakhstan         |     39 |
| company      | Автокапитал                    | Autokapital                    |     33 |
| company      | ТОО "Eurasia Motor Zhaik"      | Eurasia Motor Zhaik            |     15 |
| company      | Mercur Autos                   | Mercur Auto                    |      4 |
| company      | Hino Motors                    | Hino Motors Kazakhstan         |      2 |
| company      | Каспиан Моторс                 | Caspian Motors                 |      1 |
| country      | Республика Казахстан           | KAZ                            |  19363 |
| country      | Российская Федерация           | RUS                            |  12846 |
| country      | Япония                         | JPN                            |   4595 |
| country      | Турция                         | TUR                            |   1167 |
| country      | Таиланд                        | THA                            |    970 |
| country      | США                            | USA                            |    289 |
| country      | Германия                       | DEU                            |    265 |
| country      | UK                             | GBR                            |    197 |
| country      | Китай                          | CHN                            |     94 |
| country      | Узбекистан                     | UZB                            |     70 |
| country      | Австрия                        | AUT                            |     33 |
| country      | Швеция                         | SWE                            |     18 |
| country      | Корея                          | KOR                            |     17 |
| country      | Нидерланды                     | NLD                            |     12 |
| country      | Испания                        | ESP                            |      9 |
| country      | Бельгия                        | BEL                            |      6 |
| country      | Польша                         | POL                            |      6 |
| country      | Венгрия                        | HUN                            |      2 |
| country      | Белоруссия                     | BLR                            |      1 |
| drive_type   | 2 WD                           | 2WD                            |   5078 |
| drive_type   | FF                             | FWD                            |   4578 |
| drive_type   | Передний                       | FWD                            |   3268 |
| drive_type   | 4 WD                           | 4WD                            |   2607 |
| drive_type   | Полный                         | 4WD                            |   1913 |
| drive_type   | Задний                         | RWD                            |   1469 |
| drive_type   | AWD                            | 4WD                            |    962 |
| drive_type   | Передний (FF)                  | FWD                            |    136 |
| drive_type   | 0                              | <NaN>                          |    116 |
| drive_type   | передний                       | FWD                            |     56 |
| drive_type   | quattro                        | 4WD                            |     47 |
| drive_type   | 4х2                            | 2WD                            |     38 |
| drive_type   | 4Motion                        | 4WD                            |     26 |
| drive_type   | 4x4                            | 4WD                            |     22 |
| drive_type   | 4х4                            | 4WD                            |     18 |
| drive_type   | 4x2                            | 2WD                            |     16 |
| drive_type   | 4х2.2                          | 2WD                            |     10 |
| drive_type   | 4X4                            | 4WD                            |      6 |
| drive_type   | полный                         | 4WD                            |      5 |
| drive_type   | #Н/Д                           | <NaN>                          |      4 |
| drive_type   | 4X2                            | 2WD                            |      4 |
| drive_type   | Астана                         | <NaN>                          |      2 |
| fuel_type    | Бензин                         | F                              |  34795 |
| fuel_type    | Дизель                         | D                              |   1762 |
| fuel_type    | бензин                         | F                              |    159 |
| fuel_type    | дизель                         | D                              |     41 |
| fuel_type    | Электричество                  | E                              |     10 |
| fuel_type    | гибрид                         | HYB                            |     10 |
| fuel_type    | 0                              | <NaN>                          |      3 |
| fuel_type    | Электро                        | E                              |      3 |
| region       | ЭКСПОРТ                        | Экспорт                        |   1810 |
| transmission | AT                             | Автомат                        |  11399 |
| transmission | 6 AT                           | Автомат                        |   8842 |
| transmission | MT                             | Механика                       |   3311 |
| transmission | CVT                            | Автомат                        |   2100 |
| transmission | Мех.                           | Механика                       |   2044 |
| transmission | CVT (вариатор)                 | Автомат                        |   1462 |
| transmission | 6AT                            | Автомат                        |   1166 |
| transmission | 5МТ                            | Механика                       |    993 |
| transmission | 5 МТ                           | Механика                       |    618 |
| transmission | 5MT                            | Механика                       |    614 |
| transmission | AMT                            | Автомат                        |    396 |
| transmission | 6MT                            | Механика                       |    384 |
| transmission | 6АТ                            | Автомат                        |    382 |
| transmission | 6 АТ                           | Автомат                        |    351 |
| transmission | АКП                            | Автомат                        |    329 |
| transmission | АКПП                           | Автомат                        |    230 |
| transmission | CVT(вAриATор)                  | Автомат                        |    203 |
| transmission | 6 MT                           | Механика                       |    197 |
| transmission | 8AT                            | Автомат                        |    151 |
| transmission | 4АТ                            | Автомат                        |    133 |
| transmission | АТ                             | Автомат                        |    117 |
| transmission | 4 АТ                           | Автомат                        |    105 |
| transmission | МТ                             | Механика                       |    104 |
| transmission | CVT (вариATор)                 | Автомат                        |     92 |
| transmission | 7DSG                           | Автомат                        |     89 |
| transmission | 9G-TRONIC                      | Автомат                        |     72 |
| transmission | 6DSG                           | Автомат                        |     71 |
| transmission | АT                             | Автомат                        |     61 |
| transmission | DSG                            | Автомат                        |     47 |
| transmission | 8АТ                            | Автомат                        |     46 |
| transmission | 7 DSG                          | Автомат                        |     42 |
| transmission | МКП                            | Механика                       |     35 |
| transmission | 8 АТ                           | Автомат                        |     34 |
| transmission | МКПП                           | Механика                       |     34 |
| transmission | Tiptronic                      | Автомат                        |     31 |
| transmission | 6 DSG                          | Автомат                        |     30 |
| transmission | 6A                             | Автомат                        |     29 |
| transmission | 6А                             | Автомат                        |     25 |
| transmission | 6МТ                            | Механика                       |     20 |
| transmission | Steptronic                     | Автомат                        |     20 |
| transmission | 4AT                            | Автомат                        |     19 |
| transmission | TDI                            | <NaN>                          |     19 |
| transmission | 7 DCT                          | Автомат                        |     17 |
| transmission | 7G-TRONIC                      | Автомат                        |     17 |
| transmission | МT                             | Механика                       |     17 |
| transmission | 6M/T                           | Механика                       |     16 |
| transmission | A/T                            | <NaN>                          |     16 |
| transmission | 5 AT                           | Автомат                        |     12 |
| transmission | 5M                             | Механика                       |     12 |
| transmission | PDK                            | Автомат                        |     12 |
| transmission | 8 АКПП Tiptronic S             | Автомат                        |     11 |
| transmission | S-tronic                       | Автомат                        |     11 |
| transmission | S-Tronic                       | Автомат                        |     10 |
| transmission | 6 МТ                           | Механика                       |      9 |
| transmission | 7 АКПП (PDK)                   | Автомат                        |      8 |
| transmission | 5AT                            | Автомат                        |      6 |
| transmission | 5АТ                            | Автомат                        |      6 |
| transmission | 7АКП                           | Автомат                        |      6 |
| transmission | 7АТ                            | Автомат                        |      6 |
| transmission | 9AT                            | Автомат                        |      6 |
| transmission | DCT                            | Автомат                        |      6 |
| transmission | 5М                             | Механика                       |      5 |
| transmission | 8                              | Автомат                        |      5 |
| transmission | 8АКПП                          | Автомат                        |      5 |
| transmission | М/T                            | Механика                       |      5 |
| transmission | #Н/Д                           | <NaN>                          |      4 |
| transmission | 7 АКП                          | Автомат                        |      3 |
| transmission | 0                              | <NaN>                          |      3 |
| transmission | 7AT                            | Автомат                        |      3 |
| transmission | 7DCT                           | Автомат                        |      3 |
| transmission | 8 АКПП (PDK)                   | Автомат                        |      3 |
| transmission | РЕДУКТОР                       | <NaN>                          |      3 |
| transmission | 8A                             | Автомат                        |      2 |
| transmission | M/T                            | Механика                       |      2 |
| transmission | А/T                            | <NaN>                          |      2 |
| transmission | 12AT                           | Автомат                        |      1 |
| transmission | 12АТ                           | Автомат                        |      1 |
| transmission | 7 АКПП PDK                     | Автомат                        |      1 |
| transmission | 8 AT                           | Автомат                        |      1 |
| transmission | 8-ступ АКПП                    | Автомат                        |      1 |
| transmission | Powershift S6                  | <NaN>                          |      1 |

### engine_volume: нетривиальные замены (текст/мощность/аномалии)

| column        | old          | new   |   rows |
|:--------------|:-------------|:------|-------:|
| engine_volume | 1,6 MPI      | 1.6   |   2208 |
| engine_volume | 2,0 MPI      | 2.0   |   1671 |
| engine_volume | 2.7          | 2.7   |    174 |
| engine_volume | 2,4G         | 2.4   |    163 |
| engine_volume | 4,98 L,      | 4.98  |    138 |
| engine_volume | 2.4G         | 2.4   |    135 |
| engine_volume | 2,4 GDI      | 2.4   |    131 |
| engine_volume | 2,4 MPI      | 2.4   |    126 |
| engine_volume | 1,2T         | 1.2   |     76 |
| engine_volume | 6,7L         | 6.7   |     31 |
| engine_volume | 8,4 L,       | 8.4   |     20 |
| engine_volume | 1,6 T-GDI    | 1.6   |     11 |
| engine_volume | 88 KWH       | <NaN> |     10 |
| engine_volume | #Н/Д         | <NaN> |      4 |
| engine_volume | 2,5 CRDI VGT | 2.5   |      4 |
| engine_volume | 2,5 CRDI WGT | 2.5   |      4 |
| engine_volume | 2.0h         | 2.0   |      4 |
| engine_volume | 2,0 CRDI     | 2.0   |      3 |
| engine_volume | 400 Л.С.     | <NaN> |      3 |
| engine_volume | 1,4 Turbo    | 1.4   |      2 |
| engine_volume | 3,0 L        | 3.0   |      1 |
| engine_volume | 4,3,         | 4.3   |      1 |

Полная таблица: cleaning_value_mapping.csv
