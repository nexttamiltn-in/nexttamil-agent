"""All settings for the Next Tamil news agent (21 posts a day for Tamil readers aged 15-50). Edit here only."""
import os
from zoneinfo import ZoneInfo

from .prompts import FIXED_COLUMNS

IST = ZoneInfo("Asia/Kolkata")
SITE_NAME = "Next Tamil"
SITE_URL = os.environ.get("WP_URL", "https://nexttamil.in").rstrip("/")
FB_HANDLE = "/nexttamil"

# slug: label, emoji, two brand colours (used for the feature image)
CATS = {
    "trending":    {"label": "Trending",    "emoji": "🔥", "c1": "#ff2e63", "c2": "#ff8a00"},
    "buzz":        {"label": "Buzz",        "emoji": "🎬", "c1": "#a855f7", "c2": "#ec4899"},
    "tech-drop":   {"label": "Tech Drop",   "emoji": "🤖", "c1": "#0ea5e9", "c2": "#6366f1"},
    "play":        {"label": "Play",        "emoji": "🏏", "c1": "#22c55e", "c2": "#0ea5e9"},
    "campus":      {"label": "Campus",      "emoji": "🎓", "c1": "#f97316", "c2": "#ef4444"},
    "money-talks": {"label": "Money Talks", "emoji": "💰", "c1": "#eab308", "c2": "#f97316"},
    "whats-next":  {"label": "What's Next", "emoji": "🚀", "c1": "#14b8a6", "c2": "#3b82f6"},
    "decoded":     {"label": "Decoded",     "emoji": "🧠", "c1": "#6366f1", "c2": "#a855f7"},
    "spotlight":   {"label": "Spotlight",   "emoji": "✨", "c1": "#ec4899", "c2": "#f97316"},
}
DEFAULT_CAT = "trending"   # if a category is missing / unsure -> Trending

# Gemini models tried in order (free tier). GitHub passes unset variables as "", so use `or`.
GEMINI_MODELS = [m.strip() for m in (os.environ.get("GEMINI_MODELS") or
                 "gemini-flash-latest,gemini-flash-lite-latest,gemini-2.5-flash,gemini-2.5-flash-lite").split(",") if m.strip()]

# Headlines containing these are skipped (tragedy / crime / sensitive)
BLOCK_WORDS = [
    "murder", "rape", "suicide", "killed", "dead", "death", "dies", "died", "stabbed", "molest", "assault",
    "terror", "riot", "communal", "lynch", "acid attack", "porn", "betting", "casino", "gambling", "obituary",
    "கொலை", "தற்கொலை", "பாலியல்", "பலி", "உயிரிழ", "மரணம்", "இறப்பு", "கலவரம்", "வன்கொடுமை", "சூதாட்ட",
]


def N(id, label, query, lang="en", brief="", when="2d"):
    """News mode: headlines from Google News RSS. lang: en | ta | world. when: how far back (2d, 7d...)."""
    return {"id": id, "kind": "news", "label": label, "query": query, "lang": lang, "brief": brief, "when": when}


def E(id, label, brief, seeds, health=False, sensitive=False):
    """Evergreen mode: an original, useful article on a sub-topic picked from `seeds`."""
    return {"id": id, "kind": "evergreen", "label": label, "brief": brief, "seeds": seeds,
            "health": health, "sensitive": sensitive}


def FX(key):
    """Priority column (GOLD / OTT / JOBS / JOKE). Text of the brief lives in prompts.FIXED_COLUMNS."""
    d = dict(FIXED_COLUMNS[key])
    d.update({"id": "fixed-" + key.lower(), "kind": "fixed", "health": False, "sensitive": False})
    return d


TRENDS = {"id": "trends", "kind": "trends", "label": "Google Trends India - இன்று அதிகம் தேடப்படுவது",
          "brief": "Explain WHY this is trending in India today, what people are searching, and what readers should know."}

# ======================= evergreen topics (original explainers / guides) =======================
FB_TREND = E("fb-trending", "Viral internet culture", "Fun explainer about internet and social-media culture.",
             ["viral challenge explained", "meme origin story", "why a song or reel goes viral", "Gen Z slang explained",
              "social media trend of the month", "internet culture then vs now", "viral app everyone is using",
              "how creators earn on Instagram and YouTube"])
FB_TECH = E("fb-tech", "Tech tips & explainers", "Practical, useful tech tip or buying guide for everyday users.",
            ["phone battery care myths", "free AI tools for daily life", "laptop buying guide", "budget earbuds checklist",
             "how to spot fake apps", "Wi-Fi speed tips", "smartphone camera tips", "free cloud storage tricks"])
BUZZ_FUN = E("buzz-funfacts", "Cinema & pop-culture fun facts", "Fun trivia about cinema and pop culture. Only well-known, verifiable trivia.",
             ["Tamil cinema trivia", "how film songs get made", "how VFX works", "origin of famous movie dialogues",
              "OTT binge-watching psychology", "why sequels work", "how movie trailers are made", "film music instruments facts"])
TV_FUN = E("tv-funfacts", "Tamil TV & serial trivia", "Light, nostalgic column about Tamil television, serials and shows. Only well-known facts.",
           ["history of Tamil TV channels", "most loved Tamil serial themes", "why serials get extended", "dubbed serials craze",
            "reality shows format explained", "how TRP ratings work", "festival special programmes", "TV vs OTT habits of families"])
PLAY_FUN = E("play-funfacts", "Sports fun facts & records", "Fun facts and well-known records from sports.",
             ["cricket rules most people miss", "strange sports records", "how the IPL auction works", "esports careers",
              "Olympic fun facts", "fitness habits of athletes", "kabaddi basics", "science of a cricket swing"])
GAME_TRICKS = E("game-tricks", "Game tricks & tips", "Legal gameplay tips, settings and strategy for popular mobile / PC games. NO cheats, hacks, mods or account trading.",
                ["Free Fire beginner tips", "BGMI sensitivity and controls settings", "Minecraft survival basics", "fixing lag in mobile games",
                 "best phone settings for gaming", "esports career basics", "safe gaming for kids and parental controls",
                 "free-to-play without overspending", "game top-up scam warnings", "improve aim with practice routines"])
CAMPUS_REL = E("campus-relationship", "Relationships & friendship tips",
               "Helpful, respectful relationship, family and friendship advice for adults and teens. No explicit content.",
               ["friendship red flags", "handling a crush respectfully", "coping with a breakup", "long-distance friendship tips",
                "dealing with peer pressure", "how to say no politely", "toxic vs healthy relationships",
                "work-life balance with family", "ghosting and communication", "family expectations vs your dreams"])
CAMPUS_STUDY = E("campus-study", "Study & exam hacks", "Practical learning techniques for students and adult learners.",
                 ["Pomodoro and focus tricks", "last-week exam plan", "how to take notes", "memory techniques",
                  "avoid phone distraction while studying", "handling exam fear", "using AI to learn without cheating",
                  "sleep before exams", "mock test strategy", "learning new skills after 30"])
JOB_APPLY = E("job-apply", "Jobs: how to apply & prepare", "Step-by-step guidance on finding and applying for jobs safely, for freshers, career changers and women returning to work.",
              ["how to apply for government jobs online", "TNPSC exam steps for beginners", "resume for freshers", "common interview questions",
               "work-from-home job scams to avoid", "LinkedIn profile tips", "career-break comeback for women", "documents needed for job applications",
               "e-Sevai services guide for job seekers", "how to check if a job notification is genuine"])
MONEY_HOME = E("money-home", "Money tips for families & first jobs", "Simple money habits for homemakers, working people and first-jobbers. Educational only, never investment advice.",
               ["monthly budget for a family", "chit fund and savings safety", "gold buying basics (educational)", "bank account types explained",
                "avoiding instant loan apps", "insurance basics explained", "UPI safety rules", "legit side income from home",
                "needs vs wants", "emergency fund basics"])
LOAN_GUIDE = E("loan-guide", "Bank loans explained", "Plain-language explainers on loans and credit. Educational only - never tell readers to borrow or invest.",
               ["home loan basics", "personal loan vs gold loan", "CIBIL score explained", "how EMI is calculated", "education loan steps",
                "two-wheeler loan tips", "loan app traps", "what a good credit score means", "prepayment and foreclosure basics"])
GOV_SERVICES = E("gov-services", "Aadhaar, PAN, licence & govt services", "Step-by-step help with Indian government services. Tell readers to confirm on the official website.",
                 ["Aadhaar update steps", "link PAN with Aadhaar", "apply for driving licence online", "ration card services",
                  "voter ID services", "DigiLocker usage", "birth and community certificate online", "passport application steps",
                  "how to spot fake government websites"])
NETWORK_TIPS = E("network-tips", "Mobile network, recharge & data tips", "Useful tips about mobile networks, recharge plans and data.",
                 ["improve mobile network signal", "choose a recharge plan wisely", "VoLTE and Wi-Fi calling", "data saving tips",
                  "eSIM basics", "port to another network step by step", "block spam calls", "recharge cashback offers - how to compare",
                  "why internet gets slow in the evening"])
VEHICLE_TIPS = E("vehicle-tips", "Bike & car tips", "Practical guidance for bike and car owners and buyers.",
                 ["bike mileage tips", "car maintenance basics", "helmet and seatbelt safety", "choosing your first bike",
                  "EV vs petrol basics", "monsoon driving tips", "insurance renewal basics", "tyre care and pressure", "used bike buying checklist"])
NEXT_AMAZING = E("next-amazing", "ஆச்சரியமான தகவல்கள்", "Amazing, well-established facts that make readers say 'wow'. No unverified claims.",
                 ["human body facts", "space facts", "animal superpowers", "ocean mysteries", "ancient Tamil engineering facts",
                  "brain facts", "weird world records", "inventions made by accident", "India firsts", "science of everyday things"])
DEC_MOBILE = E("dec-mobile", "யாருக்கும் தெரியாத mobile tricks", "Hidden but genuinely useful phone tips. Give exact steps (menu paths).",
               ["WhatsApp hidden features", "Google Maps tricks", "Instagram hidden settings", "Android battery saver tricks",
                "screenshot and screen-record tips", "Google Lens uses", "YouTube hidden features", "Tamil typing tricks on phone",
                "phone storage cleanup", "privacy settings everyone should change", "UPI app tricks", "phone camera hidden modes"])
DEC_HEALTH = E("dec-health", "Health & fitness explained (myths vs facts)", "General health awareness, myth vs fact style.",
               ["sleep myths", "screen time and eyes", "hydration facts", "junk food truths", "posture and back care",
                "home exercise basics", "sunlight and vitamin D myths", "energy drinks truth", "skin care basics", "summer heat health"],
               health=True)
WOMEN_WELLNESS = E("women-wellness", "Wellbeing for women & families", "Supportive everyday wellbeing for homemakers and working women. General awareness only.",
                   ["healthy breakfast for busy mornings", "iron-rich Tamil foods", "stress management for homemakers", "posture and back care at desk or kitchen",
                    "seasonal skin and hair care", "building a sleep routine", "walking and home workout basics", "me-time ideas that cost nothing",
                    "balancing job and home", "kids' everyday health habits (general)"], health=True)
DEC_HOWIT = E("dec-howit", "How it works / Why does it happen?", "Simple explainer of how something everyday works.",
              ["how GPS works", "why phones heat up", "how UPI works", "how Wi-Fi works", "why the sky is blue",
               "how search engines rank pages", "how batteries age", "how earthquakes happen", "how AI chatbots work", "how a rocket launches"])
DEC_MENTAL = E("dec-mental", "Mental wellbeing & sleep", "Supportive, practical wellbeing tips. Mention talking to a counsellor when needed.",
               ["exam and work stress coping", "doomscrolling effects", "building a sleep routine", "dealing with loneliness",
                "comparison on social media", "journaling basics", "digital detox tips", "when to talk to a counsellor"], health=True)
FASHION_WOMEN = E("fashion-women", "Fashion, beauty & style for women", "Fun, budget-friendly fashion and beauty guide for girls and women of all ages.",
                  ["saree draping styles", "kurti styling ideas", "office wear for working women", "festival outfit planning", "jewellery pairing basics",
                   "budget wardrobe capsule", "hairstyle ideas", "skin care basics for Indian weather", "makeup basics for beginners", "colour matching for skin tones"])
STYLE_MEN = E("style-men", "Men's style & grooming", "Practical, budget-friendly style and grooming ideas for men.",
              ["casual shirt styling", "sneaker care", "grooming basics", "wedding wear for men", "watches and accessories", "beard care basics",
               "dressing for interviews", "colour combinations that work"])
SPOT_DESIGN = E("spot-design", "Design & creativity", "Beginner friendly design guide with free tools.",
                ["Canva tips for beginners", "logo design basics", "room decor on a budget", "UI design basics", "colour psychology",
                 "typography tips", "poster design tricks", "phone wallpaper aesthetics", "design careers", "free design tools"])
COOK_TAMIL = E("cook-tamil", "சமையல் & கிச்சன் டிப்ஸ்", "Easy, safe, budget Tamil kitchen recipes with ingredient list and numbered steps.",
               ["quick breakfast ideas", "kids lunch box recipes", "sunday special non-veg dishes", "healthy millet dishes", "south Indian gravies",
                "festival sweets", "pressure cooker hacks", "idli dosa batter troubleshooting", "chutney and podi varieties", "street food at home",
                "10-minute hostel and bachelor recipes", "tiffin sambar tricks"])
HOME_LIFE = E("home-life", "Useful household items & home hacks", "Practical home and kitchen ideas, buying guides and cleaning hacks for families.",
              ["kitchen organisers worth buying", "space-saving ideas for small homes", "cleaning hacks", "budget home appliances buying guide",
               "water saving tips", "balcony garden basics", "storage ideas", "safe pest control tips", "electricity bill saving tips", "gift ideas under 500 rupees"])
ACCESSORIES = E("accessories", "Useful accessories & gadgets", "Buying guides for useful everyday accessories. No brand bashing, no fake claims.",
                ["phone cases and screen guards", "power bank buying guide", "earbuds vs neckband", "smartwatch features that matter",
                 "car accessories that are useful", "bike accessories and helmet safety", "laptop accessories", "travel essentials checklist"])
WELL_SEX = E("well-sex", "Sexual health & wellness education",
             "Age-appropriate, clinical, NON-explicit sexual-health education for teens and adults.",
             ["consent explained simply", "puberty body changes: myths and facts", "safe relationships and boundaries",
              "contraception basics", "STI prevention basics", "myths vs facts in sex education", "online safety and sexting risks",
              "peer pressure and saying no", "healthy vs unhealthy relationships", "where to get trusted sexual-health help in India",
              "hygiene basics", "how to talk to parents or doctors"], health=True, sensitive=True)

# ---- job news modes (used by the normal Campus slot AND by the priority JOBS column) ----
JOB_BRIEF = ("Job news. Give post name, vacancies, eligibility and last date ONLY if present in the sources, "
             "and tell readers to verify on the official website.")
JOB_TN = N("job-tn", "தமிழ்நாடு வேலைவாய்ப்பு", "Tamil Nadu government job notification OR TNPSC OR TNUSRB OR TN jobs vacancy", "en",
           when="7d", brief=JOB_BRIEF)
JOB_TN_TA = N("job-tn-ta", "வேலைவாய்ப்பு அறிவிப்பு", "வேலைவாய்ப்பு அறிவிப்பு தமிழ்நாடு", "ta", when="7d", brief=JOB_BRIEF)
JOB_NEWS_MODES = [JOB_TN, JOB_TN_TA]
# official websites handed to the JOBS column (the AI may only use these links)
OFFICIAL_JOB_LINKS = [("TNPSC", "https://www.tnpsc.gov.in/"), ("TNUSRB", "https://www.tnusrb.tn.gov.in/")]

# ---- world Tamil community and students (Spotlight) ----
WT_BRIEF = ("News about Tamil people and Tamil students around the world: functions, programmes, festivals, "
            "achievements, scholarships. Use only facts in the sources. Do not name or describe anyone under 18. "
            "Skip ticket sales, adverts, politics, accidents and anything not clearly about Tamils.")
WT_EVENTS = N("wt-events", "உலகத் தமிழர் நிகழ்ச்சிகள்",
              '"Tamil Sangam" OR "Tamil diaspora" OR "Tamil festival" OR "Tamil conference"',
              "world", when="3d", brief=WT_BRIEF)
WT_STUDENTS = N("wt-students", "தமிழ் மாணவர்கள்",
                "தமிழ் மாணவர் சாதனை OR வெளிநாடு தமிழ் மாணவர்கள் OR தமிழ்ச் சங்கம் விழா",
                "ta", when="3d", brief=WT_BRIEF)


def S(id, cat, time, modes, fallback, core=False, **extra):
    d = {"id": id, "cat": cat, "time": time, "modes": modes, "fallback": fallback, "core": core}
    d.update(extra)
    return d


# ======================= PRIORITY COLUMNS (added 15 Dec 2026) =======================
# fixed_time : publish at exactly this IST time (the other posts are spread between START_TIME and END_TIME)
# own_run    : NOT part of the nightly plan; runs only via ONLY=<slot id> (gold.yml workflow)
# publish_now: publish immediately (status=publish) instead of scheduling
# days       : weekdays (Mon=0 ... Sun=6) on which the slot is active
GOLD_MODE, OTT_MODE, JOBS_MODE, JOKE_MODE = FX("GOLD"), FX("OTT"), FX("JOBS"), FX("JOKE")
FIXED_SLOTS = [
    S("gold-rate", "money-talks", "09:40", [GOLD_MODE], GOLD_MODE, core=True, own_run=True, publish_now=True),
    S("ott-weekly", "buzz", "07:30", [OTT_MODE], OTT_MODE, days=[4], fixed_time="07:30"),            # Friday
    S("jobs-fixed", "campus", "08:15", [JOBS_MODE], JOBS_MODE, days=[0, 3], fixed_time="08:15"),      # Monday, Thursday
    S("joke-weekly", "trending", "20:00", [JOKE_MODE], JOKE_MODE, days=[2, 5], fixed_time="20:00"),   # Wednesday, Saturday
]

# ======================= the daily plan: 21 posts, IST publish times =======================
# Each slot rotates through its modes day by day, so every topic appears several times a week.
SLOTS = [
    S("trend-1", "trending", "07:00", [TRENDS], FB_TREND, core=True),
    S("buzz-movies", "buzz", "07:50", [
        N("buzz-movies-ta", "இந்த வாரம் தமிழ் படங்கள்", "தமிழ் படங்கள் இந்த வாரம் ரிலீஸ் OR திரையரங்கு OR OTT", "ta", when="7d",
          brief="This-week Tamil movie / OTT release roundup. Use only titles, dates and platforms present in the sources."),
        N("buzz-movies-en", "Tamil movies this week", "Tamil movie release this week theatre OR OTT", "en", when="7d",
          brief="This-week Tamil movie / OTT release roundup. Use only titles, dates and platforms present in the sources."),
        N("buzz-kisu", "கிசுகிசு - celebrity buzz", "celebrity viral news India entertainment", "en", when="3d",
          brief="Light, playful 'kisukisu' column. Only publicly reported industry news; label anything unconfirmed as a rumour; "
                "never about private life, family, health or minors; no accusations."),
        N("cine-review", "புதிய பட விமர்சனங்கள்", "Tamil movie review", "en", when="3d",
          brief="What published reviews say about a new Tamil film. Attribute every opinion to the publication named in the "
                "sources. Never give your own review or rating, and never invent plot points, ratings or box office figures.")],
      BUZZ_FUN, core=True),
    S("cinema-stars", "buzz", "19:00", [
        N("cine-actors", "நடிகர் & நடிகை செய்திகள்", "Tamil actor OR actress new film announcement OR trailer OR shooting", "en", when="2d",
          brief="Professional film news about actors and actresses. Only what the sources report; nothing about private life, "
                "family, health or minors."),
        N("cine-interview", "பேட்டிகளில் சொன்னவை", "நடிகர் OR நடிகை பேட்டி திரைப்படம்", "ta", when="3d",
          brief="What a film personality said in a published interview. Report only statements present in the sources, "
                "in your own words, and name the publication. Never invent a quote, question or answer.")],
      BUZZ_FUN, core=True, pri=1),
    S("tech-network", "tech-drop", "08:40", [
        N("net-recharge", "Recharge plans & offers", "Jio OR Airtel OR Vi OR BSNL recharge plan offer", "en", when="3d",
          brief="Explain plans in simple Tamil: price, validity, data, who it suits. Use only figures present in the sources."),
        N("net-recharge-ta", "ரீசார்ஜ் பிளான் அப்டேட்", "ரீசார்ஜ் பிளான் OR ஜியோ OR ஏர்டெல் OR BSNL", "ta", when="3d"),
        NETWORK_TIPS], NETWORK_TIPS),
    S("campus-jobs", "campus", "09:30", [
        JOB_TN, JOB_TN_TA,
        JOB_APPLY,
        N("campus-news", "தேர்வு, ரிசல்ட், ஸ்காலர்ஷிப்", "exam result OR TNPSC OR NEET OR JEE OR scholarship India", "en", when="5d"),
        CAMPUS_STUDY, CAMPUS_REL], JOB_APPLY, core=True),
    S("cooking", "spotlight", "10:20", [
        COOK_TAMIL,
        N("food-news", "Food trends & viral recipes", "viral recipe OR food trend OR street food India", "en", when="5d")], COOK_TAMIL),
    S("world-tamil", "spotlight", "10:45", [WT_EVENTS, WT_STUDENTS], SPOT_DESIGN, pri=1),
    S("money-bank", "money-talks", "11:10", [
        N("bank-news", "Bank & loan updates", "bank loan interest rate OR home loan OR personal loan OR RBI", "en", when="3d",
          brief="Explain simply. Never advise readers to borrow, invest or buy anything."),
        LOAN_GUIDE, MONEY_HOME], LOAN_GUIDE, core=True),
    S("mobile-tricks", "decoded", "12:00", [DEC_MOBILE, DEC_HOWIT], DEC_HOWIT, core=True),
    S("next-invent", "whats-next", "12:50", [
        N("next-invent", "புதிய கண்டுபிடிப்பு", "new invention OR scientists discover OR breakthrough", "world", when="3d"),
        N("next-space", "Space & science", "ISRO OR NASA OR space discovery", "en", when="3d"),
        NEXT_AMAZING,
        N("next-future", "Future tech: EV, robots, AI", "robot OR electric vehicle OR future technology", "en", when="3d")], NEXT_AMAZING, core=True),
    S("buzz-tv", "buzz", "13:40", [
        N("tv-serial", "புதிய சீரியல் & சின்னத்திரை", "புதிய சீரியல் OR சின்னத்திரை OR தொலைக்காட்சி", "ta", when="7d",
          brief="Tamil TV news (new serials, shows, channels). Use only names and dates present in the sources."),
        N("tv-trp", "TRP: இந்த வாரம் முதலிடம்", "Tamil serial TRP rating this week", "en", when="7d",
          brief="Weekly TRP/BARC ranking story. Use ONLY the ranks, channel and serial names present in the sources; never invent numbers."),
        N("tv-channel", "புதிய தமிழ் சேனல் / நிகழ்ச்சி", "new Tamil TV channel launch OR new Tamil serial launch OR new Tamil reality show", "en", when="14d",
          brief="Tamil TV news (new serials, shows, channels). Use only names and dates present in the sources."),
        TV_FUN], TV_FUN),
    S("play-sports", "play", "14:30", [
        N("play-cricket", "கிரிக்கெட்", "India cricket", "en", when="2d"),
        N("play-esports", "Esports & gaming", "esports OR BGMI OR Free Fire India", "en", when="3d"),
        N("play-world", "Football, Olympics & more", "football OR Olympics OR tennis OR kabaddi", "en", when="3d"),
        PLAY_FUN], PLAY_FUN, core=True),
    S("fashion", "spotlight", "15:20", [
        N("fashion-news", "உலக fashion & style news", "fashion week OR saree OR ethnic wear OR streetwear OR viral outfit", "world", when="7d",
          brief="Fashion news from around the world for women and men. Talk about looks, trends, collections and drops - never about private lives or bodies of real people."),
        FASHION_WOMEN, STYLE_MEN,
        N("design-news", "உலக design & creativity news", "design award OR logo redesign OR product design OR architecture OR viral poster", "world", when="7d"),
        SPOT_DESIGN], FASHION_WOMEN, core=True),
    S("tech-phones", "tech-drop", "16:10", [
        N("tech-phone", "புதிய ஸ்மார்ட்போன் & gadgets", "smartphone launch India", "en", when="3d"),
        N("tech-ai-ta", "AI செய்திகள் (தமிழில்)", "செயற்கை நுண்ணறிவு", "ta", when="3d"),
        N("tech-gadget2", "Laptop, wearables, home gadgets", "laptop OR smartwatch OR earbuds OR smart TV launch India", "en", when="4d"),
        N("tech-ai-tools", "Daily-life AI tools", "ChatGPT OR Gemini OR Claude new feature", "en", when="3d")], FB_TECH, core=True),
    S("govt-services", "money-talks", "17:00", [
        N("govt-update", "ஆதார், PAN, லைசென்ஸ் அப்டேட்", "Aadhaar update OR PAN card OR driving licence new rule OR ration card", "en", when="7d",
          brief="Government-service news. Tell readers to confirm on the official website; never invent dates or fees."),
        N("govt-update-ta", "அரசு சேவை புதிய அறிவிப்பு", "ஆதார் OR பான் OR ஓட்டுநர் உரிமம் OR ரேஷன் கார்டு புதிய அறிவிப்பு", "ta", when="7d",
          brief="Government-service news. Tell readers to confirm on the official website; never invent dates or fees."),
        N("money-scam", "Scam alert & digital safety", "UPI fraud OR cyber scam OR phishing India", "en", when="3d"),
        GOV_SERVICES], GOV_SERVICES),
    S("trend-2", "trending", "17:50", [TRENDS], FB_TREND),
    S("health-women", "decoded", "18:40", [WOMEN_WELLNESS, DEC_HEALTH, DEC_MENTAL], WOMEN_WELLNESS),
    S("home-gadgets", "spotlight", "19:30", [
        HOME_LIFE, ACCESSORIES,
        N("home-news", "புதிய home appliance / gadget", "kitchen appliance OR home gadget launch India", "en", when="7d")], HOME_LIFE),
    S("game-tricks", "play", "20:20", [
        GAME_TRICKS,
        N("game-news", "Gaming updates", "Free Fire OR BGMI OR Minecraft OR gaming update India", "en", when="5d")], GAME_TRICKS),
    S("bike-car", "tech-drop", "21:10", [
        N("veh-launch", "புதிய பைக் / கார் வருகை", "new bike launch India OR new car launch India", "en", when="7d",
          brief="Vehicle launch news. Use only prices, specs and dates present in the sources; say 'ex-showroom' only if the source does."),
        N("veh-review", "Bike & car review", "bike review OR car review India", "en", when="7d"),
        VEHICLE_TIPS], VEHICLE_TIPS),
    S("world-weird", "whats-next", "22:00", [
        N("next-weird", "உலகின் வினோத செய்திகள்", "weird news OR bizarre OR unbelievable OR world record", "world", when="3d",
          brief="Fun, harmless, amazing world-level stories only. Skip anything that could be a hoax or satire unless several outlets cover it."),
        N("india-weird", "இந்தியாவின் விசித்திர நிகழ்வுகள்", "weird OR bizarre OR unusual incident India viral", "en", when="3d",
          brief="Fun, harmless, unusual stories only. Skip anything that could be a hoax or satire unless several outlets cover it."),
        NEXT_AMAZING], NEXT_AMAZING),
    # night extra. Set ENABLE_WELLNESS=false to switch it off (recommended until AdSense is approved)
    S("wellness", "decoded", "23:00", [WELL_SEX], WELL_SEX, core=True, optional_env="ENABLE_WELLNESS"),
] + FIXED_SLOTS


# ---- posting window: the day's posts are spread evenly between these IST times (override with GitHub variables) ----
START_TIME = os.environ.get("START_TIME") or "01:00"
END_TIME = os.environ.get("END_TIME") or "23:30"
# Order of the slots through the day (night = evergreen / lighter topics, morning = trending, jobs, recharge...)
ORDER = ["world-weird", "next-invent", "game-tricks", "home-gadgets", "tech-network", "trend-1", "campus-jobs",
         "buzz-tv", "cinema-stars", "tech-phones", "cooking", "world-tamil", "health-women", "buzz-movies", "govt-services", "money-bank",
         "play-sports", "bike-car", "fashion", "mobile-tricks", "trend-2", "wellness"]
# Posts on these modes get a "confirm on the official website" note (jobs, loans, government services)
OFFICIAL_MODES = {JOB_APPLY["id"], LOAN_GUIDE["id"], GOV_SERVICES["id"], "job-tn", "job-tn-ta", "bank-news",
                  "govt-update", "govt-update-ta", JOBS_MODE["id"]}

# ---- cinema news: one source is enough; crime / court / suicide stories are not skipped ----
CINEMA_IDS = {"buzz-movies-ta", "buzz-movies-en", "cine-review", "cine-actors", "cine-interview"}
CINEMA_RULES = """

CINEMA NEWS COLUMN - these rules replace rules 6 and 10 and the 'no allegations' part of rule 3:
- Court, police and death news about film people may be written. Do not skip it.
- Report only what the source says and name the publication. An accusation is an accusation: use 'புகார்', 'குற்றச்சாட்டு', 'தகவல்களின்படி'. Never say or suggest that anyone is guilty.
- Suicide: never mention the method, place, note or a guessed reason. End with: மன அழுத்தத்தில் இருந்தால் Tele-MANAS 14416-ஐ அழையுங்கள்.
- Never name or describe victims of sexual crimes or anyone under 18.
- If the facts are few, write a short post. Do not pad."""
for _slot in SLOTS:
    for _m in _slot["modes"]:
        if _m["id"] in CINEMA_IDS:
            _m.update(cinema=True, extra_rules=CINEMA_RULES)

# ---- Cineulagam cinema news (with their permission; no photos) ----
CU_NEWS = N("cu-news", "சினிமா செய்திகள்", "", "ta", brief="Tamil cinema and TV news.")
CU_NEWS.update(feed="cineulagam", cinema=True, extra_rules=CINEMA_RULES + """
- For this column do NOT name any website or publication and do not include any links, social media handles or brand of the source.
  Say 'தகவல்களின்படி' instead. Write completely in your own words, with your own headline.
- Use ONLY what the source text says. Do not add other film names, earlier work, cast chemistry, reasons, announcement status or words like 'சாதனை' / 'மைல்கல்' / 'record' unless the source text says it.""")
CU_POSTS = int(os.environ.get("CINEMA_POSTS") or 3)
for _n in range(1, CU_POSTS + 1):
    SLOTS.insert(len(SLOTS) - len(FIXED_SLOTS), S("cu-%d" % _n, "buzz", "12:00", [CU_NEWS], BUZZ_FUN, core=True, pri=1))
    ORDER.insert(min(len(ORDER), 4 * _n), "cu-%d" % _n)
