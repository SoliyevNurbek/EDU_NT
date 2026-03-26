# 🎓 EduMVP — Academic Management Platform

🚀 **EduMVP** — bu zamonaviy o‘quv muassasalari uchun yaratilgan **Academic Portal (MVP)** bo‘lib, talaba, o‘qituvchi va dars jadvalini boshqarishni soddalashtiradi.

---

## ✨ Features

* 👨‍🎓 Talabalarni boshqarish (qo‘shish, tahrirlash)
* 👨‍🏫 O‘qituvchilar va foydalanuvchilar tizimi
* 📅 Dars jadvalini yaratish va boshqarish
* 📊 Hisobotlar (reports)
* 🔐 Admin panel (dashboard)
* ⚡ Tezkor va responsiv UI
* 🎨 Premium dizayn (modern admin UI)

---

## 🧠 Tech Stack

**Backend:**

* Python (Flask)
* SQLite / PostgreSQL

**Frontend:**

* HTML5, CSS3
* JavaScript

**Dev Tools:**

* Git & GitHub
* Virtual Environment (venv)

---

## 📂 Project Structure

```bash
EduMVP/
│
├── app.py
├── run.py
├── config.py
├── requirements.txt
│
├── core/
├── routes/
│
├── templates/
│   ├── base.html
│   ├── index.html
│
├── static/
│   ├── css/
│   ├── js/
│   ├── uploads/
│
└── venv/
```

---

## ⚙️ Installation (Local Setup)

### 1. Repository clone qilish

```bash
git clone https://github.com/YOUR_USERNAME/edumvp.git
cd edumvp
```

### 2. Virtual environment yaratish

```bash
python -m venv venv
```

### 3. Aktivatsiya qilish

**Windows:**

```bash
venv\Scripts\activate
```

**Linux / Mac:**

```bash
source venv/bin/activate
```

---

### 4. Dependency o‘rnatish

```bash
pip install -r requirements.txt
```

---

### 5. Environment sozlash

`.env` fayl yarating:

```env
FLASK_ENV=development
SECRET_KEY=your_secret_key
DATABASE_URL=sqlite:///app.db
```

---

### 6. Loyihani ishga tushirish

```bash
python run.py
```

yoki:

```bash
flask run
```

---

## 🌐 Access

```
http://127.0.0.1:5000
```

---

## 🧩 Key Modules

* **Dashboard** — Admin boshqaruv paneli
* **Talaba qo‘shish** — Yangi studentlar
* **Dars jadvali** — Schedule management
* **Foydalanuvchilar** — User control
* **Profil** — Admin profile settings

---

## 🎨 UI/UX

* Zamonaviy dashboard dizayn
* Premium card-based layout
* Clear borders & high contrast
* Responsive (mobile-friendly)

---

## 🔐 Security

* `.env` orqali maxfiy ma’lumotlar
* Parollarni xavfsiz saqlash (hash)
* Input validation

---

## 🚀 Future Roadmap

* 🔗 REST API integratsiya
* 🤖 AI-based analytics (Smart Edu Insights)
* 📱 Mobile App (Flutter)
* ☁️ SaaS deployment (multi-tenant)
* 💳 Payment system integration

---

## 📈 Vision

EduMVP — bu oddiy loyiha emas, balki kelajakda:

👉 **To‘liq Education SaaS platforma**
👉 **Startup darajasidagi product**
👉 **AI bilan integratsiyalashgan tizim**

---

## 🤝 Contributing

Contributionlar ochiq!

```bash
fork → clone → commit → push → pull request
```

---

## 📄 License

MIT License

---

## 👨‍💻 Author

**Nurbek Soliyev**

* GitHub: https://github.com/SoliyevNurbek
* Telegram: @SoliyevNurbek

---

## ⭐ Support

Agar loyiha yoqsa:

👉 Star bosishni unutmang
👉 Feedback qoldiring
👉 Loyihani ulashing

---

## 💡 Motto

> "Education + Technology = Future"
