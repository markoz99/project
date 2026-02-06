import os
from dotenv import load_dotenv

load_dotenv()

# Bot Configuration
TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")
MAX_FILE_SIZE_MB = int(os.getenv("MAX_FILE_SIZE_MB", 50))
RATE_LIMIT_SECONDS = int(os.getenv("RATE_LIMIT_SECONDS", 10))

# Directories
DOWNLOAD_PATH = "downloads"
if not os.path.exists(DOWNLOAD_PATH):
    os.makedirs(DOWNLOAD_PATH)

# Performance / Cache
CACHE_TTL_SECONDS = int(os.getenv("CACHE_TTL_SECONDS", 1800))  # 30 minutes
MAX_CACHE_ITEMS = int(os.getenv("MAX_CACHE_ITEMS", 64))

INSTAGRAM_ANIM = os.getenv("INSTAGRAM_ANIM_URL", "")
FACEBOOK_ANIM = os.getenv("FACEBOOK_ANIM_URL", "")
YOUTUBE_ANIM = os.getenv("YOUTUBE_ANIM_URL", "")
SOUND_EFFECT_URL = os.getenv("SOUND_EFFECT_URL", "")
SOUND_EFFECT_ENABLED = os.getenv("SOUND_EFFECT_ENABLED", "0") == "1"
# Arabic Messages
MESSAGES = {
    "welcome": "مرحبًا بك {name}،\n\nأنا البوت المخصص لمساعدتك في تحميل الوسائط بأناقة وسرعة.\n- تنزيل فيديوهات إنستغرام مع الصوت بصيغة MP4 وبجودتها الأصلية.\n- تحويل روابط الفيديو من المنصات المختلفة إلى ملفات صوتية MP3 عالية الجودة.\n\nطريقة التفاعل:\n- أرسل رابط المنشور مباشرة هنا.\n- استخدم الأوامر: /insta لتنزيل فيديو إنستغرام، و /help لمعرفة المزيد.\n\nآداب الاستخدام:\n- يرجى عدم مشاركة محتوى يخالف القوانين أو ينتهك الحقوق.\n- نحترم خصوصيتك؛ تُحذف الملفات المؤقتة بعد الإرسال.\n\nابدأ الآن بإرسال رابطك، ويسعدني خدمتك.",
    "help": "طريقة الاستخدام:\n1. انسخ رابط الفيديو.\n2. أرسل الرابط هنا.\n3. انتظر معالجة الملف وتحميله.\n\nلإنستغرام:\n- استخدم الأمر /insta ثم أرسل رابط منشور عام.",
    "processing": "جاري المعالجة... يرجى الانتظار ⏳",
    "downloading": "جاري تحميل الملف... 📥",
    "converting": "جاري التحويل إلى MP3... ⚙️",
    "sending": "جاري إرسال الملف... 📤",
    "muting": "جاري إزالة المسار الصوتي (كتم الفيديو)... 🔇",
    "insta_prompt": "أرسل رابط منشور إنستغرام عام (instagram.com) وسأحمّل الفيديو مع الصوت بجودته الأصلية.",
    "insta_private_or_unavailable": "عذراً، المنشور خاص أو غير متاح. تأكد أن الرابط لمنشور عام.",
    "insta_invalid_url": "عذراً، رابط إنستغرام غير صحيح أو غير مدعوم.",
    "error_generic": "عذراً، حدث خطأ أثناء المعالجة. تأكد من صحة الرابط وحاول مرة أخرى.",
    "error_size": f"عذراً، حجم الملف يتجاوز الحد المسموح به ({MAX_FILE_SIZE_MB} ميجابايت).",
    "error_rate_limit": "يرجى الانتظار قليلاً قبل إرسال طلب آخر ⏱️",
    "invalid_url": "عذراً، الرابط المرسل غير مدعوم أو غير صحيح.",
    "welcome_instagram_new": "أهلاً بك في تجربة إنستغرام المذهلة! 🎉\nاكتشف التحميل السريع مع الصوت بجودة أصلية.\nابدأ الآن واستمتع.",
    "welcome_instagram_return": "مرحباً بعودتك إلى إنستغرام! 🔁\nاستكمل مغامرتك بالتحميل السريع مع الصوت.",
    "welcome_facebook_new": "مرحباً بك في عالم فيسبوك! 🌐\nتجربة تحميل سلسة مع صوت واضح.\nانطلق الآن.",
    "welcome_facebook_return": "يسعدنا رجوعك إلى فيسبوك! 💙\nواصل اكتشافك مع تحميل محسّن.",
    "welcome_youtube_new": "أهلاً بعشّاق يوتيوب! ▶️\nاستمتع بتحميل سريع مع صوت نقي.\nابدأ فوراً.",
    "welcome_youtube_return": "مرحباً بعودتك إلى يوتيوب! 🔂\nتابع تحميلك بسهولة وجودة.",
    "welcome_cta": "ابدأ التنزيل",
    "welcome_features": "مزايا التطبيق",
    "welcome_skip": "تخطي المقدمة",
    "features_text": "المزايا الرئيسية:\n- تحميل سريع مع الصوت.\n- تحويل إلى MP3 عالي الجودة.\n- دعم روابط إنستغرام ويوتيوب وفيسبوك.\n- حذف تلقائي للملفات المؤقتة.\nابدأ الآن بتجربة سلسة وآمنة.",
}
