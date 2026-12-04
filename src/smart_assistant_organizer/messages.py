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
        "init_created": "Created a workspace in %s",
        "init_kept": "  kept existing %s (not overwritten; use --force to replace it)",
        "init_next": "\nNext: `organizer new \"My first project\"`, then tell your assistant to read AGENTS.md.",
        "init_private": "Keep this folder in a PRIVATE repository. It holds your real plans.",
        "bud_every": "\nEvery session:  ~%d tokens (AGENTS.md + STATUS.md)",
        "bud_project": "Plus one project when you work on it: ~%d tokens on average",
        "bud_total": "Whole workspace: ~%d tokens (never read all at once)",
        "bud_note": "Tokens are estimated as characters / 4.",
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
        "init_created": "تم إنشاء مساحة العمل في %s",
        "init_kept": "  تم الإبقاء على %s الموجود (لم يُستبدل؛ استخدم --force للاستبدال)",
        "init_next": "\nالخطوة التالية: `organizer new \"مشروعي الأول\"` ثم اطلب من مساعدك قراءة AGENTS.md.",
        "init_private": "احفظ هذا المجلد في مستودع خاص. فيه خططك الحقيقية.",
        "bud_every": "\nكل جلسة:  ~%d توكن (AGENTS.md + STATUS.md)",
        "bud_project": "بالإضافة إلى مشروع واحد عند العمل عليه: ~%d توكن في المتوسط",
        "bud_total": "مساحة العمل كلها: ~%d توكن (لا تُقرأ كلها دفعة واحدة)",
        "bud_note": "التوكنات تقدير: عدد الحروف / 4.",
        "star": "إن أفادتك الأداة، نجمة على GitHub تساعد غيرك على إيجادها: https://github.com/khdrgdo/smart-assistant-organizer",
    },
}


def msg(lang: str, key: str, *args) -> str:
    text = MESSAGES.get(lang, MESSAGES["en"])[key]
    return text % args if args else text
