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
