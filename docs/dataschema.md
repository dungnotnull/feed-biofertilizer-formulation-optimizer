مخطط بيانات مقترح للنموذج (Schemas)

1) animals.csv
- animal_id (str) -- معرف فريد
- species (str) -- نوع (بقرة، دجاج، خنزير...)
- breed (str)
- birth_date (date)
- sex (str)
- farm_id (str)

2) production_records.csv
- record_id (str)
- animal_id (str) -> animals.animal_id
- date (date)
- milk_kg (float) -- للحيوانات الحلوب
- weight_kg (float)
- eggs_count (int)
- feed_intake_kg (float)
- remarks (str)

3) feed_records.csv
- feed_id (str)
- batch_id (str)
- date (date)
- ingredient_list (json) -- [{name, pct, protein, energy}]
- cost_per_kg (float)

4) health_records.csv
- visit_id (str)
- animal_id (str)
- date (date)
- diagnosis (str)
- treatments (json)
- vaccination (json)

5) env_readings.csv (محطات)
- reading_id (str)
- farm_id (str)
- timestamp (datetime)
- temperature_c (float)
- humidity_pct (float)
- ammonia_ppm (float)

6) media (صور/فيديو)
- media_id (str)
- animal_id (str) optional
- date (date)
- path (str)
- type (image/video)
- label (optional)

ملاحظات
- توحيد تنسيق التواريخ (ISO 8601)
- استخدم Parquet لسرعة القراءة والضغط
- أنونيمزة: حذف أسماء المزارعين واستبدال farm_id برمز مشفَّر
