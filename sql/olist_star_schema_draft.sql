-- Olist analytical warehouse: draft MySQL schema
CREATE TABLE dim_date (
 date_key INT PRIMARY KEY, full_date DATE NOT NULL UNIQUE, calendar_year SMALLINT NOT NULL,
 quarter_number TINYINT, month_number TINYINT, day_of_month TINYINT, day_of_week TINYINT, is_weekend BOOLEAN
);
CREATE TABLE dim_geography (
 geography_key INT PRIMARY KEY, zip_code_prefix CHAR(5) NOT NULL UNIQUE,
 city VARCHAR(120), state_code CHAR(2), latitude DECIMAL(10,7), longitude DECIMAL(10,7),
 n_points INT, is_wide_spread BOOLEAN
);
CREATE TABLE dim_customer (
 customer_key INT PRIMARY KEY, customer_unique_id CHAR(32) NOT NULL UNIQUE
);
CREATE TABLE dim_seller (
 seller_key INT PRIMARY KEY, seller_id CHAR(32) NOT NULL UNIQUE,
 seller_zip_code_prefix CHAR(5), seller_city VARCHAR(120), seller_state CHAR(2)
);
CREATE TABLE dim_product (
 product_key INT PRIMARY KEY, product_id CHAR(32) NOT NULL UNIQUE,
 category_portuguese VARCHAR(120), category_english VARCHAR(120),
 name_length INT, description_length INT, photos_qty INT,
 weight_g DECIMAL(12,3), length_cm DECIMAL(10,2), height_cm DECIMAL(10,2), width_cm DECIMAL(10,2),
 has_missing_listing BOOLEAN, has_suspect_measurements BOOLEAN
);
CREATE TABLE dim_marketing_channel (
 channel_key INT PRIMARY KEY, origin VARCHAR(80), landing_page_id CHAR(32)
);
CREATE TABLE dim_lead_profile (
 profile_key INT PRIMARY KEY, business_segment VARCHAR(100), lead_type VARCHAR(80),
 lead_behaviour_profile VARCHAR(80), business_type VARCHAR(80),
 has_company BOOLEAN, has_gtin BOOLEAN, average_stock VARCHAR(80)
);
CREATE TABLE fact_orders (
 order_key BIGINT PRIMARY KEY, order_id CHAR(32) NOT NULL UNIQUE, customer_id CHAR(32),
 customer_key INT NOT NULL, customer_geography_key INT,
 purchase_date_key INT NOT NULL, approved_date_key INT, carrier_date_key INT,
 delivered_date_key INT, estimated_date_key INT,
 order_status VARCHAR(30), purchase_timestamp DATETIME, approved_timestamp DATETIME,
 carrier_timestamp DATETIME, delivered_timestamp DATETIME, estimated_timestamp DATETIME,
 customer_city_at_purchase VARCHAR(120), customer_state_at_purchase CHAR(2), customer_zip_at_purchase CHAR(5),
 item_count INT, merchandise_value DECIMAL(14,2), freight_value DECIMAL(14,2), payment_value DECIMAL(14,2),
 delivery_days DECIMAL(12,4), delay_days INT, is_late BOOLEAN, has_temporal_anomaly BOOLEAN,
 FOREIGN KEY (customer_key) REFERENCES dim_customer(customer_key),
 FOREIGN KEY (customer_geography_key) REFERENCES dim_geography(geography_key),
 FOREIGN KEY (purchase_date_key) REFERENCES dim_date(date_key),
 FOREIGN KEY (approved_date_key) REFERENCES dim_date(date_key),
 FOREIGN KEY (carrier_date_key) REFERENCES dim_date(date_key),
 FOREIGN KEY (delivered_date_key) REFERENCES dim_date(date_key),
 FOREIGN KEY (estimated_date_key) REFERENCES dim_date(date_key)
);
CREATE TABLE fact_order_items (
 item_key BIGINT PRIMARY KEY, order_id CHAR(32) NOT NULL, order_item_id INT NOT NULL,
 customer_key INT NOT NULL, seller_key INT NOT NULL, product_key INT NOT NULL,
 purchase_date_key INT NOT NULL, shipping_limit_date_key INT,
 customer_geography_key INT, seller_geography_key INT,
 shipping_limit_timestamp DATETIME, price DECIMAL(14,2), freight_value DECIMAL(14,2), distance_km DECIMAL(12,3),
 UNIQUE (order_id, order_item_id),
 FOREIGN KEY (customer_key) REFERENCES dim_customer(customer_key),
 FOREIGN KEY (seller_key) REFERENCES dim_seller(seller_key),
 FOREIGN KEY (product_key) REFERENCES dim_product(product_key),
 FOREIGN KEY (purchase_date_key) REFERENCES dim_date(date_key),
 FOREIGN KEY (shipping_limit_date_key) REFERENCES dim_date(date_key),
 FOREIGN KEY (customer_geography_key) REFERENCES dim_geography(geography_key),
 FOREIGN KEY (seller_geography_key) REFERENCES dim_geography(geography_key)
);
CREATE TABLE fact_payments (
 payment_key BIGINT PRIMARY KEY, order_id CHAR(32) NOT NULL, payment_sequential INT NOT NULL,
 customer_key INT NOT NULL, purchase_date_key INT NOT NULL, customer_geography_key INT,
 payment_type VARCHAR(30), payment_installments INT, payment_value DECIMAL(14,2),
 UNIQUE (order_id, payment_sequential),
 FOREIGN KEY (customer_key) REFERENCES dim_customer(customer_key),
 FOREIGN KEY (purchase_date_key) REFERENCES dim_date(date_key),
 FOREIGN KEY (customer_geography_key) REFERENCES dim_geography(geography_key)
);
CREATE TABLE fact_reviews (
 review_key BIGINT PRIMARY KEY, review_id CHAR(32) NOT NULL, order_id CHAR(32) NOT NULL,
 customer_key INT NOT NULL, purchase_date_key INT NOT NULL,
 creation_date_key INT, answer_date_key INT, customer_geography_key INT,
 review_score TINYINT, comment_title TEXT, comment_message TEXT,
 creation_timestamp DATETIME, answer_timestamp DATETIME, has_text BOOLEAN,
 UNIQUE (review_id, order_id),
 FOREIGN KEY (customer_key) REFERENCES dim_customer(customer_key),
 FOREIGN KEY (purchase_date_key) REFERENCES dim_date(date_key),
 FOREIGN KEY (creation_date_key) REFERENCES dim_date(date_key),
 FOREIGN KEY (answer_date_key) REFERENCES dim_date(date_key),
 FOREIGN KEY (customer_geography_key) REFERENCES dim_geography(geography_key)
);
CREATE TABLE fact_seller_funnel (
 funnel_key BIGINT PRIMARY KEY, mql_id CHAR(32) NOT NULL UNIQUE,
 channel_key INT NOT NULL, profile_key INT, seller_key INT,
 first_contact_date_key INT NOT NULL, won_date_key INT,
 sdr_id CHAR(32), sr_id CHAR(32), first_contact_timestamp DATETIME, won_timestamp DATETIME,
 is_converted BOOLEAN, days_to_convert DECIMAL(12,4), has_temporal_anomaly BOOLEAN,
 declared_product_catalog_size DECIMAL(14,2), declared_monthly_revenue DECIMAL(18,2),
 FOREIGN KEY (channel_key) REFERENCES dim_marketing_channel(channel_key),
 FOREIGN KEY (profile_key) REFERENCES dim_lead_profile(profile_key),
 FOREIGN KEY (seller_key) REFERENCES dim_seller(seller_key),
 FOREIGN KEY (first_contact_date_key) REFERENCES dim_date(date_key),
 FOREIGN KEY (won_date_key) REFERENCES dim_date(date_key)
);
CREATE TABLE ref_state_year_socioeconomic (
 state_code CHAR(2) NOT NULL, calendar_year SMALLINT NOT NULL,
 population BIGINT, gdp_per_capita DECIMAL(18,2), income_per_capita DECIMAL(18,2), hdi DECIMAL(6,4),
 source_url TEXT, source_reference_year SMALLINT, PRIMARY KEY (state_code, calendar_year)
);
CREATE TABLE ref_holidays (
 holiday_key INT PRIMARY KEY, date_key INT NOT NULL, jurisdiction_code VARCHAR(30) NOT NULL,
 jurisdiction_level VARCHAR(20) NOT NULL, holiday_name VARCHAR(255) NOT NULL, is_national BOOLEAN,
 FOREIGN KEY (date_key) REFERENCES dim_date(date_key)
);
