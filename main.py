"""Welcome + Pair + Sing + Ping bot — fbchat-muqit 1.2.2 (async) API দিয়ে লেখা।"""
import asyncio, glob, os, platform, random, sys, tempfile, time

# Windows-এ ProactorEventLoop MQTT (paho) সাপোর্ট করে না — Selector loop লাগবে
if sys.platform.startswith("win"):
    asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
import psutil
import yt_dlp
from fbchat_muqit import Client, EventType
from fbchat_muqit.models import Mentions
from config import WELCOME_TEXT, LEAVE_TEXT, PREFIX, SING_MAX_MB, APPSTATE_FILE
from cards import pair_card, ping_card

BASE = os.path.dirname(os.path.abspath(__file__))
START = time.time()

# ---- Render-এ APPSTATE_JSON থেকে appstate.json বানানো ----
APPSTATE_PATH = os.path.join(BASE, APPSTATE_FILE)
_env_state = os.environ.get("APPSTATE_JSON", "").strip()
if _env_state:
    with open(APPSTATE_PATH, "w", encoding="utf-8") as _f:
        _f.write(_env_state)
    print(f"[setup] appstate.json তৈরি হয়েছে: {APPSTATE_PATH}")
elif not os.path.exists(APPSTATE_PATH):
    print("[setup] ERROR: APPSTATE_JSON Environment Variable পাওয়া যায়নি।")
    raise SystemExit(1)

# ---- Render-এ YT_COOKIES থেকে yt_cookies.txt বানানো (YouTube bot-check এড়াতে) ----
YT_COOKIE_PATH = os.path.join(BASE, "yt_cookies.txt")
if os.environ.get("YT_COOKIES", "").strip():
    with open(YT_COOKIE_PATH, "w", encoding="utf-8") as _f:
        _f.write(os.environ["YT_COOKIES"].strip() + "\n")
    print("[setup] yt_cookies.txt তৈরি হয়েছে")

# /pair-এর random লেখা (English)। {boy} আর {girl} জায়গায় নাম বসবে এবং mention হবে।
PAIR_MESSAGES = [
    "💘 {boy} & {girl}, your chemistry is absolutely perfect! 🌹",
    "💞 {boy} ❤️ {girl} — nobody can separate this pair! 😘",
    "🥰 {boy}, when you look at {girl}, time just stops… 💕",
    "😍 {boy} & {girl} look so good together, everyone is jealous! 🔥",
    "🌹 {girl}, {boy} made tonight special just for you 💋",
    "💫 {boy} & {girl} — together everything feels beautiful 😉",
    "💌 {boy}, your smile makes {girl}'s day better 🥹",
    "🔥 {boy} & {girl} in one frame, even Instagram will get hot 😜",
]


def _gender(user):
    g = (getattr(user, "gender", "") or "").lower()
    if g.startswith("f"):
        return "f"
    if g.startswith("m"):
        return "m"
    return ""


class WelcomeBot(Client):
    # ---------- helpers ----------
    async def get_users(self, ids):
        return await self.fetch_user_info(*ids)           # dict: id -> User

    async def get_group_members(self, thread_id):
        info = await self.fetch_thread_info([thread_id])
        return list(info[0].all_participants)

    async def send_text(self, text, thread_id, mention_users=None, files=None, reply_to=None):
        mentions = None
        if mention_users:
            pairs = [(u.id, u.name) for u in mention_users]
            mentions = Mentions.from_text(text, pairs).users
        return await self.send_message(
            text, thread_id, file_path=files,
            mentions=mentions, reply_to_message=reply_to,
        )

    # ---------- events ----------
    async def on_listening(self):
        print(f"[KUSH BOT] চালু হয়েছে ✅  uid={self.uid}")

    async def on_participant_joined(self, event_data):
        thread_id = event_data.messageMetadata.thread_id
        group = (await self.fetch_thread_info([thread_id]))[0].name or "আমাদের গ্রুপ"
        users = await self.get_users([p.user_id for p in event_data.added_participants])
        for p in event_data.added_participants:
            u = users.get(p.user_id)
            if not u:
                continue
            text = WELCOME_TEXT.format(group=group, member=f"@{u.name}")
            await self.send_text(text, thread_id, mention_users=[u])

    async def on_participant_left(self, event_data):
        thread_id = event_data.messageMetadata.thread_id
        users = await self.get_users([event_data.left_participant])
        u = users.get(event_data.left_participant)
        if not u or u.id == self.uid:
            return
        text = LEAVE_TEXT.format(member=f"@{u.name}")
        await self.send_text(text, thread_id, mention_users=[u])

    async def on_message(self, event_data):
        text = (event_data.text or "").strip()
        if event_data.sender_id == self.uid or not text.startswith(PREFIX):
            return
        parts = text[len(PREFIX):].split()
        if not parts:
            return
        cmd, args = parts[0].lower(), parts[1:]
        thread_id, msg_id, sender = event_data.thread_id, event_data.id, event_data.sender_id
        try:
            if cmd == "help":
                await self.cmd_help(thread_id, msg_id)
            elif cmd == "ping":
                await self.cmd_ping(thread_id, msg_id, sender, event_data.mentions)
            elif cmd == "pair":
                await self.cmd_pair(thread_id, msg_id, sender, event_data.mentions)
            elif cmd == "sing":
                await self.cmd_sing(thread_id, msg_id, " ".join(args))
            # বাকি সব কমান্ড বাতিল — কিছু করে না
        except Exception as e:
            print("command error:", cmd, e)
            await self.send_text(f"{cmd} command failed.", thread_id, reply_to=msg_id)

    # ---------- commands ----------
    async def cmd_ping(self, thread_id, msg_id, sender_id, mentions):
        sender = (await self.get_users([sender_id])).get(sender_id)
        if sender is None:
            return
        people = [sender]
        if mentions and mentions[0].user_id != self.uid and mentions[0].user_id != sender_id:
            tid = mentions[0].user_id
            target = (await self.get_users([tid])).get(tid)
            if target:
                people.append(target)

        cpu = psutil.cpu_percent(interval=1)
        vm = psutil.virtual_memory()
        temp = None
        try:
            temps = psutil.sensors_temperatures() or {}
            for entries in temps.values():
                if entries:
                    temp = entries[0].current
                    break
        except Exception:
            temp = None
        up = int(time.time() - START)
        h, r = divmod(up, 3600)
        mi, sec = divmod(r, 60)
        footer = (f"CPU cores: {psutil.cpu_count()}   •   Uptime: {h}h {mi}m {sec}s   •   "
                  f"Python {platform.python_version()}")

        path = os.path.join(tempfile.gettempdir(), "ping.png")
        ping_card(cpu, temp, vm.percent, vm.used / 2**30, vm.total / 2**30,
                  footer, [u.name for u in people], path)

        text = "🏓 Ping: " + " & ".join(f"@{u.name}" for u in people)
        await self.send_text(text, thread_id, mention_users=people, reply_to=msg_id)
        await self.send_message(None, thread_id, file_path=[path])

    async def cmd_help(self, thread_id, msg_id):
        text = ("📜 COMMANDS\n"
                "/pair — random boy-girl pair\n"
                "/pair @name — pair with the mentioned person\n"
                "/sing <name> — song audio\n"
                "/ping — server status\n"
                "/help — this list")
        await self.send_text(text, thread_id, reply_to=msg_id)

    async def cmd_pair(self, thread_id, msg_id, sender_id, mentions):
        me_u = (await self.get_users([sender_id])).get(sender_id)
        my_g = _gender(me_u)
        if mentions and mentions[0].user_id == sender_id:
            mentions = None
        if mentions and mentions[0].user_id != self.uid:
            tid = mentions[0].user_id
            target = (await self.get_users([tid])).get(tid)
        else:
            members = await self.get_group_members(thread_id)
            pool = [u for u in members if u.id not in (sender_id, self.uid)]
            # শুধু ছেলে-মেয়ে জুটি: উল্টো লিঙ্গের মেম্বার
            pool = [u for u in pool if my_g and _gender(u) and _gender(u) != my_g]
            target = random.choice(pool) if pool else None
        if target is None:
            return await self.send_text("No opposite-gender member found.", thread_id, reply_to=msg_id)
        tg = _gender(target)
        if not my_g or not tg or my_g == tg:
            return await self.send_text("Only boy-girl pairs are allowed 💘", thread_id, reply_to=msg_id)

        percent = random.randint(60, 100)
        boy, girl = (me_u, target) if my_g == "m" else (target, me_u)

        # 1) random লেখা — দুজনকেই mention করে
        text = random.choice(PAIR_MESSAGES).format(boy=boy.name, girl=girl.name)
        await self.send_text(text, thread_id, mention_users=[boy, girl], reply_to=msg_id)

        # 2) pair কার্ড — আলাদা মেসেজে
        path = os.path.join(tempfile.gettempdir(), f"pair_{sender_id}.png")
        pair_card(str(boy.image or ""), str(girl.image or ""), boy.name, girl.name, percent, path)
        await self.send_message(None, thread_id, file_path=[path])

    async def cmd_sing(self, thread_id, msg_id, query):
        if not query:
            return await self.send_text("Please give a song name. Example: /sing tumi ache",
                                        thread_id, reply_to=msg_id)
        await self.react("⏳", msg_id, thread_id)
        out = tempfile.mkdtemp()
        opts = {
            "format": "bestaudio/best",
            "outtmpl": os.path.join(out, "song.%(ext)s"),
            "noplaylist": True,
            "quiet": True,
            "max_filesize": SING_MAX_MB * 1024 * 1024,
            "default_search": "ytsearch1",
            "postprocessors": [{"key": "FFmpegExtractAudio", "preferredcodec": "mp3", "preferredquality": "192"}],
            "cookiefile": YT_COOKIE_PATH if os.path.exists(YT_COOKIE_PATH) else None,
            "js_runtimes": {"deno": {}},
        }
        try:
            await asyncio.to_thread(lambda: yt_dlp.YoutubeDL(opts).download([query]))
            files = glob.glob(os.path.join(out, "song.*"))
            if not files:
                raise RuntimeError("file not found")
            await self.send_message(None, thread_id, file_path=[files[0]], reply_to_message=msg_id)
            await self.react("✅", msg_id, thread_id)
        except Exception as e:
            print("sing error:", e)
            await self.react("❌", msg_id, thread_id)
            await self.send_text("Song not found, please try another name.", thread_id, reply_to=msg_id)


async def main():
    async with WelcomeBot(APPSTATE_PATH, log_level="INFO") as bot:
        await bot.listen()


if __name__ == "__main__":
    asyncio.run(main())
