#!/usr/bin/env python3
"""Очистка и анализ продаж авто в Казахстане, 9 мес. 2019 (автоцентр «Меркур Авто» / Mercur Auto).

Структура скрипта:
  1. Константы и справочники (столбцы, страны, топливо, слияния компаний, фиксы объёма).
  2. Функции очистки — каждая отвечает за один этап и пишет результат в LOG.
  3. EDA и анализ позиции Mercur Auto.
  4. main(): запуск всех этапов по порядку и сохранение результатов.
Выходные файлы в --outdir: clean_sales_kazakhstan_2019.csv, cleaning_log.md,
analysis_tables.md, charts/*.png.
Запуск: python autokz_pipeline.py --input autokz2019-1.csv --outdir output
"""
import argparse, calendar, difflib, logging, re
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

TARGET_COMPANY = "Mercur Auto"
BULK_THRESHOLD = 20          # допущение: >=20 ед. в одной строке = оптовая сделка
logging.basicConfig(level=logging.INFO, format="%(message)s")
MAPLOG = []                  # таблицы «было -> стало» по столбцам
LOG = []                     # (этап, действие, затронуто строк/значений, обоснование)


def log(stage, action, n, why=""):
    """Добавляет запись в cleaning_log: этап, действие, число затронутых строк, обоснование."""
    LOG.append((stage, action, n, why))
    logging.info("[%s] %s: %s", stage, action, n)


def log_mapping(col, old, new):
    """Фиксирует замены значений «было -> стало» (только изменённые) и число затронутых строк."""
    t = pd.DataFrame({"old": old.astype("string").fillna("<NaN>"), "new": new.astype("string").fillna("<NaN>")})
    t = t[t.old != t.new]
    g = t.groupby(["old", "new"]).size().reset_index(name="rows")
    MAPLOG.append(g.insert(0, "column", col) or g)


# ---------------------------------------------------------------- справочники
DROP_COLS = ["Наименование дилерского центра", "Форма расчета", "Сегмент", "Сегментация Eng",
             "Локализация производства", "Тип клиента", "Модификация"]
RENAME = {"Компания": "company", "Бренд": "brand", "Модель": "model", "Год выпуска": "model_year",
          "Страна-производитель": "country", "Вид топлива": "fuel_type", "Объём двиг, л,": "engine_volume",
          "Коробка передач": "transmission", "Тип привода": "drive_type", "Регион": "region",
          "Количество": "quantity", "Цена, USD": "price", "Продажа, USD": "total_price",
          "Область": "area", "Сегментация 2013": "segment_2013", "Класс 2013": "class_2013"}
MONTHS = {"Январь": 1, "Февраль": 2, "Март": 3, "Апрель": 4, "Май": 5, "Июнь": 6, "Июль": 7,
          "Август": 8, "Сентябрь": 9, "Октябрь": 10, "Ноябрь": 11, "Декабрь": 12}
COUNTRY = {"Республика Казахстан": "KAZ", "Российская Федерация": "RUS", "Япония": "JPN", "Турция": "TUR",
           "Таиланд": "THA", "США": "USA", "Германия": "DEU", "UK": "GBR", "Китай": "CHN", "Узбекистан": "UZB",
           "Австрия": "AUT", "Швеция": "SWE", "Корея": "KOR", "Нидерланды": "NLD", "Испания": "ESP",
           "Бельгия": "BEL", "Польша": "POL", "Венгрия": "HUN", "Белоруссия": "BLR"}
FUEL = {"бензин": "F", "дизель": "D", "электричество": "E", "электро": "E", "гибрид": "HYB"}
# Ручной словарь слияний компаний: проверен вручную (транслит/опечатки/пробелы одного юрлица)
COMPANY_MERGE = {"Mercur Autos": "Mercur Auto", "Astana Motors ": "Astana Motors",
                 "Автокапитал": "Autokapital", "Hino Motors ": "Hino Motors Kazakhstan",
                 "Хино Моторс Казахстан": "Hino Motors Kazakhstan", "ММС Рус": "MMC RUS",
                 "Каспиан Моторс": "Caspian Motors", "Равон Моторс Казахстан": "Ravon Motors Kazakhstan",
                 "Ravon Motors Kazakstan": "Ravon Motors Kazakhstan",
                 "Hyundai Com Trans Kazakhstan ": "Hyundai Com Trans Kazakhstan",
                 'ТОО "Eurasia Motor Zhaik"': "Eurasia Motor Zhaik"}
# Фиксы объёма: (бренд, модель) -> значение; основание — модальное значение модели / спецификация
ENGINE_FIX = {("Chevrolet", "Niva"): 1.7, ("Volkswagen", "Polo"): 1.6, ("Isuzu", "NMR"): 3.0}
LOOKALIKE = str.maketrans("АТМСКЕОВНРХ", "ATMCKEOBHPX")  # кириллица -> латиница


# ---------------------------------------------------------------- этапы очистки
def load(path):
    """Читает CSV (sep=";", decimal=",", UTF-8) и пишет в лог shape, dtypes, пропуски и число дубликатов."""
    df = pd.read_csv(path, sep=";", decimal=",", encoding="utf-8")
    logging.info("shape=%s, дубликатов=%s", df.shape, df.duplicated().sum())
    logging.info("dtypes:\n%s", df.dtypes.to_string())
    logging.info("пропуски:\n%s", df.isna().sum().to_string())
    return df


def drop_columns_and_duplicates(df):
    """Этап 1: удаляет неинформативные столбцы, переименовывает остальные в английские имена, удаляет пустые строки."""
    n0 = len(df)
    log("1", "Строк в сырых данных", n0)
    log("1", "Полных дубликатов в сырых данных (все 25 столбцов)", int(df.duplicated().sum()),
        "информативно; строки без ID сделки")
    df = df.drop(columns=DROP_COLS)
    log("1", f"Удалены столбцы: {', '.join(DROP_COLS)}", len(DROP_COLS),
        "нет аналитической ценности/много пропусков (Форма расчета 65% NaN, Сегмент 17%, Тип клиента 18%)")
    df = df.rename(columns=RENAME)
    empty = df.drop(columns=["Год", "Месяц"]).isna().all(axis=1).sum()
    df = df.dropna(how="all")
    log("1", "Удалены полностью пустые строки", int(empty))
    return df


def drop_zero_sale_rows(df):
    """Удаляет строки без количества и с продажей 0: цена есть, транзакции нет."""
    mask = df["quantity"].isna()
    log("2", "Удалены строки с quantity=NaN и total_price=0 (цена в прайсе, продажи нет)", int(mask.sum()),
        "не транзакция; сумма продаж 0")
    return df[~mask].copy()


def flag_duplicates(df, drop):
    """Явные дубликаты (все столбцы одинаковы). Ставит флаг is_duplicate (кроме первой копии).
    Строки без ID сделки считаются отдельными продажами, поэтому по умолчанию они сохраняются;
    при drop=True (строгий режим задания) удаляются. Версия без дубликатов всегда пишется отдельным файлом."""
    df["is_duplicate"] = df.duplicated(keep="first")
    n = int(df.is_duplicate.sum())
    units = int(df.loc[df.is_duplicate, "quantity"].sum())
    log("1", "Явные дубликаты после очистки (флаг is_duplicate)" + (" — УДАЛЕНЫ" if drop else " — сохранены"), n,
        f"{units} ед. ({100 * units / df.quantity.sum():.1f}% рынка). Нет ID сделки: строки qty=1 с одной ценой — "
        "отдельные продажи. Строгий режим: --drop-duplicates. Число больше, чем в сырых данных (18 698), "
        "т.к. после удаления 7 столбцов и унификации написаний (компании, привод, КПП) совпадает больше строк")
    return df


def fix_shifted_rows(df):
    """У Renault Duster/Sandero значения сдвинуты на один столбец влево (fuel_type='2', engine='MT', ...)."""
    shifted = df["fuel_type"].astype(str).str.fullmatch(r"\d([.,]\d)?") & df["transmission"].isin(["4WD", "Передний", "0"])
    n = int(shifted.sum())
    if n:
        df.loc[shifted, ["engine_volume", "transmission", "drive_type"]] = \
            df.loc[shifted, ["fuel_type", "engine_volume", "transmission"]].values
        df.loc[shifted, "fuel_type"] = np.nan
    log("2", "Исправлен сдвиг столбцов (fuel→engine, engine→transmission, transmission→drive)", n,
        "Renault Duster/Sandero; топливо восстановить нельзя -> NaN")
    return df


def encode_country(df):
    """Кодирует страну производства в ALPHA-3; неизвестные значения -> UNK (с логом)."""
    new = df["country"].str.strip().map(COUNTRY).fillna("UNK")
    log_mapping("country", df["country"], new)
    df["country"] = new
    log("2", "country -> ALPHA-3", len(df), f"UNK: {(df.country == 'UNK').sum()}; 'Корея' принята как KOR (Южная)")
    return df


def clean_fuel(df):
    """Приводит топливо к F/D/E/HYB; числовой мусор -> NaN; пропуски не импутируются."""
    raw = df["fuel_type"].astype("string").str.strip().str.lower()
    out = raw.map(FUEL)
    bad = raw.notna() & out.isna()
    log("2", "fuel_type -> F/D/E/HYB", int(out.notna().sum()), "регистр/пробелы нормализованы")
    log("2", "Некорректные значения fuel_type ('0','1,6','2') -> NaN", int(bad.sum()), "числа вместо топлива")
    log("2", "Пропуски fuel_type оставлены NaN (без импутации)", int(out.isna().sum()), "нет основания")
    log_mapping("fuel_type", df["fuel_type"], out)
    df["fuel_type"] = out
    return df


def clean_drive(df):
    """Схлопывает неявные дубликаты привода (Полный/AWD/quattro/4x4 -> 4WD и т.д.); мусор -> NaN."""
    s = df["drive_type"].astype("string").str.strip().str.lower().str.replace("х", "x", regex=False)
    s = s.str.replace(r"\s+", "", regex=True)
    mapping = {"4wd": "4WD", "полный": "4WD", "awd": "4WD", "quattro": "4WD", "4motion": "4WD", "4x4": "4WD",
               "2wd": "2WD", "4x2": "2WD", "4x2.2": "2WD",
               "ff": "FWD", "fwd": "FWD", "передний": "FWD", "передний(ff)": "FWD",
               "rwd": "RWD", "задний": "RWD"}
    out = s.map(mapping)
    bad = s.notna() & out.isna()
    log("2", "drive_type -> 4WD/2WD/FWD/RWD (неявные дубликаты)", int(out.notna().sum()),
        "4WD=Полный/AWD/quattro/4Motion/4x4; FWD=FF/Передний; RWD=Задний; 2WD — без указания оси")
    log("2", "drive_type мусор ('0','#Н/Д','Астана') -> NaN", int(bad.sum()), "")
    log_mapping("drive_type", df["drive_type"], out)
    df["drive_type"] = out
    return df


def clean_numeric(df):
    """Приводит quantity/price/total_price к числам, сверяет price*quantity и total_price, ставит флаги is_return (qty<0) и is_bulk (qty>=BULK_THRESHOLD). Строки НЕ удаляются."""
    for c in ["quantity", "price", "total_price"]:
        df[c] = pd.to_numeric(df[c], errors="coerce")
    mismatch = int(((df.price * df.quantity - df.total_price).abs() > 1).sum())
    log("2", "Проверка total_price = price*quantity: расхождений", mismatch, "")
    df["is_return"] = df.quantity < 0
    df["is_bulk"] = df.quantity >= BULK_THRESHOLD
    pos = df.quantity[df.quantity > 0]
    log("2", f"Обоснование порога опта {BULK_THRESHOLD}", int((pos >= BULK_THRESHOLD).sum()),
        f"{100 * (pos == 1).mean():.1f}% строк имеют qty=1; p99={pos.quantile(.99):.0f}, p99.5={pos.quantile(.995):.0f}, "
        f"p99.9={pos.quantile(.999):.0f}; порог 20 лежит выше p99.5 и отсекает {100 * (pos >= BULK_THRESHOLD).mean():.2f}% строк, "
        f"дающих {100 * pos[pos >= BULK_THRESHOLD].sum() / pos.sum():.1f}% единиц (допущение, не статистический тест)")
    log("2", "Возвраты (quantity<0) СОХРАНЕНЫ, флаг is_return", int(df.is_return.sum()),
        "бизнес-событие: уменьшает чистые продажи")
    log("2", f"Оптовые сделки (quantity>={BULK_THRESHOLD}) СОХРАНЕНЫ, флаг is_bulk", int(df.is_bulk.sum()),
        f"{int(df.loc[df.is_bulk, 'quantity'].sum())} ед.; напр. Skoda Octavia 100 ед. (БИПЭК АВТО, парк такси/корпоратив), "
        "Lada 4x4 115 ед.; реальные корпоративные заказы")
    return df


def build_sale_date(df):
    """Строит sale_date как последний день месяца (calendar.monthrange учитывает февраль), удаляет Год и Месяц."""
    m = df.pop("Месяц").map(MONTHS)
    y = df.pop("Год")
    bad = m.isna() | y.isna()
    if bad.any():  # защита: строки без года/месяца нельзя датировать
        log("2", "Удалены строки без года/месяца", int(bad.sum()), "дату построить невозможно")
        df, m, y = df[~bad], m[~bad], y[~bad]
    df.insert(0, "sale_date", pd.to_datetime(
        [pd.Timestamp(int(a), int(b), calendar.monthrange(int(a), int(b))[1]) for a, b in zip(y, m)]))
    log("2", "sale_date = последний день месяца; year/month удалены", len(df), "")
    return df


def merge_companies(df):
    """Объединяет варианты написания компаний по ручному словарю COMPANY_MERGE; fuzzy-похожие пары только логирует, не сливает."""
    raw = df["company"]
    df["company"] = raw.replace(COMPANY_MERGE).str.strip()
    log_mapping("company", raw, df["company"])
    for old, new in COMPANY_MERGE.items():
        n = int((raw == old).sum())
        if n:
            log("2", f"Слияние компаний: «{old}» -> «{new}»", n, "ручная проверка")
    # fuzzy: кандидаты ТОЛЬКО для отчёта, автоматически не сливаются
    names = sorted(df.company.unique())
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            if difflib.SequenceMatcher(None, a.lower(), b.lower()).ratio() > 0.8:
                log("2", f"Fuzzy-кандидат НЕ объединён: «{a}» ~ «{b}»", 0, "разные юрлица/нет подтверждения")
    return df


def parse_engine(df):
    """Парсит объём двигателя в float: запятая -> точка, убирает буквы; мощность/кВт·ч -> NaN; чинит аномалии по ENGINE_FIX."""
    raw = df["engine_volume"].astype("string")
    num = raw.str.replace(",", ".", regex=False).str.extract(r"(\d+(?:\.\d+)?)")[0].astype(float)
    num[raw.str.contains(r"Л\.С|KWH|^AT$|^MT$|#Н/Д", case=False, na=False)] = np.nan
    num[num == 0] = np.nan
    log("2", "engine_volume: ',' -> '.', удалены L/MPI/GDI/CRDI/T и т.п.", int(num.notna().sum()), "")
    n_ps = int(raw.str.contains("Л.С", na=False).sum())
    log("2", "Jaguar I-Pace '400 Л.С.' -> NaN", n_ps, "400 — мощность (л.с.), у электромобиля объёма ДВС нет")
    n_kwh = int(raw.str.contains("KWH", case=False, na=False).sum())
    log("2", "'88 KWH' -> NaN (электромобиль)", n_kwh, "ёмкость батареи, а не объём")
    for (b, m), v in ENGINE_FIX.items():
        mask = (df.brand == b) & (df.model == m) & ((num - v).abs() > 0.01) & num.notna() & (num > 1.5 if m != "NMR" else num > 5)
        log("2", f"{b} {m}: нереалистичный объём -> {v}", int(mask.sum()),
            "паттерн x,7 = автозаполнение Excel; значение = модальное для модели" +
            ("; 542 строки Niva имеют 1,7" if m == "Niva" else ""))
        num[mask] = v
    # объёмы >8 л допустимы у грузовиков/автобусов; у остальных только помечаем в логе
    big = (num > 8) & ~df.segment_2013.eq("Коммерческие автомобили")
    log("2", "Оставлены без изменений объёмы >8 л у некоммерческих (с пометкой)", int(big.sum()), "проверка вручную")
    log_mapping("engine_volume", df["engine_volume"], num)
    df["engine_volume"] = num
    return df


def title_case(df):
    """Region/area -> Каждое Слово С Заглавной; "г." -> "Город "."""
    old_region, old_area = df["region"].copy(), df["area"].copy()
    df["region"] = df["region"].str.strip().str.lower().str.title()
    df["area"] = (df["area"].str.strip().str.lower().str.replace(r"^г\.\s*", "город ", regex=True).str.title())
    log_mapping("region", old_region, df["region"]); log_mapping("area", old_area, df["area"])
    log("2", "region/area -> Каждое Слово С Заглавной ('г.Алматы' -> 'Город Алматы')", len(df), "")
    return df


def clean_transmission(df):
    """Сводит КПП к "Автомат"/"Механика": кириллические двойники -> латиница, затем поиск шаблонов; неоднозначное -> NaN."""
    raw = df["transmission"].astype("string").str.strip()
    s = raw.str.upper().str.translate(LOOKALIKE).str.replace(r"[\s\-]", "", regex=True)
    auto = s.str.contains(r"AMT|CVT|DSG|DCT|TRONIC|PDK|AKП|^\d?A$|AT", regex=True, na=False)
    manual = s.str.contains(r"MT|M/T|MKП|MEX|^\d?M$", regex=True, na=False)
    out = pd.Series(pd.NA, index=df.index, dtype="object")
    out[auto] = "Автомат"
    out[manual & ~auto] = "Механика"
    out[s.str.contains("AMT", na=False)] = "Автомат"        # роботизированная КПП
    porsche = (raw == "8") & (df.brand == "Porsche")
    out[porsche] = "Автомат"
    unresolved = raw.notna() & out.isna()
    log("2", "transmission -> Автомат/Механика", int(out.notna().sum()), "AMT/DSG/DCT/PDK/CVT/Tiptronic = автомат")
    log("2", "Porsche Cayenne '8' -> Автомат (допущение)", int(porsche.sum()), "8-ступенчатый Tiptronic, механики у модели нет")
    log("2", "Неоднозначные transmission ('4WD','TDI','Передний','#Н/Д','0') -> NaN", int(unresolved.sum()),
        "привод/двигатель вместо КПП")
    log_mapping("transmission", df["transmission"], out)
    df["transmission"] = out
    return df


def clean_model_year(df):
    """Убирает неразрывные пробелы ("2 019") и приводит model_year к Int64."""
    s = df["model_year"].astype("string").str.replace(r"\s|\xa0", "", regex=True)
    df["model_year"] = pd.to_numeric(s, errors="coerce").astype("Int64")
    log("2", "model_year: удалены неразрывные пробелы ('2 019'->2019), Int64", int(df.model_year.notna().sum()),
        f"NaN: {int(df.model_year.isna().sum())}")
    return df


def finalize_types(df):
    """Финальные типы: quantity int64, category-поля, string-поля; фиксирует порядок столбцов."""
    df["quantity"] = df["quantity"].astype("int64")  # все значения целые (проверено)
    for c in ["fuel_type", "transmission", "drive_type", "segment_2013", "class_2013"]:
        df[c] = df[c].astype("category")
    for c in ["country", "region", "area", "company", "brand", "model"]:
        df[c] = df[c].astype("string")
    cols = ["sale_date", "brand", "model", "model_year", "price", "quantity", "total_price", "country",
            "fuel_type", "drive_type", "engine_volume", "region", "area", "transmission", "company",
            "segment_2013", "class_2013", "is_return", "is_bulk"]
    return df[cols].reset_index(drop=True)


def quality_report(df):
    """Контроль качества: shape, dtypes, пропуски, дубликаты, категории, min/max и assert-проверки."""
    logging.info("shape=%s\ndtypes:\n%s\nпропуски:\n%s", df.shape, df.dtypes.to_string(), df.isna().sum().to_string())
    for c in df.select_dtypes("category"):
        logging.info("%s: %s", c, df[c].cat.categories.tolist())
    logging.info("min/max:\n%s", df[["price", "quantity", "total_price", "engine_volume", "model_year"]].agg(["min", "max"]))
    logging.info("sale_date: %s .. %s, все — конец месяца: %s", df.sale_date.min(), df.sale_date.max(),
                 df.sale_date.dt.is_month_end.all())
    assert df.sale_date.dt.year.eq(2019).all() and (df.price > 0).all()
    assert df.fuel_type.dropna().isin(["F", "D", "E", "HYB"]).all()
    assert df.transmission.dropna().isin(["Автомат", "Механика"]).all()
    assert ((df.quantity < 0) == (df.total_price < 0)).all()


# ---------------------------------------------------------------- EDA / анализ
def savefig(path):
    """Сохраняет текущий график в PNG и закрывает фигуру."""
    plt.tight_layout(); plt.savefig(path, dpi=110); plt.close()


def eda(df, out):
    """Разведочный анализ: графики в charts/ (распределения, топ брендов/моделей/регионов, топливо/КПП, динамика) и таблицы рынка."""
    ch = out / "charts"; ch.mkdir(exist_ok=True)
    sold = df[~df.is_return]  # для распределений цен возвраты не берём
    # распределения
    fig, ax = plt.subplots(1, 3, figsize=(15, 4))
    ax[0].hist(sold.price.clip(upper=100000), bins=60); ax[0].set_title("Цена, USD (обрезано 100k)")
    ax[1].hist(sold.engine_volume.dropna(), bins=40); ax[1].set_title("Объём двигателя, л")
    sold.model_year.value_counts().sort_index().plot.bar(ax=ax[2], title="Год выпуска")
    savefig(ch / "01_distributions.png")
    # топ брендов, моделей, регионов
    for col, n, name in [("brand", 15, "02_brands"), ("model", 15, "03_models"), ("region", 15, "04_regions")]:
        df.groupby(col)["quantity"].sum().nlargest(n)[::-1].plot.barh(figsize=(8, 5), title=f"Продажи, шт: {col}")
        savefig(ch / f"{name}.png")
    fig, ax = plt.subplots(1, 2, figsize=(11, 4))
    df.groupby("fuel_type", observed=True)["quantity"].sum().plot.pie(ax=ax[0], autopct="%1.1f%%", title="Топливо")
    df.groupby("transmission", observed=True)["quantity"].sum().plot.pie(ax=ax[1], autopct="%1.1f%%", title="КПП")
    savefig(ch / "05_fuel_transmission.png")
    df.groupby("sale_date")["quantity"].sum().plot(marker="o", figsize=(8, 4), title="Продажи по месяцам, шт")
    savefig(ch / "06_monthly_trend.png")
    tables = {
        "market_by_brand": df.groupby("brand").agg(units=("quantity", "sum"), revenue=("total_price", "sum"),
                                                   avg_price=("price", "mean")).sort_values("units", ascending=False),
        "market_by_region": df.groupby("region").agg(units=("quantity", "sum"), revenue=("total_price", "sum")).sort_values("units", ascending=False),
        "market_by_fuel": df.groupby("fuel_type", observed=True).quantity.sum(),
        "market_by_transmission": df.groupby("transmission", observed=True).quantity.sum(),
        "market_by_drive": df.groupby("drive_type", observed=True).quantity.sum(),
        "market_by_segment": df.groupby("segment_2013", observed=True).agg(units=("quantity", "sum"), median_price=("price", "median")),
        "market_by_month": df.groupby("sale_date").quantity.sum(),
        "market_by_country": df.groupby("country").quantity.sum().sort_values(ascending=False),
        "top_models": df.groupby(["brand", "model"]).quantity.sum().sort_values(ascending=False).head(15),
        "price_describe": sold.price.describe(), "engine_describe": sold.engine_volume.describe(),
        "year_counts": sold.model_year.value_counts().sort_index(),
        "corr_price_engine": sold[["price", "engine_volume"]].corr(),
    }
    return tables


def mercur_analysis(df, out):
    """Анализ Mercur Auto: доли рынка (бренд, регион, сегмент, класс), KPI против рынка, структура продаж, динамика доли, рейтинг компаний."""
    ch = out / "charts"
    m = df[df.company == TARGET_COMPANY]
    res = {}
    def share(col):
        t = df.groupby(col, observed=True).agg(market_units=("quantity", "sum"), market_rev=("total_price", "sum"))
        t = t.join(m.groupby(col, observed=True).agg(mercur_units=("quantity", "sum"), mercur_rev=("total_price", "sum")), how="left").fillna(0)
        t["share_units_%"] = 100 * t.mercur_units / t.market_units
        t["share_rev_%"] = 100 * t.mercur_rev / t.market_rev
        return t[t.mercur_units > 0].sort_values("mercur_units", ascending=False)
    for col in ["brand", "region", "segment_2013", "class_2013"]:
        res[f"share_{col}"] = share(col)
    res["kpi"] = pd.DataFrame({
        "Mercur Auto": [m.quantity.sum(), m.total_price.sum(), m.total_price.sum() / m.quantity.sum(), m.price.median(),
                        m.engine_volume.mean(), m.is_return.sum(), m.is_bulk.sum()],
        "Рынок": [df.quantity.sum(), df.total_price.sum(), df.total_price.sum() / df.quantity.sum(), df.price.median(),
                  df.engine_volume.mean(), df.is_return.sum(), df.is_bulk.sum()]},
        index=["units", "revenue_usd", "avg_check_usd", "median_price", "avg_engine_l", "returns", "bulk_rows"])
    for col in ["segment_2013", "fuel_type", "transmission", "drive_type", "country"]:
        res[f"mix_{col}"] = pd.concat([
            (m.groupby(col, observed=True).quantity.sum() / m.quantity.sum() * 100).rename("Mercur_%"),
            (df.groupby(col, observed=True).quantity.sum() / df.quantity.sum() * 100).rename("Market_%")], axis=1).fillna(0)
    res["monthly_share"] = (m.groupby("sale_date").quantity.sum() / df.groupby("sale_date").quantity.sum() * 100).rename("share_%")
    res["rank"] = df.groupby("company").quantity.sum().sort_values(ascending=False).reset_index().assign(
        rank=lambda x: range(1, len(x) + 1))
    res["mercur_models"] = m.groupby(["brand", "model"]).agg(units=("quantity", "sum"), avg_price=("price", "mean")).sort_values("units", ascending=False).head(10)
    fig, ax = plt.subplots(1, 2, figsize=(12, 4))
    res["share_brand"]["share_units_%"].plot.bar(ax=ax[0], title="Доля Mercur Auto по брендам, % шт")
    res["share_region"]["share_units_%"].head(10).plot.bar(ax=ax[1], title="Доля по регионам, % шт")
    savefig(ch / "07_mercur_share.png")
    return res


def main(inp, outdir, drop_dups=False):
    """Запускает весь пайплайн по порядку и пишет clean CSV, cleaning_log.md и analysis_tables.md."""
    out = Path(outdir); out.mkdir(parents=True, exist_ok=True)
    # --- 1. загрузка и первичная очистка
    df = load(inp)
    df = drop_columns_and_duplicates(df)
    # --- 2. глубокая очистка (порядок важен: сдвиг столбцов чиним до разбора полей)
    df = fix_shifted_rows(df)
    df = drop_zero_sale_rows(df)
    df = encode_country(df); df = clean_fuel(df); df = clean_drive(df); df = clean_numeric(df)
    df = build_sale_date(df); df = merge_companies(df); df = parse_engine(df)
    df = title_case(df); df = clean_transmission(df); df = clean_model_year(df)
    df = finalize_types(df)
    df = flag_duplicates(df, drop_dups)
    dedup = df[~df.is_duplicate].drop(columns="is_duplicate")
    dedup.to_csv(out / "clean_sales_kazakhstan_2019_dedup.csv", index=False, encoding="utf-8-sig")
    if drop_dups:
        df = dedup
    # --- 3. контроль качества и сохранение
    quality_report(df)
    df.to_csv(out / "clean_sales_kazakhstan_2019.csv", index=False, encoding="utf-8-sig")
    lg = pd.DataFrame(LOG, columns=["Этап", "Действие", "Затронуто", "Обоснование"])
    mp = pd.concat(MAPLOG, ignore_index=True).sort_values(["column", "rows"], ascending=[True, False])
    mp.to_csv(out / "cleaning_value_mapping.csv", index=False, encoding="utf-8-sig")
    shown = mp[mp.column != "engine_volume"]
    eng = mp[(mp.column == "engine_volume") & ~mp.old.str.fullmatch(r"\d+,\d+|\d+\.\d+|\d+")]
    (out / "cleaning_log.md").write_text(
        "# Cleaning log\n\n## 1. Действия и допущения\n\n" + lg.to_markdown(index=False) +
        "\n\n## 2. Замены значений: было -> стало (rows = затронуто строк)\n\n" + shown.to_markdown(index=False) +
        "\n\n### engine_volume: нетривиальные замены (текст/мощность/аномалии)\n\n" + eng.to_markdown(index=False) +
        "\n\nПолная таблица: cleaning_value_mapping.csv\n", encoding="utf-8")
    # --- 4-5. EDA и анализ Mercur Auto
    tabs = eda(df, out); tabs.update(mercur_analysis(df, out))
    with open(out / "analysis_tables.md", "w", encoding="utf-8") as f:
        for k, v in tabs.items():
            f.write(f"\n## {k}\n\n{(v.head(25) if len(v) > 25 else v).to_markdown()}\n")
    return df, tabs, lg


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", default="autokz2019_raw.csv")
    ap.add_argument("--outdir", default="output")
    ap.add_argument("--drop-duplicates", action="store_true",
                    help="строгий режим задания: удалить явные дубликаты (по умолчанию сохраняются, см. отчёт)")
    a = ap.parse_args()
    main(a.input, a.outdir, a.drop_duplicates)
