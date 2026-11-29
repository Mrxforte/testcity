TELEGRAM KANALIDAN HAMMA FAYLLARNI YUKLASH (WINDOWS)

1) Python 3.10 yoki yangisini o'rnating (python.org). Install paytida "Add python.exe to PATH" ni belgilang.
2) https://my.telegram.org saytiga Telegram telefoningiz bilan kiring.
   "API development tools" bo'limidan API_ID va API_HASH oling.
   BULARNI HECH KIMGA YUBORMANG.
3) Shu papkadagi START_WINDOWS.bat faylini ikki marta bosing.
4) Birinchi marta API_ID va API_HASH, Telegram telefon raqami va Telegram yuborgan tasdiqlash kodi so'raladi.
   2-step verification yoqilgan bo'lsa Telegram parolingiz ham kerak bo'ladi.
   Kirish ma'lumotlarini faqat o'zingizning kompyuteringizda kiriting.
5) Natija 'DTM_Barcha_Fanlardan' papkasiga turiga qarab saqlanadi.

KANAL HAVOLASI QANDAY QABUL QILINADI:
  @username, username, https://t.me/username, https://t.me/s/username,
  https://t.me/c/1234567890/45 (ichki id) va https://t.me/+AbCdEf (taklif havolasi).
  Taklif havolasi bo'yicha faqat a'zo bo'lgan kanalga kiradi — skript o'zi
  kanalga QO'SHILMAYDI.

BOT TOKENI BILAN NIMA QILSA BO'LADI (tekshirish):
  py -3 bot_check.py 123456:AA... https://t.me/KANAL --file-size-mb 85
  Bot token bilan kanal TARIXINI yuklab bo'lmaydi: Bot API'da tarix endpointi
  yo'q, yuklash chegarasi 20 MB, va bot faqat o'zi ADMIN bo'lgan kanalning
  YANGI postlarini ko'radi. To'liq arxiv uchun QR login kerak.
  DIQQAT: token chatda/ochiq joyda ko'ringan bo'lsa, BotFather -> /mybots ->
  token -> Revoke orqali darhol bekor qiling.

LOGINSIZ INVENTAR (fayllar ro'yxati, yuklash emas):
  py -3 public_inventory.py https://t.me/KANAL --out ..\..\exams\_inbox
  Natija: KANAL.posts.json, KANAL.documents.ndjson, KANAL.summary.json

QR BILAN KIRISH (SMS kod o'rniga, telefon bilan skanerlanadi):
  py -3 download_channel.py --qr-login --channel https://t.me/KANAL
  login_qr.png / login_qr.txt maqsad papkada chiqadi.

ASOSIY BUYRUQLAR:
  Faqat hujjatlar:  py -3 download_channel.py
  Hamma media:      py -3 download_channel.py --all-media
  Sinov (50 post):  py -3 download_channel.py --all-media --limit 50
  Boshqa papka:     py -3 download_channel.py --output "D:\\TestCity\\Darsliklar"
  Tekshirish:       py -3 download_channel.py --dry-run --limit 20

Faqat ko'rishingiz mumkin bo'lgan fayllarni yuklaydi, o'chirilgan yoki
kirish cheklangan materiallarni chetlab o'tmaydi. Telegram sekinlashtirsa kutadi.
Har bir faylga xabar ID prefiksi qo'shiladi. Yuklangan fayllar SQLite jurnalida
qayd qilinadi va restartda qayta yuklanmaydi.
'*.partial' vaqtinchalik fayllar xato yoki elektr uzilishida qolishi mumkin;
keyingi urinishda yangidan yuklanadi.

DIQQAT: telegram_user_session.session fayli Telegram akkauntingizga kirish
huquqini beradi. Uni GitHub'ga, boshqa kishilarga yoki bulutga JOYLAMANG.
Yuklab olingan darsliklarni TestCity'da ishlatishdan oldin mualliflik huquqi
va tarqatish ruxsatlarini tekshiring.
