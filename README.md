# Welcome Bot (Python, fbchat-muqit)

## Setup (Windows, PowerShell)
```
pip uninstall fbchat -y
pip install -r requirements.txt
```
ffmpeg install করো (গানের mp3-এর জন্য) এবং PATH-এ রাখো।

`appstate.json`-এ তোমার Facebook cookies JSON paste করো (`key`/`name` + `value` ফিল্ড সহ list)।
`config.py`-তে `OWNER_IDS` দাও।

```
python main.py
```

## কমান্ড
- `/pair` — random মেম্বার (ছেলে হলে মেয়ে, মেয়ে হলে ছেলে — gender জানা গেলে)
- `/pair @নাম` — ওই মেনশন করা মানুষের সাথে
- `/sing <নাম>` — শুধু অডিও, ⏳ → ✅
- `/ping` — CPU, RAM, uptime সহ ছবি
- Join / Leave — তোমার দেওয়া মেসেজ ফরম্যাটে
