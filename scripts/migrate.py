import os
import numpy as np
import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine, text
from urllib.parse import quote_plus

load_dotenv()
user = os.getenv('DB_USER')
password = quote_plus(os.getenv('DB_PASSWORD'))
host = os.getenv('DB_HOST')
port = os.getenv('DB_PORT')
db = os.getenv('DB_NAME')

server = create_engine('mysql+pymysql://' + user + ':' + password + '@' + host + ':' + port)
with server.connect() as conn:
    conn.execute(text('DROP DATABASE IF EXISTS ' + db))
    conn.execute(text('CREATE DATABASE ' + db))

engine = create_engine('mysql+pymysql://' + user + ':' + password + '@' + host + ':' + port + '/' + db)
schema = open('../sql/schema.sql', encoding='utf-8').read()
with engine.begin() as conn:
    for command in schema.split(';'):
        if command.strip():
            conn.execute(text(command))


def save(df, name):
    df.to_sql(name, engine, if_exists='append', index=False, chunksize=2000)
    print(name, len(df))


def date_key(col):
    return pd.to_numeric(col.dt.strftime('%Y%m%d')).astype('Int64')


customers = pd.read_csv('../data/raw/olist/olist_customers_dataset.csv', dtype={'customer_zip_code_prefix': str})
sellers = pd.read_csv('../data/raw/olist/olist_sellers_dataset.csv', dtype={'seller_zip_code_prefix': str})
orders = pd.read_csv('../data/raw/olist/olist_orders_dataset.csv')
items = pd.read_csv('../data/raw/olist/olist_order_items_dataset.csv')
payments = pd.read_csv('../data/raw/olist/olist_order_payments_dataset.csv')
reviews = pd.read_csv('../data/raw/olist/olist_order_reviews_dataset.csv')
leads = pd.read_csv('../data/raw/marketing-funnel/olist_marketing_qualified_leads_dataset.csv')
deals = pd.read_csv('../data/raw/marketing-funnel/olist_closed_deals_dataset.csv')
products = pd.read_csv('../data/clean/products_clean.csv')
geo = pd.read_csv('../data/external/geolocation_clean.csv', dtype={'zip_code_prefix': str})
hol = pd.read_csv('../data/external/brazil_holidays_2016_2018.csv')

orders['purchase_ts'] = pd.to_datetime(orders['order_purchase_timestamp'])
orders['approved_ts'] = pd.to_datetime(orders['order_approved_at'])
orders['carrier_ts'] = pd.to_datetime(orders['order_delivered_carrier_date'])
orders['delivered_ts'] = pd.to_datetime(orders['order_delivered_customer_date'])
orders['estimated_ts'] = pd.to_datetime(orders['order_estimated_delivery_date'])
items['shipping_limit_ts'] = pd.to_datetime(items['shipping_limit_date'])
reviews['creation_ts'] = pd.to_datetime(reviews['review_creation_date'])
reviews['answer_ts'] = pd.to_datetime(reviews['review_answer_timestamp'])
leads['first_contact_date'] = pd.to_datetime(leads['first_contact_date'])
deals['won_date'] = pd.to_datetime(deals['won_date'])
hol['date'] = pd.to_datetime(hol['date'])


states = pd.DataFrame([
    ['AC', 'Acre', 'North'], ['AL', 'Alagoas', 'Northeast'], ['AP', 'Amapa', 'North'],
    ['AM', 'Amazonas', 'North'], ['BA', 'Bahia', 'Northeast'], ['CE', 'Ceara', 'Northeast'],
    ['DF', 'Distrito Federal', 'Central-West'], ['ES', 'Espirito Santo', 'Southeast'],
    ['GO', 'Goias', 'Central-West'], ['MA', 'Maranhao', 'Northeast'],
    ['MT', 'Mato Grosso', 'Central-West'], ['MS', 'Mato Grosso do Sul', 'Central-West'],
    ['MG', 'Minas Gerais', 'Southeast'], ['PA', 'Para', 'North'], ['PB', 'Paraiba', 'Northeast'],
    ['PR', 'Parana', 'South'], ['PE', 'Pernambuco', 'Northeast'], ['PI', 'Piaui', 'Northeast'],
    ['RJ', 'Rio de Janeiro', 'Southeast'], ['RN', 'Rio Grande do Norte', 'Northeast'],
    ['RS', 'Rio Grande do Sul', 'South'], ['RO', 'Rondonia', 'North'], ['RR', 'Roraima', 'North'],
    ['SC', 'Santa Catarina', 'South'], ['SP', 'Sao Paulo', 'Southeast'],
    ['SE', 'Sergipe', 'Northeast'], ['TO', 'Tocantins', 'North'],
], columns=['state_code', 'state_name', 'region'])
save(states, 'dim_state')


dates = pd.DataFrame({'full_date': pd.date_range('2016-01-01', '2020-12-31')})
dates['date_key'] = date_key(dates['full_date'])
dates['year'] = dates['full_date'].dt.year
dates['quarter'] = dates['full_date'].dt.quarter
dates['month'] = dates['full_date'].dt.month
dates['month_name'] = dates['full_date'].dt.month_name()
dates['year_month'] = dates['full_date'].dt.strftime('%Y-%m')
dates['day_of_month'] = dates['full_date'].dt.day
dates['day_of_week'] = dates['full_date'].dt.day_of_week + 1
dates['day_name'] = dates['full_date'].dt.day_name()
dates['is_weekend'] = dates['day_of_week'] >= 6
national = hol[hol['is_national'] == True].drop_duplicates('date')
national = national[['date', 'holiday_name']].rename(columns={'date': 'full_date'})
dates = dates.merge(national, on='full_date', how='left')
dates['is_national_holiday'] = dates['holiday_name'].notna()
save(dates, 'dim_date')


geo['geography_key'] = range(1, len(geo) + 1)
save(geo, 'dim_geography')
zip_key = dict(zip(geo['zip_code_prefix'], geo['geography_key']))


people = customers[['customer_unique_id']].drop_duplicates()
people['customer_key'] = range(1, len(people) + 1)
save(people, 'dim_customer')
person_key = dict(zip(people['customer_unique_id'], people['customer_key']))


sellers['seller_key'] = range(1, len(sellers) + 1)
sellers['geography_key'] = sellers['seller_zip_code_prefix'].map(zip_key).astype('Int64')
save(sellers[['seller_key', 'seller_id', 'geography_key']], 'dim_seller')
seller_key = dict(zip(sellers['seller_id'], sellers['seller_key']))


products['product_key'] = range(1, len(products) + 1)
products = products.rename(columns={
    'product_category_name_translated': 'category_english',
    'product_category_name': 'category_portuguese',
    'product_name_length': 'name_length',
    'product_description_length': 'description_length',
    'product_photos_qty': 'photos_qty',
    'product_weight_g': 'weight_g',
    'product_length_cm': 'length_cm',
    'product_height_cm': 'height_cm',
    'product_width_cm': 'width_cm',
})
save(products, 'dim_product')
product_key = dict(zip(products['product_id'], products['product_key']))


orders = orders.merge(customers, on='customer_id', how='left')
item_totals = items.groupby('order_id').agg(item_count=('order_item_id', 'count'),
                                            merchandise_value=('price', 'sum'),
                                            freight_value=('freight_value', 'sum'))
pay_totals = payments.groupby('order_id').agg(payment_value=('payment_value', 'sum'))
orders = orders.merge(item_totals, on='order_id', how='left')
orders = orders.merge(pay_totals, on='order_id', how='left')

orders['order_key'] = range(1, len(orders) + 1)
orders['customer_key'] = orders['customer_unique_id'].map(person_key)
orders['geography_key'] = orders['customer_zip_code_prefix'].map(zip_key).astype('Int64')
orders['purchase_date_key'] = date_key(orders['purchase_ts'])
orders['delivered_date_key'] = date_key(orders['delivered_ts'])
orders['estimated_date_key'] = date_key(orders['estimated_ts'])
orders['approval_hours'] = ((orders['approved_ts'] - orders['purchase_ts']).dt.total_seconds() / 3600).round(2)
orders['delivery_days'] = ((orders['delivered_ts'] - orders['purchase_ts']).dt.total_seconds() / 86400).round(2)
orders['delay_days'] = (orders['delivered_ts'].dt.normalize() - orders['estimated_ts']).dt.days.astype('Int64')
orders['is_late'] = orders['delay_days'] > 0
orders['has_temporal_anomaly'] = ((orders['approved_ts'] < orders['purchase_ts'])
                                  | (orders['carrier_ts'] < orders['approved_ts'])
                                  | (orders['delivered_ts'] < orders['carrier_ts'])
                                  | (orders['carrier_ts'] < orders['purchase_ts'])
                                  | (orders['delivered_ts'] < orders['purchase_ts']))
save(orders[['order_key', 'order_id', 'customer_key', 'geography_key', 'purchase_date_key',
             'delivered_date_key', 'estimated_date_key', 'order_status', 'purchase_ts',
             'approved_ts', 'carrier_ts', 'delivered_ts', 'estimated_ts', 'item_count',
             'merchandise_value', 'freight_value', 'payment_value', 'approval_hours',
             'delivery_days', 'delay_days', 'is_late', 'has_temporal_anomaly']], 'fact_orders')
order_key = dict(zip(orders['order_id'], orders['order_key']))
order_zip = dict(zip(orders['order_id'], orders['customer_zip_code_prefix']))
seller_zip = dict(zip(sellers['seller_id'], sellers['seller_zip_code_prefix']))


lat = dict(zip(geo['zip_code_prefix'], geo['lat']))
lng = dict(zip(geo['zip_code_prefix'], geo['lng']))
lat1 = np.radians(items['order_id'].map(order_zip).map(lat))
lng1 = np.radians(items['order_id'].map(order_zip).map(lng))
lat2 = np.radians(items['seller_id'].map(seller_zip).map(lat))
lng2 = np.radians(items['seller_id'].map(seller_zip).map(lng))
a = np.sin((lat2 - lat1) / 2) ** 2 + np.cos(lat1) * np.cos(lat2) * np.sin((lng2 - lng1) / 2) ** 2

items['item_key'] = range(1, len(items) + 1)
items['order_key'] = items['order_id'].map(order_key)
items['product_key'] = items['product_id'].map(product_key)
items['seller_key'] = items['seller_id'].map(seller_key)
items['shipping_limit_date_key'] = date_key(items['shipping_limit_ts'])
items['distance_km'] = (2 * 6371 * np.arcsin(np.sqrt(a))).round(2)
save(items[['item_key', 'order_key', 'order_item_id', 'product_key', 'seller_key',
            'shipping_limit_date_key', 'shipping_limit_ts', 'price', 'freight_value',
            'distance_km']], 'fact_order_items')


payments['payment_key'] = range(1, len(payments) + 1)
payments['order_key'] = payments['order_id'].map(order_key)
payments['is_voucher'] = payments['payment_type'] == 'voucher'
save(payments.drop(columns='order_id'), 'fact_payments')


reviews['review_key'] = range(1, len(reviews) + 1)
reviews['order_key'] = reviews['order_id'].map(order_key)
reviews['creation_date_key'] = date_key(reviews['creation_ts'])
reviews['response_hours'] = ((reviews['answer_ts'] - reviews['creation_ts']).dt.total_seconds() / 3600).round(2)
reviews['has_comment'] = reviews['review_comment_message'].notna()
reviews['comment_title'] = reviews['review_comment_title']
reviews['comment_message'] = reviews['review_comment_message']
save(reviews[['review_key', 'review_id', 'order_key', 'creation_date_key', 'review_score',
              'comment_title', 'comment_message', 'creation_ts', 'answer_ts', 'response_hours', 'has_comment']], 'fact_reviews')


funnel = leads.merge(deals, on='mql_id', how='left')
funnel['funnel_key'] = range(1, len(funnel) + 1)
funnel['first_contact_date_key'] = date_key(funnel['first_contact_date'])
funnel['won_date_key'] = date_key(funnel['won_date'])
funnel['seller_key'] = funnel['seller_id'].map(seller_key).astype('Int64')
funnel['is_converted'] = funnel['won_date'].notna()
funnel['days_to_convert'] = (funnel['won_date'] - funnel['first_contact_date']).dt.days.astype('Int64')
funnel['has_temporal_anomaly'] = funnel['won_date'] < funnel['first_contact_date']
save(funnel[['funnel_key', 'mql_id', 'first_contact_date_key', 'won_date_key', 'seller_key',
             'origin', 'landing_page_id', 'business_segment', 'lead_type',
             'lead_behaviour_profile', 'business_type', 'has_company', 'has_gtin', 'sdr_id',
             'sr_id', 'is_converted', 'days_to_convert', 'declared_monthly_revenue',
             'declared_product_catalog_size', 'has_temporal_anomaly']], 'fact_seller_funnel')


hol['holiday_key'] = range(1, len(hol) + 1)
hol['date_key'] = date_key(hol['date'])
save(hol[['holiday_key', 'date_key', 'jurisdiction', 'state_code', 'holiday_name', 'is_national']], 'ref_holidays')

print('done')
