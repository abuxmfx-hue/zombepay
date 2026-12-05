# PayUz Telegram bot

## Hozirgi imkoniyatlar
- /start — bosh menyu
- /order summa izoh — qonuniy tovar yoki xizmat uchun to‘lov so‘rovi
- Buyurtmalar tarixi
- Administrator uchun tasdiqlash/rad etish tugmalari
- 1% komissiya hisoblash
- Render Worker uchun sozlama

## Muhim
Bu boshlang‘ich ishlaydigan loyiha: u hali Uzcard/Humo/Visa orqali avtomatik pul qabul qilmaydi. Buning uchun litsenziyali to‘lov provayderining merchant/API ma’lumotlari va rasmiy integratsiya kerak. Bot hech qachon karta PIN-kodi, CVV yoki SMS tasdiqlash kodini so‘ramaydi.

## Telefonda ishga tushirish
1. ZIP faylni oching.
2. GitHub'dagi `azizzombepay` repository ichiga barcha fayllarni yuklang.
3. Render'da New -> Blueprint tanlab repository'ni ulang.
4. Environment qiymatlarini kiriting:
   - `BOT_TOKEN` — BotFather bergan token
   - `ADMIN_ID` — o‘zingizning Telegram raqamli ID'ingiz
5. Deploy qiling.

## Mahalliy sinov
Python 3.10+:
```bash
pip install -r requirements.txt
cp .env.example .env
# .env ichidagi BOT_TOKEN va ADMIN_ID ni to‘ldiring
python bot.py
```
