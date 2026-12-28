# גרסת החשבונות (Cloudflare Worker + D1)

ענף `cloud`. הדף נבנה מ-`src/budget.html` יחד עם `src/cloud.js` בעזרת `./build.sh`.

הגדרות סודיות ב-Cloudflare (לא בקוד): `INVITE_CODE`, `BREVO_KEY` או `RESEND_KEY`, `MAIL_FROM`.
כל עוד הן חסרות, אי אפשר לפתוח חשבון.
הטבלאות נוצרות לבד בכניסה הראשונה.
