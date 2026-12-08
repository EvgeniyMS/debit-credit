BEGIN;

DROP VIEW  IF EXISTS v_monthly_by_category CASCADE;
DROP VIEW  IF EXISTS v_account_balances   CASCADE;
DROP VIEW  IF EXISTS v_operations         CASCADE;
DROP TABLE IF EXISTS operations CASCADE;
DROP TABLE IF EXISTS category   CASCADE;
DROP TABLE IF EXISTS details    CASCADE;
DROP TABLE IF EXISTS accounts   CASCADE;

-- ===== Справочники =====
CREATE TABLE category (
    id   bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name text   NOT NULL UNIQUE
);
COMMENT ON TABLE  category      IS 'Справочник категорий операций';
COMMENT ON COLUMN category.id   IS 'Идентификатор категории';
COMMENT ON COLUMN category.name IS 'Наименование категории (уникальное)';

CREATE TABLE details (
    id   bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name text   NOT NULL UNIQUE
);
COMMENT ON TABLE  details      IS 'Справочник детализаций операций';
COMMENT ON COLUMN details.id   IS 'Идентификатор детализации';
COMMENT ON COLUMN details.name IS 'Наименование детализации (уникальное)';

CREATE TABLE accounts (
    id   bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name text   NOT NULL UNIQUE
);
COMMENT ON TABLE  accounts      IS 'Справочник счетов (карты, вклады, наличные и т.п.)';
COMMENT ON COLUMN accounts.id   IS 'Идентификатор счёта';
COMMENT ON COLUMN accounts.name IS 'Наименование счёта (уникальное)';

-- ===== Основная таблица =====
CREATE TABLE operations (
    id          bigint        GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    date        date          NOT NULL,
    category_id bigint        NOT NULL REFERENCES category(id) ON DELETE RESTRICT,
    details_id  bigint        NOT NULL REFERENCES details(id)  ON DELETE RESTRICT,

    account     bigint        NOT NULL REFERENCES accounts(id) ON DELETE RESTRICT,
    value       numeric(14,2) NOT NULL,

    account_1   bigint        REFERENCES accounts(id) ON DELETE RESTRICT,
    value_1     numeric(14,2),

    account_2   bigint        REFERENCES accounts(id) ON DELETE RESTRICT,
    value_2     numeric(14,2),

    account_3   bigint        REFERENCES accounts(id) ON DELETE RESTRICT,
    value_3     numeric(14,2),

    sum         numeric(14,2) GENERATED ALWAYS AS (
        value + COALESCE(value_1, 0) + COALESCE(value_2, 0) + COALESCE(value_3, 0)
    ) STORED,

    notes       text,

    CONSTRAINT chk_account_1_pair CHECK ((account_1 IS NULL) = (value_1 IS NULL)),
    CONSTRAINT chk_account_2_pair CHECK ((account_2 IS NULL) = (value_2 IS NULL)),
    CONSTRAINT chk_account_3_pair CHECK ((account_3 IS NULL) = (value_3 IS NULL)),
    CONSTRAINT chk_account_seq_2  CHECK (account_2 IS NULL OR account_1 IS NOT NULL),
    CONSTRAINT chk_account_seq_3  CHECK (account_3 IS NULL OR account_2 IS NOT NULL)
);

COMMENT ON TABLE  operations              IS 'Журнал операций (учёт личных финансов)';
COMMENT ON COLUMN operations.id           IS 'Идентификатор операции';
COMMENT ON COLUMN operations.date         IS 'Дата операции';
COMMENT ON COLUMN operations.category_id  IS 'Ссылка на справочник категорий';
COMMENT ON COLUMN operations.details_id   IS 'Ссылка на справочник детализаций';
COMMENT ON COLUMN operations.account      IS 'Основной счёт операции (обязательный)';
COMMENT ON COLUMN operations.value        IS 'Сумма по основному счёту, руб. (2 знака)';
COMMENT ON COLUMN operations.account_1    IS 'Дополнительный счёт №1 (опционально)';
COMMENT ON COLUMN operations.value_1      IS 'Сумма по доп. счёту №1 (опционально)';
COMMENT ON COLUMN operations.account_2    IS 'Дополнительный счёт №2 (опционально)';
COMMENT ON COLUMN operations.value_2      IS 'Сумма по доп. счёту №2 (опционально)';
COMMENT ON COLUMN operations.account_3    IS 'Дополнительный счёт №3 (опционально)';
COMMENT ON COLUMN operations.value_3      IS 'Сумма по доп. счёту №3 (опционально)';
COMMENT ON COLUMN operations.sum          IS 'Итог = value + value_1 + value_2 + value_3 (авто)';
COMMENT ON COLUMN operations.notes        IS 'Примечание (опционально)';

-- ===== Индексы =====
CREATE INDEX idx_operations_date        ON operations(date);
CREATE INDEX idx_operations_category_id ON operations(category_id);
CREATE INDEX idx_operations_details_id  ON operations(details_id);
CREATE INDEX idx_operations_account     ON operations(account);
CREATE INDEX idx_operations_account_1   ON operations(account_1);
CREATE INDEX idx_operations_account_2   ON operations(account_2);
CREATE INDEX idx_operations_account_3   ON operations(account_3);

-- ===== View: журнал с наименованиями =====
CREATE VIEW v_operations AS
SELECT
    o.id,
    o.date,
    c.name  AS category,
    d.name  AS details,
    a.name  AS account,   o.value,
    a1.name AS account_1, o.value_1,
    a2.name AS account_2, o.value_2,
    a3.name AS account_3, o.value_3,
    o.sum,
    o.notes
FROM operations o
JOIN      category c  ON c.id  = o.category_id
JOIN      details  d  ON d.id  = o.details_id
JOIN      accounts a  ON a.id  = o.account
LEFT JOIN accounts a1 ON a1.id = o.account_1
LEFT JOIN accounts a2 ON a2.id = o.account_2
LEFT JOIN accounts a3 ON a3.id = o.account_3;

COMMENT ON VIEW v_operations IS 'Журнал операций с наименованиями счетов';

-- ===== View: остатки по счетам «на сейчас» =====
CREATE VIEW v_account_balances AS
WITH movements AS (
    SELECT account   AS account_id, value   AS amount FROM operations
    UNION ALL
    SELECT account_1 AS account_id, value_1 AS amount FROM operations WHERE account_1 IS NOT NULL
    UNION ALL
    SELECT account_2 AS account_id, value_2 AS amount FROM operations WHERE account_2 IS NOT NULL
    UNION ALL
    SELECT account_3 AS account_id, value_3 AS amount FROM operations WHERE account_3 IS NOT NULL
)
SELECT
    a.id   AS account_id,
    a.name AS account,
    COALESCE(SUM(m.amount), 0)::numeric(14,2) AS balance,
    COUNT(m.amount)                            AS operations_count
FROM accounts a
LEFT JOIN movements m ON m.account_id = a.id
GROUP BY a.id, a.name
ORDER BY a.name;

COMMENT ON VIEW v_account_balances IS 'Остатки по счетам «на сейчас» по всем операциям';

-- ===== View: доходы/расходы по месяцам и категориям =====
CREATE VIEW v_monthly_by_category AS
SELECT
    date_trunc('month', o.date)::date                                       AS month,
    c.id                                                                    AS category_id,
    c.name                                                                  AS category,
    COALESCE(SUM(CASE WHEN o.sum > 0 THEN o.sum END), 0)::numeric(14,2)     AS income,
    COALESCE(SUM(CASE WHEN o.sum < 0 THEN o.sum END), 0)::numeric(14,2)     AS expense,
    SUM(o.sum)::numeric(14,2)                                               AS net,
    COUNT(*)                                                                AS operations_count
FROM operations o
JOIN category c ON c.id = o.category_id
GROUP BY date_trunc('month', o.date), c.id, c.name
ORDER BY month DESC, category;

COMMENT ON VIEW v_monthly_by_category IS
    'Доходы/расходы/нетто по месяцам в разрезе категорий. Внутренние переводы между своими счетами дают net=0 и не искажают доход/расход.';

-- ===== Тестовые данные =====
INSERT INTO category (name) VALUES
    ('Приход'),('Авто'),('Банк'),('Здоровье'),('Кредит'),('Малинки'),('Наташа'),
    ('НЕКСТБИ'),('Обед'),('Помощь'),('Прочее'),('Раменки'),('Связь'),
    ('Супермаркет'),('Тара+Лир+Ж'),('Транспорт');

INSERT INTO details (name) VALUES
    ('2КОМ'),('8-е марта'),('Аптека'),('Бассейн'),('Бензин'),('Вакцинация'),
    ('Гараж'),('Дом'),('ДР'),('ЗП'),('Инструмент'),('ИнтэлВэй'),('КАСКО'),
    ('Кафе и Ресторан'),('Квартплата'),('Клиника'),('Клуб'),('Книги'),('Корм'),
    ('Коррекция'),('Красота'),('Крашкина И.И.'),('Кэшбэк'),('Малинки'),('Маше'),
    ('МГТС, Раменки'),('Мойка'),('Мороженое'),('МТС'),('МЭС'),('Налоги'),('Обед'),
    ('Обслуживание карты'),('Одежда'),('Операция'),('Оповещение'),('ОСАГО'),
    ('Платная дорога'),('Погашение'),('Приют'),('Проценты'),('Прочее'),
    ('Радио Вера'),('Ремонт'),('Риша'),('РПЦ'),('Сервис'),('СНТ'),('Страховка'),
    ('ТО'),('Фонд'),('Хозяйство'),('Цветы'),('Штраф'),('Яндекс+');

INSERT INTO accounts (name) VALUES
    ('Альфа'),
    ('Альфа вклад'),
    ('Альфа накопит'),
    ('ВТБ вклад'),
    ('ВТБ Мастер'),
    ('ВТБ Мир'),
    ('ВТБ накопит'),
    ('Наличные'),
    ('Сбер'),
    ('ТБ Black'),
    ('ТБ вклад'),
    ('ТБ кред'),
    ('ТБ накопит');

COMMIT;
