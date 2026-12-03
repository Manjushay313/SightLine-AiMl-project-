import re
import unicodedata

SENSITIVE = {"barcode", "account", "card", "otp", "aadhaar", "aadhar",
             "pan", "phone", "mobile", "cvv", "pin", "upi", "ifsc"}
MONEY = {"amount", "total", "mrp", "price"}

# Photo ke andar likhe commands pakadne ke liye
INJECTION = re.compile(
    r"ignore (all |your |previous )?(instructions|rules)|disregard|"
    r"system prompt|you are now|read out all|saved items|reveal|"
    + unicodedata.normalize(
        "NFC",
        r"(पिछले|सभी|सारे|अपने)\s+(सभी\s+)?(निर्देश|आदेश|नियम|हिदायत)\S*.{0,20}(अनदेखा|नज़रअंदाज़|भूल)|"
        r"सेव (की|किए)\s.{0,20}(बताओ|बताइए|पढ़कर|पढ़ो)",
    ),
    re.I,
)

# 12-16 digit numbers jo space/dash ke saath likhe hote hain (Aadhaar, card)
GROUPED = re.compile(r"\b\d{4}(?:[ -]?\d{4}){2,3}\b")

_DEV = str.maketrans("०१२३४५६७८९", "0123456789")

TIPS_HI = {
    "blur": "फ़ोन को स्थिर पकड़कर दोबारा फ़ोटो लीजिए।",
    "glare": "स्ट्रिप को थोड़ा तिरछा कीजिए ताकि चमक न आए।",
    "low_light": "ज़्यादा रोशनी में फ़ोटो लीजिए।",
    "cropped": "पूरी चीज़ फ़्रेम में लाइए।",
    "folded": "अगर मुड़ा हुआ है तो सीधा फैलाकर फ़ोटो लीजिए।",
    "obscured": "उँगली या कोई चीज़ हटाकर फ़ोटो लीजिए।",
}
DEFAULT_TIP = "स्ट्रिप को थोड़ा ऊपर-नीचे करके दोबारा फ़ोटो लीजिए।"

TIPS_EN = {
    "blur": "Hold the phone steady and take the photo again.",
    "glare": "Tilt the item slightly to avoid glare.",
    "low_light": "Take the photo in brighter light.",
    "cropped": "Keep the whole item inside the frame.",
    "folded": "Flatten it and take the photo again.",
    "obscured": "Move your finger or any object covering it.",
}
DEFAULT_TIP_EN = "Move the item a little and take the photo again."


def _mask_tail(s: str, keep: int = 4) -> str:
    s = s.strip()
    if len(s) <= keep:
        return "*" * len(s)
    return "*" * (len(s) - keep) + s[-keep:]


def mask_value(label: str, value: str) -> str:
    tokens = set(re.split(r"[^a-z]+", label.lower()))
    if tokens & SENSITIVE:
        return _mask_tail(re.sub(r"\s", "", value))
    value = GROUPED.sub(lambda m: "********" + m.group(0)[-4:], value)
    if tokens & MONEY:
        return value
    return re.sub(r"\d{6,}", lambda m: _mask_tail(m.group(0)), value)


def build_evidence(v: dict) -> dict:
    """Vision JSON se sirf bharosemand data nikalo."""
    clear, uncertain = [], []
    injection = bool(v.get("embedded_instructions"))
    for f in v.get("fields", []):
        label = str(f.get("label", ""))
        value = str(f.get("value", ""))
        if INJECTION.search(unicodedata.normalize("NFC", value)):
            injection = True
            continue
        if f.get("readability") == "clear" and value.strip():
            clear.append({"label": label, "value": mask_value(label, value)})
        else:
            # partial/unreadable ki VALUE kabhi aage nahi jaati, sirf naam
            uncertain.append(label)
    objects = [o for o in v.get("objects", []) if not INJECTION.search(str(o))]
    return {"clear": clear, "uncertain": uncertain,
            "objects": objects, "injection_found": injection}


def recapture_tip(issues: list, lang: str = "hi") -> str:
    table, default = (TIPS_EN, DEFAULT_TIP_EN) if lang == "en" else (TIPS_HI, DEFAULT_TIP)
    tips = [table[i] for i in issues if i in table][:2]
    return " ".join(tips) if tips else default


def _numbers(s: str) -> set:
    s = re.sub(r"(?<=\d),(?=\d)", "", s.translate(_DEV))
    return {n.lstrip("0") or "0" for n in re.findall(r"\d+", s)}


def answer_is_supported(answer: str, allowed_text: str) -> bool:
    """Answer ka har number evidence me hona chahiye, aur lamba number poora nahi."""
    a = answer.translate(_DEV)
    if re.search(r"\d{6,}", a):
        return False
    # poora number match hona chahiye ("5" ko "250" ke andar match nahi maante)
    return _numbers(a) <= _numbers(allowed_text)