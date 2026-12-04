"""Terminal messages in English and Arabic. The language comes from .organizer.toml."""

from __future__ import annotations

MESSAGES = {
    "en": {
        "created": "Created %s",
        "logged": "Logged in %s",
        "decided": "Recorded D%d in projects/%s.md",
        "touched": "%s marked as confirmed today",
        "marked": "%s is now %s",
        "archived": "Moved to %s",
        "check_ok": "check: all good",
        "check_sum": "%d error(s), %d warning(s)",
        "guard_clean": "guard: clean",
        "no_project": "no project %r (projects: %s)",
        "ambiguous": "%r matches several projects: %s. Type more of the name.",
        "none_yet": "none yet",
        "star": "If this helps you, a star on GitHub helps others find it: https://github.com/khdrgdo/smart-assistant-organizer",
    },
    "ar": {
        "created": "تم إنشاء %s",
        "logged": "تم التسجيل في %s",
        "decided": "تم تسجيل القرار D%d في projects/%s.md",
        "touched": "تم تأكيد %s اليوم",
        "marked": "حالة %s الآن: %s",
        "archived": "تم النقل إلى %s",
        "check_ok": "الفحص: كل شيء سليم",
        "check_sum": "%d خطأ، %d تحذير",
        "guard_clean": "الحارس: لا توجد مشكلات",
        "no_project": "لا يوجد مشروع %r (المشاريع: %s)",
        "ambiguous": "%r يطابق أكثر من مشروع: %s. اكتب جزءاً أطول من الاسم.",
        "none_yet": "لا يوجد بعد",
        "star": "إن أفادتك الأداة، نجمة على GitHub تساعد غيرك على إيجادها: https://github.com/khdrgdo/smart-assistant-organizer",
    },
}


def msg(lang: str, key: str, *args) -> str:
    text = MESSAGES.get(lang, MESSAGES["en"])[key]
    return text % args if args else text
