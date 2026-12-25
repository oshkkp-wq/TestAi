# SubCTier Bot AI - website lang
import os, time, aiohttp
from aiohttp import web

KADO_KEY = os.environ["KADO_API_KEY"]
HERE = os.path.dirname(os.path.abspath(__file__))

def system_prompt():
    try:
        with open(os.path.join(HERE, "info.txt"), encoding="utf-8") as f:
            info = f.read()
    except FileNotFoundError:
        info = ""
    return ("Ikaw si SubCTier Bot AI, ticket assistant ng SubCTiers, isang Cracked Minecraft PvP tier list. "
            "Sumagot nang maikli sa wika ng kausap. Gamitin lang ang INFO para sa rules at detalye ng server. "
            "Kung wala sa INFO, sabihing hindi mo alam at payuhang magtanong sa staff sa Discord. "
            "Hindi ka nagbibigay ng tier, role, o parusa.\n\nINFO:\n" + info)

async def ask_ai(user_id, messages):
    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=60)) as s:
        async with s.post("https://api.kado.so/v1/chat/completions",
                          headers={"Authorization": f"Bearer {KADO_KEY}"},
                          json={"model": "kado", "safety_identifier": f"discord_{user_id}", "messages": messages}) as r:
            r.raise_for_status()
            return (await r.json())["choices"][0]["message"]["content"]

hits = {}

# website chat: 8 tanong kada minuto bawat bisita, 30 sa kabuuan
def allowed(ip):
    now = time.time()
    for k in list(hits):
        hits[k] = [t for t in hits[k] if now - t < 60]
        if not hits[k]:
            del hits[k]
    if len(hits.get(ip, [])) >= 8 or sum(map(len, hits.values())) >= 30:
        return False
    hits.setdefault(ip, []).append(now)
    return True

async def page(_):
    return web.FileResponse(os.path.join(HERE, "index.html"))

async def web_chat(request):
    ip = request.headers.get("X-Forwarded-For", request.remote or "").split(",")[0].strip()
    if not allowed(ip):
        return web.json_response({"error": "Masyadong mabilis. Maghintay ng isang minuto."}, status=429)
    try:
        data = await request.json()
        msgs = [{"role": m["role"], "content": str(m["content"])[:1500]}
                for m in data["messages"][-10:] if m["role"] in ("user", "assistant")]
    except Exception:
        return web.json_response({"error": "Maling request."}, status=400)
    prompt = system_prompt()
    try:
        answer = await ask_ai("web", [{"role": "system", "content": prompt}] + msgs)
    except Exception as e:
        print("AI error:", type(e).__name__, e)
        return web.json_response({"error": "May problema ang AI. Subukan ulit."}, status=502)
    return web.json_response({"answer": answer or "Walang sagot, subukan ulit."})

app = web.Application()
app.router.add_get("/", page)
app.router.add_post("/chat", web_chat)
web.run_app(app, host="0.0.0.0", port=int(os.environ.get("PORT", 10000)))
