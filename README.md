# EduMVP — O'quv jarayonini boshqarish tizimi

Ushbu loyiha o'quv jarayonini tashkil etish axborot tizimi uchun minimal ishlaydigan MVP hisoblanadi.

## Ichidagi modullar
- Login va rolga asoslangan kirish
- Talaba paneli: baholar, davomat, jadval
- O'qituvchi paneli: o'z darslari, baho va davomat kiritish
- Admin paneli: foydalanuvchilar, qisqa hisobot, talaba qo'shish
- SQLite bazasi va seed ma'lumotlar

## Texnologiyalar
- Python 3.10+
- Flask
- Flask-SQLAlchemy
- Flask-Login
- SQLite

## Ishga tushirish
```bash
python -m venv venv
# Windows
venv\Scripts\activate
# Linux/macOS
source venv/bin/activate

pip install -r requirements.txt
python app.py
```

Brauzerda oching:
```text
http://127.0.0.1:5000
```

## Demo loginlar
- Admin: `admin` / `admin123`
- O'qituvchi: `teacher1` / `teacher123`
- Talaba: `student1` / `student123`

## MVP talablari bilan mosligi
Bu MVP quyidagi talablarni amalda ko'rsatadi:
- ko'p foydalanuvchili rejim
- rollar va ruxsatlar
- modulli tuzilma
- masofaviy kirish uchun veb interfeys
- baho, davomat, jadval va hisobotlar
- ma'lumotlar bazasi bilan ishlash

## Keyingi rivojlantirish
- REST API qo'shish
- PostgreSQL ga o'tkazish
- JWT yoki 2FA qo'shish
- O'quv reja, kafedra, fakultet, moliya, kutubxona modullarini qo'shish
- Excel/PDF hisobot eksporti
