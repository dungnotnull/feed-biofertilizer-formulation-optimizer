ملف تنفيذي سريع — كيفية البدء

متطلبات
- Python 3.9+
- مكتبات: pandas, pyarrow, torch
  تثبيت سريع: pip install pandas pyarrow torch

الخطوات
1. ضع CSVهات الخام في data/raw/ (انظر docs/dataschema.md)
2. تشغيل ETL: python src/etl/example_etl.py
3. تشغيل التدريب: python src/model/train_from_scratch.py

ملاحظات
- هذا بدء سريع: عدِّل feature_cols و target_col في سكريبت التدريب حسب بياناتك الحقيقية.
- استخدم GPU عبر بيئة تحتوي على CUDA لكي يسرع التدريب.
- اتبع سياسة أنونيمزة وحماية البيانات قبل جمع أي سجلات تحتوي معلومات شخصية.
