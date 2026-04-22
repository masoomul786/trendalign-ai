import os, re, json, requests
from flask import Flask, render_template, request, jsonify
from datetime import datetime

app = Flask(__name__)
LM_STUDIO_URL = os.environ.get("LM_STUDIO_URL", "http://localhost:1234/v1")
LM_MODEL      = os.environ.get("LM_MODEL", "local-model")

DEMO_TRENDS = [
    {"name":"This is Fine 🔥🐶",       "format":"Reaction/Coping",        "virality":94,"category":"stress/chaos",      "web3_fit":88},
    {"name":"Expectation vs Reality",   "format":"Comparison/Contrast",    "virality":91,"category":"hype/disappointment","web3_fit":85},
    {"name":"NPC Mode 🤖",             "format":"Behavior/Autopilot",      "virality":89,"category":"mindless repetition","web3_fit":92},
    {"name":"Giga Chad",               "format":"Confidence/Flex",         "virality":93,"category":"confidence/winning", "web3_fit":96},
    {"name":"Distracted Boyfriend",    "format":"Temptation/Betrayal",     "virality":88,"category":"switching/FOMO",     "web3_fit":90},
    {"name":"Two Buttons 😰",          "format":"Hard Decision/Dilemma",   "virality":86,"category":"choice/panic",       "web3_fit":87},
    {"name":"Drake Hotline Bling",     "format":"Reject Old/Accept New",   "virality":92,"category":"preference/upgrade", "web3_fit":94},
    {"name":"Hide the Pain Harold",    "format":"Suppressed Pain/Smile",   "virality":85,"category":"suffering quietly",  "web3_fit":83},
    {"name":"Rug Pull Warning ⚠️",     "format":"Web3 Native/Warning",     "virality":97,"category":"crypto/defi/trust",  "web3_fit":99},
    {"name":"We're All Gonna Make It", "format":"Hope/Community Rally",    "virality":95,"category":"crypto/bullish",     "web3_fit":98},
    {"name":"Have You Tried Buying",   "format":"Sarcastic Advice/Crypto", "virality":90,"category":"crypto/money",       "web3_fit":97},
    {"name":"Sleeping Through the Dip","format":"Missing Out/Regret",      "virality":88,"category":"FOMO/crypto",        "web3_fit":95},
]

def extract_json(raw):
    if not raw: return {}
    raw = re.sub(r'<think>.*?</think>', '', raw, flags=re.DOTALL).strip()
    raw = re.sub(r'^```(?:json)?\s*\n?', '', raw.strip(), flags=re.IGNORECASE)
    raw = re.sub(r'\n?```\s*$', '', raw.strip())
    try: return json.loads(raw.strip())
    except: pass
    match = re.search(r'\{[\s\S]*\}', raw)
    if match:
        fixed = re.sub(r',\s*([}\]])', r'\1', match.group(0))
        try: return json.loads(fixed)
        except: pass
    print(f"[WARN] JSON parse failed: {raw[:200]}")
    return {}

def call_lm(system, user, temperature=0.7):
    payload = {
        "model": LM_MODEL,
        "messages": [{"role":"system","content":system},{"role":"user","content":user}],
        "temperature": temperature, "max_tokens": 2048, "stream": False,
        "chat_template_kwargs": {"thinking": False},
    }
    try:
        resp = requests.post(f"{LM_STUDIO_URL}/chat/completions", json=payload, timeout=180)
        resp.raise_for_status()
        content = resp.json()["choices"][0]["message"]["content"].strip()
        print(f"\n[LM OUTPUT]\n{content[:400]}\n")
        return content
    except requests.exceptions.ConnectionError:
        return '{"error":"LM Studio not running"}'
    except Exception as e:
        return f'{{"error":"{str(e)}"}}'

def get_best_meme(idea, mode, extra=None):
    meme_list = "\n".join(f"{i+1}. {t['name']} | {t['format']} | {t['category']}" for i,t in enumerate(DEMO_TRENDS))
    extra_ctx = f"\nExtra context: {extra}" if extra else ""
    system = "You are a viral meme strategist. Output ONE valid JSON object only. No markdown. No explanation. Start with { end with }."
    user = (f'Idea: "{idea}"\nMode: {mode}{extra_ctx}\n\nMeme options:\n{meme_list}\n\n'
            'Return ONLY this JSON:\n{\n  "selected_meme": "exact name",\n  "meme_format": "its format",\n'
            '  "virality_score": 88,\n  "alignment_reason": "one sentence why this fits",\n'
            '  "twist": "one creative unique twist"\n}')
    raw = call_lm(system, user, 0.6)
    data = extract_json(raw)
    if data and "selected_meme" in data:
        for t in DEMO_TRENDS:
            if t["name"].lower() in str(data.get("selected_meme","")).lower():
                data["virality_score"] = t["virality"]; break
        return data
    if mode == "web3": best = max(DEMO_TRENDS, key=lambda x: x["web3_fit"])
    else: best = max(DEMO_TRENDS, key=lambda x: x["virality"])
    return {"selected_meme":best["name"],"meme_format":best["format"],"virality_score":best["virality"],
            "alignment_reason":f"Top trending format for {mode} content.","twist":"Add unexpected zoom at peak moment."}

def generate_influencer_pack(idea, meme_data, niche, content_type):
    system = "You are a top viral content creator. Output ONE valid JSON object only. No markdown. Start with { end with }."
    user = (f'Idea: "{idea}"\nInfluencer niche: {niche}\nContent type: {content_type}\n'
            f'Meme: {meme_data["selected_meme"]}\nTwist: {meme_data["twist"]}\n\n'
            'Return ONLY this JSON:\n{\n'
            '  "script": [{"scene":1,"action":"...","dialogue":"...","meme_placement":"..."},{"scene":2,"action":"...","dialogue":"...","meme_placement":"..."},{"scene":3,"action":"...","dialogue":"...","meme_placement":"..."},{"scene":4,"action":"...","dialogue":"...","meme_placement":"..."}],\n'
            '  "caption": "caption with emojis and hashtags",\n'
            '  "hook_line": "scroll-stopping 3-second opener",\n'
            '  "cta": "call to action line",\n'
            '  "posting_strategy": {"best_time":"...","platforms":["...","..."],"engagement_tip":"..."},\n'
            '  "virality_prediction": {"score":85,"reasoning":"...","risk_factor":"..."},\n'
            '  "trending_sounds": ["sound1","sound2","sound3"],\n'
            '  "collab_idea": "one collab or duet idea to amplify reach"\n'
            '}')
    raw = call_lm(system, user, 0.75)
    data = extract_json(raw)
    if data and "script" in data: return data
    return _influencer_fallback(idea, meme_data, niche, content_type)

def generate_brand_pack(idea, meme_data, brand_category, product_name, content_format):
    system = "You are a world-class brand marketing strategist. Output ONE valid JSON object only. No markdown. Start with { end with }."
    web3_extra = ""
    user = (f'Brand idea: "{idea}"\nBrand category: {brand_category}\nProduct/item: {product_name}\n'
            f'Content format: {content_format}\nMeme: {meme_data["selected_meme"]}\nTwist: {meme_data["twist"]}\n\n'
            'Return ONLY this JSON:\n{\n'
            '  "headline": "punchy ad headline",\n'
            '  "tagline": "memorable brand tagline",\n'
            '  "body_copy": "2-3 sentence ad body copy",\n'
            '  "script": [{"scene":1,"visual":"...","copy":"...","meme_use":"..."},{"scene":2,"visual":"...","copy":"...","meme_use":"..."},{"scene":3,"visual":"...","copy":"...","meme_use":"..."}],\n'
            '  "cta_button": "CTA button text",\n'
            '  "push_notification": {"title":"...","body":"...","emoji":"..."},\n'
            '  "poster_concept": {"layout":"...","hero_image":"...","color_palette":"...","font_mood":"..."},\n'
            '  "caption": "social post caption with emojis and hashtags",\n'
            '  "hook_line": "attention-grabbing opening line",\n'
            '  "posting_strategy": {"best_time":"...","platforms":["...","..."],"engagement_tip":"..."},\n'
            '  "virality_prediction": {"score":85,"reasoning":"...","risk_factor":"..."},\n'
            '  "ab_test_variant": "alternative angle to A/B test against this"\n'
            '}')
    raw = call_lm(system, user, 0.75)
    data = extract_json(raw)
    if data and "headline" in data: return data
    return _brand_fallback(idea, meme_data, brand_category, product_name, content_format)

def generate_web3_pack(idea, meme_data):
    system = "You are a Web3 marketing and meme coin launch expert. Output ONE valid JSON object only. No markdown. Start with { end with }."
    user = (f'Meme coin idea: "{idea}"\nMeme: {meme_data["selected_meme"]}\nTwist: {meme_data["twist"]}\n\n'
            'Return ONLY this JSON:\n{\n'
            '  "coin_name": "creative meme coin name",\n'
            '  "coin_ticker": "TICK",\n'
            '  "launch_narrative": "2-3 sentence origin story",\n'
            '  "community_hook": "explosive rallying line",\n'
            '  "tokenomics_story": "fun narrative about supply/burn/utility",\n'
            '  "twitter_thread": ["tweet1","tweet2","tweet3","tweet4","tweet5"],\n'
            '  "discord_announcement": "full Discord launch announcement",\n'
            '  "meme_roadmap": ["Phase 1: ...","Phase 2: ...","Phase 3: ...","Phase 4: ..."],\n'
            '  "script": [{"scene":1,"action":"...","dialogue":"...","meme_placement":"..."},{"scene":2,"action":"...","dialogue":"...","meme_placement":"..."},{"scene":3,"action":"...","dialogue":"...","meme_placement":"..."}],\n'
            '  "caption": "launch post caption with hashtags",\n'
            '  "hook_line": "viral opener",\n'
            '  "posting_strategy": {"best_time":"...","platforms":["...","..."],"engagement_tip":"..."},\n'
            '  "virality_prediction": {"score":90,"reasoning":"...","risk_factor":"..."}\n'
            '}')
    raw = call_lm(system, user, 0.8)
    data = extract_json(raw)
    if data and "coin_name" in data: return data
    return _web3_fallback(idea, meme_data)

# ── FALLBACKS ────────────────────────────────────────────────────────────────
def _influencer_fallback(idea, meme, niche, ctype):
    mn = meme["selected_meme"]
    return {
        "script":[
            {"scene":1,"action":f"Open on {niche} content setup","dialogue":f"POV: {idea} hits different...","meme_placement":f"'{mn}' text overlay fades in"},
            {"scene":2,"action":"Build tension — show the relatable situation","dialogue":"This is going exactly as planned 😅","meme_placement":"Split screen meme comparison"},
            {"scene":3,"action":"Punchline hits — peak meme moment","dialogue":"And then THIS happened 👇","meme_placement":f"Full-screen {mn} flash — 1.5s"},
            {"scene":4,"action":"Smile, point to caption, CTA","dialogue":"Follow for more real content 🔥","meme_placement":"Meme watermark bottom corner"},
        ],
        "caption":f"Nobody warned me about {idea} 😭💀 #{niche.replace(' ','')} #viral #relatable #fyp",
        "hook_line":f"The moment {idea} hits different... 👀 watch till end",
        "cta":"Follow + share if this is too real 😂",
        "posting_strategy":{"best_time":"Tue–Thu 6–9PM local","platforms":["TikTok","Instagram Reels","YouTube Shorts"],"engagement_tip":"Reply every comment in first 30 min to 10x algorithm reach"},
        "virality_prediction":{"score":meme["virality_score"],"reasoning":"Strong meme-to-topic alignment creates instant shareability.","risk_factor":"Post within 24h — meme trends peak fast."},
        "trending_sounds":["Original audio","Lo-fi beat drop","Viral CapCut sound"],
        "collab_idea":f"Duet with another {niche} creator for 2x audience reach"
    }

def _brand_fallback(idea, meme, cat, prod, fmt):
    mn = meme["selected_meme"]
    return {
        "headline":f"Why settle for less? Get {prod} now.",
        "tagline":f"{prod} — because you deserve the best.",
        "body_copy":f"Tired of the same old {cat} experience? {prod} changes everything. Real quality, real fast, right to you.",
        "script":[
            {"scene":1,"visual":"Hero shot of product","copy":f"You expected ordinary. We deliver {prod}.","meme_use":f"'{mn}' expectation frame"},
            {"scene":2,"visual":"Customer reaction close-up","copy":"The difference is real. The taste is real.","meme_use":"Reality reveal frame"},
            {"scene":3,"visual":"CTA screen with offer","copy":"Order now. First delivery on us.","meme_use":"Meme watermark brand corner"},
        ],
        "cta_button":"Order Now →",
        "push_notification":{"title":f"🔥 {prod} is calling your name","body":"Tap to order in 30 seconds. Free delivery today only!","emoji":"🍽️"},
        "poster_concept":{"layout":"Bold hero left, text right, CTA bottom","hero_image":f"Close-up of {prod} with steam/glow","color_palette":"Deep red + cream + charcoal","font_mood":"Bold display + clean sans"},
        "caption":f"When {idea} hits different 🔥 #{cat.replace(' ','')} #foodie #viral #trending",
        "hook_line":f"This is what {prod} actually looks like at 2AM 👀",
        "posting_strategy":{"best_time":"Fri–Sun 7–10PM","platforms":["Instagram","Zomato/Swiggy Stories","YouTube Shorts"],"engagement_tip":"Pin the first comment with a discount code to drive clicks"},
        "virality_prediction":{"score":meme["virality_score"],"reasoning":"Hunger-trigger content + meme format = high share rate.","risk_factor":"Avoid posting during competitor sale events."},
        "ab_test_variant":f"Test 'customer testimonial' angle vs this meme angle — measure CTR over 48h"
    }

def _web3_fallback(idea, meme):
    return {
        "coin_name":"SleepCoin","coin_ticker":"SLEP",
        "launch_narrative":"Born from the chaos of missed bull runs and 3AM price alerts. SleepCoin is for the degens who refused to wake up — and somehow still made it.",
        "community_hook":"WE SLEPT. WE WOKE. WE MOONED. 🌙",
        "tokenomics_story":"1 billion supply. 50% burned at launch. Every holder who sleeps 8 hours gets bonus tokens. No VCs. No insiders. Just vibes and gains.",
        "twitter_thread":["🚨 Introducing $SLEP — the coin for everyone who slept through the last bull run. Thread 🧵👇","We've all been there. Set the alarm. Snoozed it. Woke up to +800%. $SLEP is for us. 😭","$SLEP tokenomics: 1B supply. 50% burned. Community owns everything. No VC. No presale. Fair launch only. 🔥","The roadmap: Phase 1 - Launch. Phase 2 - Trend. Phase 3 - Everyone who laughed at us starts crying. Phase 4 - We sleep again. 😴","$SLEP launches in 24 hours. Set your alarm this time. CA dropping soon. Follow + RT to wake up rich. 🌙 #SLEP #memecoin #BNBChain"],
        "discord_announcement":"🚀 **$SLEP IS LIVE** 🚀\n\nThe wait is over, degens. SleepCoin has launched.\n\n💤 **1B Supply** | 🔥 **50% Burned** | 🚫 **No VCs**\n\nCA: [Pending]\nDEX: [Pending]\n\nThis is the one you slept on last time. Not today. 👀\n\n@everyone",
        "meme_roadmap":["Phase 1: Launch & trend on Twitter/X","Phase 2: CG/CMC listing + influencer push","Phase 3: 10,000 holders milestone burn event","Phase 4: We all sleep — rich"],
        "script":[
            {"scene":1,"action":"Alarm going off at 5AM — bull market sounds","dialogue":"It's happening again...","meme_placement":"Sleeping Through the Dip meme overlay"},
            {"scene":2,"action":"Check phone — chart is mooning","dialogue":"WHY DIDN'T I BUY $SLEP 😭","meme_placement":"Hide the Pain Harold reaction"},
            {"scene":3,"action":"$SLEP logo reveal","dialogue":"Never again. $SLEP — sleep through nothing. 🌙","meme_placement":"Full screen coin animation"},
        ],
        "caption":"The coin for everyone who slept on the last run 😴🚀 $SLEP launching soon #memecoin #BNBChain #WAGMI",
        "hook_line":"You slept through the last bull run. $SLEP makes sure you never miss again 👀",
        "posting_strategy":{"best_time":"Friday 8PM UTC for max CT engagement","platforms":["Twitter/X","Telegram","Discord"],"engagement_tip":"Drop CA in replies only after 500 RTs — creates FOMO urgency"},
        "virality_prediction":{"score":95,"reasoning":"Relatable FOMO narrative + Web3 native meme = explosive CT sharing.","risk_factor":"Competitor coins may copy the narrative within 48h."}
    }

@app.route("/")
def index(): return render_template("index.html")

@app.route("/api/trends")
def api_trends(): return jsonify({"trends":DEMO_TRENDS,"updated":datetime.now().strftime("%Y-%m-%d %H:%M")})

@app.route("/api/generate", methods=["POST"])
def api_generate():
    d = request.get_json(force=True)
    idea   = d.get("idea","").strip()
    mode   = d.get("mode","influencer")
    if not idea: return jsonify({"error":"Idea is required"}),400

    # Mode-specific params
    niche        = d.get("niche","General")
    content_type = d.get("content_type","Short Video")
    brand_cat    = d.get("brand_category","Food Delivery")
    product_name = d.get("product_name","")
    content_fmt  = d.get("content_format","Social Ad")

    extra = f"brand category: {brand_cat}, product: {product_name}" if mode=="brand" else None
    meme_data    = get_best_meme(idea, mode, extra)

    if mode == "influencer":
        pack = generate_influencer_pack(idea, meme_data, niche, content_type)
    elif mode == "brand":
        pack = generate_brand_pack(idea, meme_data, brand_cat, product_name, content_fmt)
    else:
        pack = generate_web3_pack(idea, meme_data)

    return jsonify({"idea":idea,"mode":mode,"meme":meme_data,"content_pack":pack,
                    "generated_at":datetime.now().strftime("%Y-%m-%d %H:%M:%S")})

@app.route("/api/health")
def health():
    try:
        r = requests.get(f"{LM_STUDIO_URL}/models", timeout=3)
        lm_ok = r.status_code==200
        models = r.json().get("data",[]) if lm_ok else []
    except: lm_ok=False; models=[]
    return jsonify({"status":"ok","lm_studio":lm_ok,"models":models})

if __name__=="__main__":
    print("\n🎯 TrendAlign AI — Starting...")
    print(f"   LM Studio : {LM_STUDIO_URL}")
    print("   App URL   : http://localhost:5000\n")
    app.run(debug=True, host="0.0.0.0", port=5000)
