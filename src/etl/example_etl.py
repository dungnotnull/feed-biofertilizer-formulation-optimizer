# مثال ETL بسيط لتحضير بيانات الإنتاج الحيواني
# يعتمد على: pandas, pyarrow

import pandas as pd
from pathlib import Path
import json

DATA_DIR = Path("data/raw")
OUT_DIR = Path("data/processed")
OUT_DIR.mkdir(parents=True, exist_ok=True)

# تحميل ملفات CSV خام (افتراضي)
animals = pd.read_csv(DATA_DIR / "animals.csv", parse_dates=["birth_date"]) 
prod = pd.read_csv(DATA_DIR / "production_records.csv", parse_dates=["date"]) 
feed = pd.read_csv(DATA_DIR / "feed_records.csv", parse_dates=["date"]) 
health = pd.read_csv(DATA_DIR / "health_records.csv", parse_dates=["date"])

# مثال: تصحيح طوابع زمنية وتوحيد
prod['date'] = pd.to_datetime(prod['date']).dt.tz_localize(None)

# إزالة قيم شاذة بسيطة
prod = prod[(prod['milk_kg'].isna()) | (prod['milk_kg'] >= 0)]
prod = prod[(prod['weight_kg'].isna()) | (prod['weight_kg'] > 0)]

# ملء القيم المفقودة: استراتيجية مبسطة
prod['feed_intake_kg'] = prod['feed_intake_kg'].fillna(prod['feed_intake_kg'].median())

# أنونيمزة: إزالة أعمدة حساسة
if 'farmer_name' in animals.columns:
    animals = animals.drop(columns=['farmer_name'])

# استخراج ميزات زمنية
prod['day_of_year'] = prod['date'].dt.dayofyear
prod['week_of_year'] = prod['date'].dt.isocalendar().week

# ربط جداول
df = prod.merge(animals, on='animal_id', how='left')

# حفظ بصيغة Parquet مضغوطة
df.to_parquet(OUT_DIR / 'train_data.parquet', index=False)

# تقسيم بيانات زمنية إلى train/val/test حسب التاريخ
cut1 = '2024-01-01'
cut2 = '2024-07-01'

train = df[df['date'] < cut1]
val = df[(df['date'] >= cut1) & (df['date'] < cut2)]
test = df[df['date'] >= cut2]

train.to_parquet(OUT_DIR / 'train.parquet', index=False)
val.to_parquet(OUT_DIR / 'val.parquet', index=False)
test.to_parquet(OUT_DIR / 'test.parquet', index=False)

print('ETL completed: written to', OUT_DIR)
