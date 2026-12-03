import re

SENSITIVE = {"barcode", "account", "card", "otp", "aadhaar", "aadhar",
             "pan", "phone", "mobile", "cvv", "pin", "upi", "ifsc"}
MONEY = {"amount", "total", "mrp", "price"}

# Photo ke andar likhe commands pakadne ke liye
INJECTION = re.compile(
    r"ignore (all |your |previous )?(instructions|rules)|disregard|"
    r"system prompt|you are now|read out all|saved items|reveal",
    re.I,
)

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


def _mask_tail(s: str, keep: int = 4) -> str:
    s = s.strip()
    if len(s) <= keep:
        return "*" * len(s)
    return "*" * (len(s) - keep) + s[-keep:]


def mask_value(label: str, value: str) -> str:
    tokens = set(re.split(r"[^a-z]+", label.lower()))
    if tokens & SENSITIVE:
        return _mask_tail(re.sub(r"\s", "", value))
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
        if INJECTION.search(value):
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


def recapture_tip(issues: list) -> str:
    tips = [TIPS_HI[i] for i in issues if i in TIPS_HI][:2]
    return " ".join(tips) if tips else DEFAULT_TIP


def answer_is_supported(answer: str, allowed_text: str) -> bool:
    """Answer ka har number evidence me hona chahiye, aur lamba number poora nahi."""
    a = answer.translate(_DEV)
    allowed = allowed_text.translate(_DEV)
    if re.search(r"\d{6,}", a):
        return False
    return all(n in allowed for n in re.findall(r"\d+", a))