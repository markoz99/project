import logging
import time
import asyncio
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import ApplicationBuilder, CommandHandler, MessageHandler, filters, ContextTypes, CallbackQueryHandler
from config import TOKEN, MESSAGES, RATE_LIMIT_SECONDS, INSTAGRAM_ANIM, FACEBOOK_ANIM, YOUTUBE_ANIM, SOUND_EFFECT_ENABLED, SOUND_EFFECT_URL
from utils import Downloader, cleanup_file
from static_ffmpeg import add_paths

# Initialize ffmpeg paths
add_paths()

# Logging setup
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO
)

# Rate limiter storage: {user_id: last_request_time}
user_last_request = {}
user_seen_platform = {}

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    name = (update.effective_user.first_name or "ضيف").strip()
    await update.message.reply_text(MESSAGES["welcome"].format(name=name))

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(MESSAGES["help"])

async def insta_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(MESSAGES["insta_prompt"])

def get_platform(url: str):
    u = url.lower()
    if "instagram.com" in u:
        return "instagram"
    if "facebook.com" in u or "fb.watch" in u:
        return "facebook"
    if "youtube.com" in u or "youtu.be" in u:
        return "youtube"
    return None

def build_welcome_text(platform: str, returning: bool):
    if platform == "instagram":
        return MESSAGES["welcome_instagram_return"] if returning else MESSAGES["welcome_instagram_new"]
    if platform == "facebook":
        return MESSAGES["welcome_facebook_return"] if returning else MESSAGES["welcome_facebook_new"]
    if platform == "youtube":
        return MESSAGES["welcome_youtube_return"] if returning else MESSAGES["welcome_youtube_new"]
    return MESSAGES["welcome"]

async def handle_features_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    await q.edit_message_text(MESSAGES["features_text"])

async def handle_skip_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    try:
        await q.message.delete()
    except Exception:
        pass

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    current_time = time.time()
    overall_start = time.time()

    # Rate Limiting check
    if user_id in user_last_request:
        elapsed = current_time - user_last_request[user_id]
        if elapsed < RATE_LIMIT_SECONDS:
            await update.message.reply_text(MESSAGES["error_rate_limit"])
            return

    url = update.message.text
    if not (url.startswith("http://") or url.startswith("https://")):
        # If it's not a URL, we can ignore or tell the user
        return

    platform = get_platform(url)
    if platform:
        seen = user_seen_platform.get(user_id) or set()
        returning = platform in seen
        text = build_welcome_text(platform, returning)
        kb = InlineKeyboardMarkup([
            [InlineKeyboardButton(MESSAGES["welcome_cta"], callback_data="WELCOME_START")],
            [InlineKeyboardButton(MESSAGES["welcome_features"], callback_data="WELCOME_FEATURES")],
            [InlineKeyboardButton(MESSAGES["welcome_skip"], callback_data="WELCOME_SKIP")],
        ])
        try:
            if platform == "instagram" and INSTAGRAM_ANIM:
                await update.message.reply_animation(INSTAGRAM_ANIM)
            elif platform == "facebook" and FACEBOOK_ANIM:
                await update.message.reply_animation(FACEBOOK_ANIM)
            elif platform == "youtube" and YOUTUBE_ANIM:
                await update.message.reply_animation(YOUTUBE_ANIM)
        except Exception:
            pass
        try:
            if SOUND_EFFECT_ENABLED and SOUND_EFFECT_URL:
                await update.message.reply_audio(SOUND_EFFECT_URL)
        except Exception:
            pass
        await update.message.reply_text(text, reply_markup=kb)
        seen.add(platform)
        user_seen_platform[user_id] = seen

    # Update last request time
    user_last_request[user_id] = current_time

    status_msg = await update.message.reply_text(MESSAGES["processing"])
    
    downloader = Downloader()
    
    try:
        # Instagram specialized flow
        if downloader.is_instagram_url(url):
            await status_msg.edit_text(MESSAGES["downloading"])
            video_path, title_or_error, from_cache = await asyncio.to_thread(downloader.download_instagram_video, url)
            if video_path:
                await status_msg.edit_text(MESSAGES["sending"])
                try:
                    with open(video_path, 'rb') as vid:
                        await update.message.reply_video(
                            video=vid,
                            caption=f"🎬 {title_or_error}\nتم تنزيل الفيديو مع الصوت."
                        )
                    await status_msg.delete()
                except Exception as e:
                    logging.error(f"Error sending video: {e}")
                    await status_msg.edit_text(MESSAGES["error_generic"])
                finally:
                    if not from_cache:
                        cleanup_file(video_path)
            else:
                if title_or_error == "size_limit":
                    await status_msg.edit_text(MESSAGES["error_size"])
                elif title_or_error == "insta_invalid_url":
                    await status_msg.edit_text(MESSAGES["insta_invalid_url"])
                elif title_or_error == "insta_private_or_unavailable":
                    await status_msg.edit_text(MESSAGES["insta_private_or_unavailable"])
                else:
                    await status_msg.edit_text(MESSAGES["error_generic"])
            return

        # Default audio extraction flow
        await status_msg.edit_text(MESSAGES["downloading"])
        file_path, title_or_error, from_cache = await asyncio.to_thread(downloader.download_audio, url)
        if file_path:
            await status_msg.edit_text(MESSAGES["sending"])
            try:
                with open(file_path, 'rb') as audio:
                    await update.message.reply_audio(
                        audio=audio,
                        title=title_or_error,
                        caption=f"🎵 {title_or_error}\n\nتم التحميل بواسطة @{context.bot.username}"
                    )
                await status_msg.delete()
            except Exception as e:
                logging.error(f"Error sending audio: {e}")
                await status_msg.edit_text(MESSAGES["error_generic"])
            if not from_cache:
                cleanup_file(file_path)
        else:
            if title_or_error == "size_limit":
                await status_msg.edit_text(MESSAGES["error_size"])
            elif title_or_error == "invalid_url":
                await status_msg.edit_text(MESSAGES["invalid_url"])
            else:
                await status_msg.edit_text(MESSAGES["error_generic"])
        return
    
    except Exception as e:
        logging.error(f"Error handling message: {e}")
        await status_msg.edit_text(MESSAGES["error_generic"])
    logging.info(f"Total handle time: {time.time() - overall_start:.2f}s")

if __name__ == '__main__':
    if not TOKEN or TOKEN == "YOUR_BOT_TOKEN_HERE":
        print("Error: Please set your TELEGRAM_BOT_TOKEN in the .env file.")
        exit(1)

    application = ApplicationBuilder().token(TOKEN).build()
    
    # Handlers
    start_handler = CommandHandler('start', start)
    help_handler = CommandHandler('help', help_command)
    insta_handler = CommandHandler('insta', insta_command)
    message_handler = MessageHandler(filters.TEXT & (~filters.COMMAND), handle_message)
    features_handler = CallbackQueryHandler(handle_features_callback, pattern="^WELCOME_FEATURES$")
    skip_handler = CallbackQueryHandler(handle_skip_callback, pattern="^WELCOME_SKIP$")

    application.add_handler(start_handler)
    application.add_handler(help_handler)
    application.add_handler(insta_handler)
    application.add_handler(message_handler)
    application.add_handler(features_handler)
    application.add_handler(skip_handler)

    print("Bot is starting...")
    application.run_polling()
