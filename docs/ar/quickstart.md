# البدء السريع

خمس دقائق ومشروع واحد. تحتاج Python 3.9 أو أحدث.

## 1. التثبيت

```bash
pipx install git+https://github.com/khdrgdo/smart-assistant-organizer
```

يعمل `uv tool install git+https://github.com/khdrgdo/smart-assistant-organizer` أيضاً. تأكد بالأمر `organizer --version`.

## 2. أنشئ مساحة عملك

```bash
organizer init my-workspace --lang ar   # أضف --agents claude,gemini,copilot لملفات الإشارة
cd my-workspace
git init                                # اختياري ومستحسن. استخدم مستودعاً خاصاً.
```

تحصل على `AGENTS.md` و`STATUS.md` و`projects/` و`log/` و`archive/` وملف الإعدادات `.organizer.toml`.

## 3. أضف أول مشروع

```bash
organizer new "معرض الكتاب"
```

افتح ملف المشروع واملأ **الآن** و**الخطوة التالية**. يكفي سطران.

## 4. قل لمساعدك

> اقرأ AGENTS.md في هذا المجلد والتزم به. ابدأ بـ STATUS.md.

إن كان مساعدك لا يرى الملفات فالصق `STATUS.md` وملف المشروع في المحادثة. انظر "مساعدو المحادثة فقط" في [protocol.md](../protocol.md).

## 5. استخدمه

- اسأل "وين وصلنا في كذا؟" يجيب المساعد من الملف ويذكر تاريخ آخر تحديث.
- بعد محادثة تغيّر شيئاً يحدّث المساعد الملف ويشغّل `organizer check`.
- مرة في الأسبوع شغّل `organizer check` بنفسك. يعرض المشاريع القديمة وكل ما خرج عن التزامن.
- `organizer status --html status.html` ينشئ لوحة من صفحة واحدة تفتحها في المتصفح، وتعرض من اليمين لليسار في مساحة العمل العربية.

## بدون Python

انسخ [`examples/workspace-ar`](../../examples/workspace-ar) إلى مجلد جديد، واحذف المشاريع التجريبية، وأبقِ `AGENTS.md` و`STATUS.md` وملف مشروع واحد كقالب. كله Markdown. تخسر الأوامر المساعدة و`check` فقط.
