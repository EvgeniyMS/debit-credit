# pip install psycopg2-binary
import csv
from datetime import datetime
import psycopg2

DB = dict(host="localhost", port=5432, dbname="debitcredit", user="evgeniy", password="?????")
CSV_PATH = "operations.csv"

ACCOUNT_COLS = ["ТБ кред", "ВТБ накопит", "ВТБ Мир", "ТБ Black",
                "ТБ накопит", "ТБ вклад", "Альфа вклад", "Наличные"]


def parse_amount(s):
    if not s:
        return None
    s = s.strip()
    if not s:
        return None
    s = (s.replace("\u00a0", "")     # неразрывный пробел
           .replace(" ", "")
           .replace("₽", "")
           .replace("RUB", "")
           .replace("руб.", "")
           .strip()
           .replace(",", "."))
    try:
        return float(s)
    except ValueError:
        return None


def parse_date(s):
    return datetime.strptime(s.strip(), "%d.%m.%Y").date()


def main():
    conn = psycopg2.connect(**DB)
    cur = conn.cursor()

    def get_or_create(table, name):
        cur.execute(f"SELECT id FROM {table} WHERE name = %s", (name,))
        r = cur.fetchone()
        if r:
            return r[0]
        cur.execute(f"INSERT INTO {table}(name) VALUES (%s) RETURNING id", (name,))
        print(f"  + новая запись в {table}: {name!r}")
        return cur.fetchone()[0]

    inserted = 0
    skipped = []

    with open(CSV_PATH, encoding="utf-8-sig", newline="") as f:
        reader = csv.reader(f, delimiter=";")
        header = [h.strip() for h in next(reader)]

        # базовые индексы
        i_date, i_cat, i_det = 0, 1, 2

        # индексы счетов по именам из шапки
        acc_idx = []
        for name in ACCOUNT_COLS:
            try:
                acc_idx.append((name, header.index(name)))
            except ValueError:
                print(f"WARN: колонка {name!r} не найдена в шапке — пропускаю")

        # Notes
        i_notes = None
        for i, h in enumerate(header):
            if h.strip().lower() == "notes":
                i_notes = i
                break

        for line_no, row in enumerate(reader, start=2):
            if not row or all(not c.strip() for c in row):
                continue

            try:
                d = parse_date(row[i_date])
                cat = row[i_cat].strip()
                det = row[i_det].strip()

                pairs = []
                for acc_name, idx in acc_idx:
                    if idx < len(row):
                        v = parse_amount(row[idx])
                        if v is not None:
                            pairs.append((acc_name, v))

                if not pairs:
                    skipped.append((line_no, "нет сумм"))
                    continue
                if len(pairs) > 4:
                    skipped.append((line_no, f"слишком много счетов ({len(pairs)})"))
                    continue

                notes = None
                if i_notes is not None and i_notes < len(row):
                    notes = row[i_notes].strip() or None

                # ссылки на справочники
                cat_id = get_or_create("category", cat)
                det_id = get_or_create("details", det)
                acc_pairs = [(get_or_create("accounts", a), v) for a, v in pairs]

                # добить до 4 слотов
                while len(acc_pairs) < 4:
                    acc_pairs.append((None, None))
                (a0, v0), (a1, v1), (a2, v2), (a3, v3) = acc_pairs

                cur.execute(
                    """INSERT INTO operations
                         (date, category_id, details_id,
                          account, value,
                          account_1, value_1,
                          account_2, value_2,
                          account_3, value_3,
                          notes)
                       VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
                    (d, cat_id, det_id,
                     a0, v0, a1, v1, a2, v2, a3, v3, notes),
                )
                inserted += 1

            except Exception as e:
                skipped.append((line_no, str(e)))

    conn.commit()
    cur.close()
    conn.close()

    print(f"\nВставлено операций: {inserted}")
    if skipped:
        print("Пропущено строк:")
        for ln, reason in skipped:
            print(f"  строка {ln}: {reason}")


if __name__ == "__main__":
    main()