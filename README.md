# Dron Web Project

Bu loyiha 192.168.137.208 manzilidan kelayotgan rasmlarni olib, saqlash va ko'rsatish uchun mo'ljallangan.

**URL:** `http://192.168.137.208/photo.jpg`

## Talablar

- Python 3.7 yoki yuqori
- Modern web brauzer

## O'rnatish

1. Python paketlarini o'rnating:
```bash
pip install -r requirements.txt
```

## Ishga tushirish

1. Python serverini ishga tushiring:
```bash
python server.py
```

Server `http://localhost:8000` manzilida ishlaydi.

2. Brauzerda `index.html` sahifasini oching va hex4 boshingiz.

3. Hex4 sahifasida:
   - IP manzilni kiriting (standart: 192.168.137.208)
   - "Rasmni Olish va Saqlash" tugmasini bosing
   - Rasmlar avtomatik ravishda yuklanadi va saqlangan rasmlar ko'rsatiladi

## Saqlangan rasmlar

- Rasmlar `images/` papkasida saqlanadi
- Metadata `images_metadata.json` faylida saqlanadi
- Hex4 sahifasida barcha saqlangan rasmlar ko'rinadi

## API Endpoints

- `POST /fetch-image` - Yangi rasmni olish va saqlash
- `GET /list-images` - Saqlangan rasmlar ro'yxatini olish
- `GET /images/{filename}` - Rasmni olish
