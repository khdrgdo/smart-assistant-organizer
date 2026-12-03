<div dir="rtl">

<p align="center">
  <img src="assets/banner.svg" alt="Smart Assistant Organizer: مساعدك الذكي لا يضيّع مشاريعك" width="100%">
</p>

<p align="center">
  <a href="https://github.com/khdrgdo/smart-assistant-organizer/actions/workflows/ci.yml"><img alt="CI" src="https://github.com/khdrgdo/smart-assistant-organizer/actions/workflows/ci.yml/badge.svg"></a>
  <a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/license-MIT-blue.svg"></a>
  <img alt="Python 3.9+" src="https://img.shields.io/badge/python-3.9%2B-blue.svg">
  <img alt="Zero dependencies" src="https://img.shields.io/badge/dependencies-0-brightgreen.svg">
  <img alt="No telemetry" src="https://img.shields.io/badge/telemetry-none-brightgreen.svg">
</p>

<p align="center"><a href="README.md">English</a> · <b>العربية</b></p>

> **مشروع مجتمعي.** Smart Assistant Organizer مشروع مفتوح المصدر ومستقل صنعه المجتمع. هو **ليس** منتجاً رسمياً من Instinct، وغير تابع له ولا مدعوم منه. ويعمل مع أي مساعد ذكي.

# Smart Assistant Organizer

**مساعدك الذكي لا يضيّع مشاريعك.**

المحادثة مكان سيئ لحفظ الخطط. التفاصيل تضيع تحت الرسائل، والمساعد ينسى، ولا تعرف أين وصل كل مشروع. يخرج Smart Assistant Organizer الذاكرة من المحادثة ويضعها في مجلد ملفات Markdown بسيطة، تقرؤها أنت ومساعدك وتحدّثانها معاً.

صُنع للاستخدام مع [Instinct](https://instinct.com): يحافظ على مشاريعك منظمة أثناء عملك مع Instinct فلا تضيع في المحادثة. ويعمل بالطريقة نفسها مع أي مساعد ذكي آخر.

- **صفحة واحدة للبداية.** يعرض `STATUS.md` كل المشاريع وحالتها ومن ينتظر من والخطوة التالية.
- **ملف لكل مشروع.** الآن، المتفق عليه، القرارات، بانتظار، الخطوة التالية. قصير ومؤرخ.
- **كتيب قواعد يلتزم به المساعد.** يشرح `AGENTS.md` لأي مساعد كيف يقرأ الملفات ويحدّثها ويتحقق منها.
- **حواجز ضد التعفّن.** يكشف `organizer check` المشاريع القديمة، وجدول `STATUS.md` الذي لم يُحدَّث، وسجل القرارات المكسور.
- **خصوصية من الأساس.** لا اتصال بالشبكة ولا تتبّع ولا حساب. وفحص (`organizer guard`) يمنع البيانات الشخصية من الوصول لأي شيء تشاركه.
- **عربي وإنجليزي.** قوالب وتعليمات كاملة بالعربية وصفحة حالة من اليمين إلى اليسار.

## البدء السريع

تحتاج Python 3.9 أو أحدث. لا شيء آخر للتثبيت.

</div>

```bash
pipx install git+https://github.com/khdrgdo/smart-assistant-organizer   # أو: uv tool install git+https://github.com/khdrgdo/smart-assistant-organizer
organizer init my-workspace --lang ar
cd my-workspace
organizer new "مشروعي الأول"
```

<div dir="rtl">

ثم قل لمساعدك: **"اقرأ AGENTS.md في هذا المجلد والتزم به."**

هذا كل شيء. من الآن يفتح المساعد `STATUS.md` ويكمل من حيث توقفتما ويكتب ما تتفقان عليه.

لا تملك Python؟ انسخ المجلد [`examples/workspace-ar`](examples/workspace-ar) واحذف المشاريع التجريبية وعدّل الملفات يدوياً. الصيغة مجرد Markdown. انظر [docs/ar/quickstart.md](docs/ar/quickstart.md).

## كيف يبدو يوم عادي

</div>

```text
أنت:       وين وصلنا في معرض الكتاب؟
المساعد:   (يقرأ STATUS.md ثم ملف المشروع)
           آخر تحديث 2026-03-18. قررنا الساحة مع خيمتين (D2). بانتظارك: سؤال الموعد
           لإدارة المدرسة. الخطوة التالية: ترسل السؤال قبل 2026-03-24.

أنت:       الموعد المفضل أول سبت في أبريل.
المساعد:   (يعدّل قسم المتفق عليه ويحدّث التاريخ ويشغّل organizer check
           ثم يقول لك أي ملف تغيّر وماذا كتب)
```

<div dir="rtl">

شاهد كل شيء معبّأ: [`examples/workspace-ar`](examples/workspace-ar) و[`examples/workspace-en`](examples/workspace-en). كل الأسماء فيهما خيالية.

## يعمل مع أي مساعد

| مساعدك يستطيع... | ماذا تفعل |
|---|---|
| قراءة الملفات وتعديلها وتشغيل أوامر | وجّهه إلى المجلد. يتبع `AGENTS.md` ويمكنه تشغيل أوامر `organizer`. |
| قراءة الملفات وتعديلها فقط | كذلك. يعدّل يدوياً ويحدّث الجدول في `STATUS.md`. |
| المحادثة فقط (تطبيق دردشة) | الصق `STATUS.md` وملف المشروع المعني. يعطيك المساعد نصاً جاهزاً تلصقه، ولا يجوز أن يدّعي أنه حُفظ. |

الأمر `organizer init --agents claude,gemini,copilot` يكتب أيضاً ملفات إشارة صغيرة تقول "اقرأ `AGENTS.md`". القواعد في مكان واحد فلا تتباعد. التفاصيل في [docs/protocol.md](docs/protocol.md).

## لماذا أداة أخرى للذاكرة؟

لذاكرة المساعدين المعتمدة على الملفات مشاكل معروفة وموثّقة. قرأنا الشكاوى وصمّمنا حولها. التفاصيل والمصادر في [docs/why.md](docs/why.md).

| المشكلة المعروفة | ما تفعله الأداة |
|---|---|
| يعيد المساعد قراءة كل الملفات كل مرة فتكبر التكلفة | فهرس من صفحة واحدة. تُفتح ملفات المشاريع عند الحاجة فقط. وحدود الأسطر تُفحص. |
| تقدم الملفات ويضلّل قديمها | لكل مشروع `updated` و`review_days`، ويكشف `organizer check` القديم. |
| يقول "حدّثت الذاكرة" وما كُتب شيء | يفرض البروتوكول قراءة الملف بعد الكتابة، ويفشل `check` إذا خالف `STATUS.md` المشاريع. |
| تغيير معلومة يمحو القديمة فيضيع التاريخ | القرارات إضافة فقط وترتبط بـ`supersedes`، ويتحقق `check` من الروابط. |
| لكل أداة ملف قواعد فتتباعد | `AGENTS.md` واحد، وغيره مجرد إشارات من سطر. |
| أدوات ذاكرة ترسل بياناتك لخدمة | لا شيء يغادر جهازك. لا تتبّع. وفحص أسرار وبيانات شخصية مدمج. |
| إجراءات ثقيلة لعمل صغير | خمسة أقسام ثابتة. ابدأ بمشروع واحد وملف واحد. |

## الأوامر

</div>

```text
organizer init [path] [--lang en|ar] [--agents claude,gemini,copilot] [--ci] [--force]
organizer new "الاسم" [--status active|waiting|idea|paused|done]
organizer status [--write] [--html page.html]   # ‎--html يكتب لوحة متابعة: بطاقات إحصائية وبطاقات المشاريع وجدول المراجعة
organizer check [--strict] [--json]
organizer log "ملخص" [--project slug]
organizer decide <slug> "القرار" [--supersedes N]
organizer touch <slug>
organizer mark <slug> <status>
organizer archive <slug>
organizer guard [paths]
```

<div dir="rtl">

## الخصوصية

مساحة عملك فيها خطط حقيقية، فعاملها كدفتر خاص.

- ضع المساحة في مستودع **خاص** أو على جهازك فقط.
- الأداة لا تفتح اتصالاً بالشبكة ولا تتتبّع شيئاً.
- يفحص `organizer guard` البريد وأرقام الهواتف (بصيغ `+` و`00` والمحلية التي تبدأ بـ`0`) والنصوص الشبيهة بالمفاتيح والكلمات التي تضعها في `.organizer-deny.txt`. يطبع مكان ما وجده ولا يطبع النص نفسه. شغّله قبل مشاركة أي نسخة وفي CI.
- يفحص guard الملفات النصية حتى 2 ميغابايت لكل ملف. ما لا يستطيع فحصه — ملف أكبر، أو ملف ليس UTF-8 صالحاً كالصور — يُطبع كـ`SKIPPED <file> (<reason>)` ولا يُتخطى بصمت. الملفات المتخطاة لا تفشل الفحص؛ راجعها بنفسك قبل المشاركة.
- الفحص مبني على أنماط: شبكة أمان وليس إثباتاً بأن الملف نظيف. القيم النائبة مثل `your-api-key-here` لا تُعلَّم، أما القيم الحقيقية الشكل فتُعلَّم حتى لو احتوت كلمات مثل "your" أو "none".
- هذا المستودع العام فيه الأداة فقط. كل بيانات الأمثلة خيالية، وCI يفحص البيانات الشخصية مع كل تغيير.

## ما ليست عليه

- ليست قاعدة بيانات ولا بحثاً دلالياً ولا خدمة مزامنة. لمئات المشاريع أو عدة مساعدين يكتبون في اللحظة نفسها استخدم نظام ذاكرة حقيقياً. لشخص واحد ومن مشاريع قليلة إلى بضع عشرات تكفي الملفات. زامنها بـgit.
- لا تلتقط المحادثات بنفسها. مساعدك هو من يكتب الملاحظات وفق `AGENTS.md`. و`organizer check` يجعل النسيان ظاهراً ولا يجعل المساعد يتذكر.
- هذا الإصدار 0.1. الصيغة صغيرة وثابتة عن قصد، لكن توقع تحسينات وأوامر جديدة.

## التوثيق

[البدء السريع](docs/ar/quickstart.md) · [بروتوكول المساعد](docs/protocol.md) · [صيغة الملفات](docs/format.md) · [لماذا بُنيت هكذا](docs/why.md) · [الخصوصية](docs/privacy.md) · [أسئلة شائعة](docs/faq.md)

## المساهمة

نرحب بتقارير الأخطاء والأفكار والترجمات وأمثلة مساحات العمل. اقرأ [CONTRIBUTING.md](CONTRIBUTING.md) والتزم بـ[قواعد السلوك](CODE_OF_CONDUCT.md). للمشاكل الأمنية انظر [SECURITY.md](SECURITY.md).

## الرخصة

[MIT](LICENSE). مشروع مجتمعي وليس منتجاً رسمياً من Instinct.

</div>
