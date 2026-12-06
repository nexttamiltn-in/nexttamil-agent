"""All settings for the Next Tamil youth news agent. Edit here, nothing else needs touching."""
import os
from zoneinfo import ZoneInfo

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

# Gemini models tried in order (free tier). Override with the GEMINI_MODELS variable.
# NOTE: GitHub passes unset variables as an EMPTY string, so use `or` (not a default argument)
GEMINI_MODELS = [m.strip() for m in (os.environ.get("GEMINI_MODELS") or
                 "gemini-flash-latest,gemini-flash-lite-latest,gemini-2.5-flash,gemini-2.5-flash-lite").split(",") if m.strip()]

# Headlines containing these are skipped (tragedy / crime / sensitive) - safer for AdSense & readers
BLOCK_WORDS = [
    "murder", "rape", "suicide", "killed", "dead", "death", "dies", "died", "stabbed", "molest", "assault",
    "terror", "riot", "communal", "lynch", "acid attack", "porn", "betting", "casino", "gambling", "obituary",
    "கொலை", "தற்கொலை", "பாலியல்", "பலி", "உயிரிழ", "மரணம்", "இறப்பு", "கலவரம்", "வன்கொடுமை", "சூதாட்ட",
]


def N(id, label, query, lang="en", brief=""):
    return {"id": id, "kind": "news", "label": label, "query": query, "lang": lang, "brief": brief}


def E(id, label, brief, seeds, health=False, sensitive=False):
    return {"id": id, "kind": "evergreen", "label": label, "brief": brief, "seeds": seeds,
            "health": health, "sensitive": sensitive}


TRENDS = {"id": "trends", "kind": "trends", "label": "Google Trends India - இன்று அதிகம் தேடப்படுவது",
          "brief": "Explain WHY this is trending in India today, what people are searching, and what readers should know."}

# ---------- evergreen modes (original explainers, no source needed) ----------
FB_TREND = E("fb-trending", "Viral internet culture",
             "Fun explainer about internet / social-media culture that Gen Z loves.",
             ["viral challenge explained", "meme origin story", "why a song or reel goes viral", "Gen Z slang explained",
              "social media trend of the month", "internet culture then vs now", "viral app everyone is using",
              "how creators earn on Instagram and YouTube"])
FB_TECH = E("fb-tech", "Tech tips & explainers", "Practical, useful tech tip or buying guide for students.",
            ["phone battery care myths", "free AI tools for students", "laptop buying guide for college",
             "budget earbuds checklist", "how to spot fake apps", "Wi-Fi speed tips", "smartphone camera tips",
             "free cloud storage tricks"])
BUZZ_FUN = E("buzz-funfacts", "Cinema & pop-culture fun facts", "Fun trivia column about cinema and pop culture. Only well-known, verifiable trivia.",
             ["Tamil cinema trivia", "how film songs get made", "how VFX works", "origin of famous movie dialogues",
              "OTT binge-watching psychology", "why sequels work", "how movie trailers are made", "film music instruments facts"])
PLAY_FUN = E("play-funfacts", "Sports fun facts & records", "Fun facts and well-known records from sports.",
             ["cricket rules most people miss", "strange sports records", "how the IPL auction works", "esports careers",
              "Olympic fun facts", "fitness habits of athletes", "kabaddi basics", "science of a cricket swing"])
CAMPUS_REL = E("campus-relationship", "Relationship & friendship tips",
               "Helpful, respectful relationship / friendship advice for 15-25 year olds. No explicit content.",
               ["friendship red flags", "how to handle a crush respectfully", "coping with a breakup", "long-distance friendship tips",
                "dealing with peer pressure", "how to say no politely", "toxic vs healthy relationships",
                "making new friends in college", "ghosting and communication", "family expectations vs your dreams"])
CAMPUS_STUDY = E("campus-study", "Study & exam hacks", "Practical study techniques that actually work.",
                 ["Pomodoro and focus tricks", "last-week exam plan", "how to take notes", "memory techniques",
                  "avoid phone distraction while studying", "group study rules", "handling exam fear",
                  "using AI to learn without cheating", "sleep before exams", "mock test strategy"])
CAMPUS_CAREER = E("campus-career", "College life & career for freshers", "Career and college life guidance for students.",
                  ["first internship tips", "LinkedIn profile for freshers", "skills that pay well", "resume mistakes",
                   "freelancing basics for students", "hostel life survival", "choosing a degree after 12th",
                   "public speaking confidence", "government exam preparation basics", "portfolio project ideas"])
MONEY_STUDENT = E("money-student", "Money tips for students & first jobs", "Simple money habits. Educational only, never investment advice.",
                  ["50-30-20 rule for pocket money", "UPI safety rules", "how to save for a phone", "credit card traps",
                   "first salary planning", "emergency fund basics", "student discounts", "how inflation affects you",
                   "avoiding instant loan apps", "needs vs wants"])
MONEY_SIDE = E("money-sidehustle", "Side hustles & skills to earn", "Legal, realistic ways students can earn. No get-rich-quick claims.",
               ["freelancing skills", "selling handmade items online", "YouTube earning basics", "content writing gigs",
                "photo editing gigs", "online tutoring", "stock photography", "digital skills with demand"])
NEXT_AMAZING = E("next-amazing", "ஆச்சரியமான தகவல்கள்", "Amazing, well-established facts that make readers say 'wow'. No unverified claims.",
                 ["human body facts", "space facts", "animal superpowers", "ocean mysteries", "ancient Tamil engineering facts",
                  "brain facts", "weird world records", "inventions made by accident", "India firsts", "science of everyday things"])
DEC_MOBILE = E("dec-mobile", "யாருக்கும் தெரியாத mobile tips", "Hidden but genuinely useful phone tips. Give exact steps (menu paths).",
               ["WhatsApp hidden features", "Google Maps tricks", "Instagram hidden settings", "Android battery saver tricks",
                "screenshot and screen-record tips", "Google Lens uses", "YouTube hidden features", "Tamil typing tricks on phone",
                "phone storage cleanup", "privacy settings everyone should change", "UPI app tricks", "phone camera hidden modes"])
DEC_HEALTH = E("dec-health", "Health & fitness explained (myths vs facts)", "General health awareness for students, myth vs fact style.",
               ["sleep myths", "screen time and eyes", "hydration facts", "junk food truths", "posture for students",
                "home exercise basics", "sunlight and vitamin D myths", "energy drinks truth", "skin care basics",
                "summer heat health"], health=True)
DEC_HOWIT = E("dec-howit", "How it works / Why does it happen?", "Simple explainer of how something everyday works.",
              ["how GPS works", "why phones heat up", "how UPI works", "how Wi-Fi works", "why the sky is blue",
               "how search engines rank pages", "how batteries age", "how earthquakes happen", "how AI chatbots work",
               "how a rocket launches"])
DEC_MENTAL = E("dec-mental", "Mental wellbeing & sleep for students", "Supportive, practical wellbeing tips. Mention talking to a counsellor when needed.",
               ["exam stress coping", "doomscrolling effects", "building a sleep routine", "dealing with loneliness",
                "comparison on social media", "journaling basics", "digital detox tips", "when to talk to a counsellor"],
               health=True)
SPOT_FASHION = E("spot-fashion", "Fashion & style", "Fun, budget-friendly fashion and style guide for students.",
                 ["college outfit ideas", "sneaker care", "budget fashion hacks", "festival outfit ideas", "colour matching basics",
                  "thrift shopping tips", "hairstyle trends", "accessories on a budget", "traditional meets modern looks",
                  "fashion mistakes to avoid"])
SPOT_DESIGN = E("spot-design", "Design & creativity", "Beginner friendly design guide with free tools.",
                ["Canva tips for beginners", "logo design basics", "room decor on a budget", "UI design basics", "colour psychology",
                 "typography tips", "poster design tricks", "phone wallpaper aesthetics", "design careers", "free design tools"])
SPOT_COOK = E("spot-cooking", "Cooking & food", "Easy, safe, budget recipes with ingredient list and steps.",
              ["10-minute hostel recipes", "street-food style at home", "egg recipes variety", "quick healthy snacks",
               "instant noodles upgrade ideas", "millet recipes", "budget biryani hacks", "smoothies and shakes", "chutney varieties",
               "cooking mistakes beginners make"])
WELL_SEX = E("well-sex", "Sexual health & wellness education",
             "Age-appropriate, clinical, NON-explicit sexual-health education for teens and young adults.",
             ["consent explained simply", "puberty body changes: myths and facts", "safe relationships and boundaries",
              "contraception basics", "STI prevention basics", "myths vs facts in sex education",
              "online safety and sexting risks", "peer pressure and saying no", "healthy vs unhealthy relationships",
              "where to get trusted sexual-health help in India", "hygiene basics", "how to talk to parents or doctors"],
             health=True, sensitive=True)

# ---------- the daily plan: 9 categories x 1 post + 1 extra at night = 10 posts ----------
# 'time' is IST publish time. Mode rotates daily so topics stay fresh.
SLOTS = [
    {"id": "trending", "cat": "trending", "time": "07:30", "modes": [TRENDS], "fallback": FB_TREND},
    {"id": "buzz", "cat": "buzz", "time": "09:00", "fallback": BUZZ_FUN, "modes": [
        N("buzz-tamil-cinema", "தமிழ் சினிமா பரபரப்பு", "தமிழ் சினிமா", "ta"),
        N("buzz-ott", "OTT & புதிய ரிலீஸ்", "OTT release this week Tamil OR Netflix India"),
        N("buzz-kisu", "கிசுகிசு - celebrity buzz", "celebrity viral news India entertainment",
          brief="Light, playful 'kisukisu' column. Only publicly reported industry news; label anything unconfirmed as a rumour; "
                "never about private life, family, health or minors; no accusations."),
        BUZZ_FUN]},
    {"id": "tech-drop", "cat": "tech-drop", "time": "10:30", "fallback": FB_TECH, "modes": [
        N("tech-phone", "புதிய ஸ்மார்ட்போன் & gadgets", "smartphone launch India"),
        N("tech-ai-ta", "AI செய்திகள் (தமிழில்)", "செயற்கை நுண்ணறிவு", "ta"),
        N("tech-gadget2", "Laptop, wearables, gaming gadgets", "laptop OR smartwatch OR earbuds launch India"),
        N("tech-ai-tools", "மாணவர்களுக்கான AI tools", "ChatGPT OR Gemini OR Claude new feature")]},
    {"id": "play", "cat": "play", "time": "12:00", "fallback": PLAY_FUN, "modes": [
        N("play-cricket", "கிரிக்கெட்", "India cricket"),
        N("play-esports", "Esports & gaming", "esports OR BGMI OR Free Fire India"),
        N("play-world", "Football, Olympics & more", "football OR Olympics OR tennis OR kabaddi"),
        PLAY_FUN]},
    {"id": "campus", "cat": "campus", "time": "13:30", "fallback": CAMPUS_STUDY, "modes": [
        CAMPUS_REL, CAMPUS_STUDY, CAMPUS_CAREER,
        N("campus-news", "தேர்வு, ரிசல்ட், ஸ்காலர்ஷிப்", "scholarship OR NEET OR JEE OR TNPSC OR Anna University students")]},
    {"id": "money-talks", "cat": "money-talks", "time": "15:00", "fallback": MONEY_STUDENT, "modes": [
        MONEY_STUDENT,
        N("money-scam", "Scam alert & digital safety", "UPI fraud OR cyber scam OR phishing India"),
        N("money-news", "பண செய்திகள் - எளிமையாக", "RBI OR UPI OR gold price OR petrol price India"),
        MONEY_SIDE]},
    {"id": "whats-next", "cat": "whats-next", "time": "16:30", "fallback": NEXT_AMAZING, "modes": [
        N("next-space", "Space & science", "ISRO OR NASA OR space discovery"),
        NEXT_AMAZING,
        N("next-future", "Future tech: EV, robots, AI", "robot OR electric vehicle OR future technology"),
        N("next-world-fun", "உலகின் வினோத செய்திகள்", "weird news OR bizarre OR unbelievable OR world record OR amazing discovery", "world",
          brief="Fun, harmless, amazing world-level stories only. Skip anything that could be a hoax or satire unless several outlets cover it.")]},
    {"id": "decoded", "cat": "decoded", "time": "18:00", "fallback": DEC_HOWIT, "modes": [
        DEC_MOBILE, DEC_HEALTH, DEC_HOWIT, DEC_MENTAL]},
    {"id": "spotlight", "cat": "spotlight", "time": "19:30", "fallback": SPOT_FASHION, "modes": [
        N("spot-india-weird", "இந்தியாவின் விசித்திர நிகழ்வுகள்", "weird OR bizarre OR unusual incident India viral"),
        N("spot-fashion-news", "உலக fashion & style news", "fashion week OR sneaker release OR viral outfit OR streetwear trend", "world",
          brief="Fashion news from around the world. Talk about looks, trends, collections and drops - never about private lives or bodies of real people."),
        N("spot-design-news", "உலக design & creativity news", "design award OR logo redesign OR product design OR architecture OR viral poster", "world"),
        SPOT_COOK, SPOT_FASHION, SPOT_DESIGN]},
    # extra post at night. Set ENABLE_WELLNESS=false to switch it off (recommended until AdSense is approved)
    {"id": "wellness", "cat": "decoded", "time": "23:00", "fallback": WELL_SEX, "modes": [WELL_SEX],
     "optional_env": "ENABLE_WELLNESS"},
]
