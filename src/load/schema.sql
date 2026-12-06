CREATE TABLE dim_month (
    month TEXT PRIMARY KEY NOT NULL,
    year INTEGER NOT NULL CHECK (year BETWEEN 2019 AND 2100)
);
CREATE TABLE dim_market (
    market_id INTEGER PRIMARY KEY,
    market TEXT NOT NULL,
    governorate TEXT NOT NULL,
    district TEXT
);
CREATE TABLE dim_product (
    commodity_id INTEGER NOT NULL,
    unit TEXT NOT NULL,
    commodity TEXT NOT NULL,
    category TEXT,
    PRIMARY KEY (commodity_id, unit)
);
CREATE TABLE fact_price (
    month TEXT NOT NULL REFERENCES dim_month(month),
    market_id INTEGER NOT NULL REFERENCES dim_market(market_id),
    commodity_id INTEGER NOT NULL,
    unit TEXT NOT NULL,
    price_lbp REAL NOT NULL CHECK (price_lbp > 0),
    PRIMARY KEY (month, market_id, commodity_id, unit),
    FOREIGN KEY (commodity_id, unit) REFERENCES dim_product(commodity_id, unit)
);
CREATE TABLE national_annual (
    country TEXT NOT NULL CHECK (country = 'LBN'),
    year INTEGER NOT NULL,
    inflation_pct REAL,
    official_lbp_per_usd REAL CHECK (official_lbp_per_usd > 0),
    PRIMARY KEY (country, year)
);
CREATE TABLE annual_series (
    governorate TEXT NOT NULL,
    market_id INTEGER NOT NULL REFERENCES dim_market(market_id),
    commodity_id INTEGER NOT NULL,
    commodity TEXT NOT NULL,
    unit TEXT NOT NULL,
    year INTEGER NOT NULL,
    annual_price REAL NOT NULL CHECK (annual_price > 0),
    months INTEGER NOT NULL CHECK (months = 12),
    price_index REAL NOT NULL CHECK (price_index > 0),
    PRIMARY KEY (market_id, commodity_id, unit, year),
    FOREIGN KEY (commodity_id, unit) REFERENCES dim_product(commodity_id, unit)
);
CREATE TABLE annual_staple (
    governorate TEXT NOT NULL,
    commodity TEXT NOT NULL,
    year INTEGER NOT NULL,
    price_index REAL NOT NULL,
    markets INTEGER NOT NULL CHECK (markets > 0),
    PRIMARY KEY (governorate, commodity, year)
);
CREATE TABLE annual_governorate (
    governorate TEXT NOT NULL,
    year INTEGER NOT NULL,
    price_index REAL NOT NULL,
    since_2019_pct REAL NOT NULL,
    annual_change_pct REAL,
    PRIMARY KEY (governorate, year)
);
CREATE VIEW annual_comparison AS
SELECT g.*, n.inflation_pct, n.official_lbp_per_usd
FROM annual_governorate g
LEFT JOIN national_annual n ON n.country = 'LBN' AND n.year = g.year;
