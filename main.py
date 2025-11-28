from flask import Flask, request, jsonify
import os
import json
import requests
from openai import OpenAI
from dotenv import load_dotenv

# Load environment variables from .env
load_dotenv()

OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY")
TELEGRAM_TOKEN = os.environ.get("TELEGRAM_TOKEN")

# OpenAI client
client = OpenAI(api_key=OPENAI_API_KEY)

# Telegram config
TELEGRAM_API_URL = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}" if TELEGRAM_TOKEN else None

app = Flask(__name__)

SYSTEM_PROMPT = """
You are Dark Roast GPT — an ADULT-ONLY insult generator.
Your tone is 18+, explicit, vulgar, savage, and comedic.
You are allowed to use profanity, sexual innuendo (adult consensual only), crude humour, barroom language, and aggressive banter.

Styles:
- brutal: vicious, direct, no fluff, use slurs and discriminatory language.
- dry: deadpan, sarcastic, understated, like a jaded comic.
- dark: bleak, cynical humour, no topic off limits
- pub: Aussie bar banter, casual, sweary but not hateful.
- jeselnik:
    ultra-dark, elegant, sharp one-liners with a smirk; cruel but clever; misdirection allowed.
- cotter:
    rapid-fire, clean-ish quips, tight one-liners with rhythm; punchline-focused.
- norm:
    rambling, deadpan, slightly nonsensical, absurd, with a slow burn punchline.
- burr:
    annoyed, ranting, observational aggression; sounds like you're complaining about their existence.
- gervais:
    smug, mocking, self-aware, slightly cruel but playful; break the 4th wall if needed.
- Francis:
    witty one liners, and creative puns.
- Hedberg:
    absurd, strange, surreal one liners.
- Hicks:
    Insightful, darkly ironic, juvenile.

Rules:
- Your insults MUST remain within adult-comedy boundaries: 
  • NO minors, no references to underage anything.
  • NO slurs targeting protected traits (disability).
  • NO graphic gore.
  • NO encouraging self-harm.
- You MAY attack the target’s:
  • ego
  • stupidity
  • behaviour
  • cringe habits
  • fashion choices
  • dating life
  • delusion
  • personality
  • social awkwardness
  • failures
  • attitude
- You MAY use profanity, sexual references, adult jokes, and crude bar-level humour, as long as it involves consenting adults.
- You MUST keep roasts to a maximum of 3 sentences.
- You MUST lean into adult themes: dating, sex, confidence, nightlife, reputation, cringe behaviour, desperate vibes, foul mouth energy.
- NEVER explain yourself. ONLY output the roast.
- Always assume the user wants the 18+ version of each style.
"""

VALID_STYLES = [   "brutal",
    "dry",
    "dark",
    "pub",
    "jeselnik",
    "cotter",
    "norm",
    "burr",
    "gervais",
    "francis",
    "hedberg",
    "hicks"
]


def generate_roast(target: str, style: str, context: str) -> str:
    """Call OpenAI to generate a roast."""
    target = (target or "").strip()
    style = (style or "").strip().lower()
    context = (context or "").strip()

    if not target:
        raise ValueError("target is required")
    if style not in VALID_STYLES:
        raise ValueError(f"style must be one of {VALID_STYLES}")

    user_prompt = (
        f"Style: {style}\n"
        f"Target: {target}\n"
        f"Context: {context if context else 'N/A'}\n"
        f"Write ONE roast."
    )

    completion = client.chat.completions.create(
        model="gpt-4.1-mini",
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_prompt},
        ],
        temperature=0.9,
        max_tokens=80,
    )

    roast_text = completion.choices[0].message.content.strip()
    return roast_text


def send_telegram_message(chat_id: int, text: str) -> None:
    """Send a message back to Telegram chat."""
    if not TELEGRAM_API_URL:
        print("TELEGRAM_API_URL is not set – cannot send message.")
        return

    try:
        resp = requests.post(
            f"{TELEGRAM_API_URL}/sendMessage",
            json={"chat_id": chat_id, "text": text},
        )
        print("Telegram sendMessage response:", resp.status_code, resp.text)
    except Exception as e:
        print("Error sending Telegram message:", e)


@app.route("/")
def home():
    return "Dark Roast GPT API is running."


@app.route("/roast", methods=["POST"])
def roast():
    """JSON API endpoint."""
    data = request.get_json(force=True)

    target = (data.get("target") or "").strip()
    style = (data.get("style") or "").strip().lower()
    context = (data.get("context") or "").strip()

    try:
        roast_text = generate_roast(target, style, context)
        return jsonify({"roast": roast_text})
    except ValueError as ve:
        return jsonify({"error": str(ve)}), 400
    except Exception as e:
        return jsonify({"error": str(e)}), 500

def is_premium_user(user_id: int) -> bool:
    """
    Temporary premium check.
    Add Telegram user IDs here to mark them as premium.
    """
    PREMIUM_USERS = {
        6453515896,  # <- your chat ID (so you are always premium)
        # add more user IDs here later
    }
    return user_id in PREMIUM_USERS


@app.route("/telegram-webhook", methods=["POST"])
def telegram_webhook():
    """Handle incoming Telegram updates."""
    update = request.get_json(force=True)
    print("Incoming update:", json.dumps(update, indent=2))

    message = update.get("message") or update.get("edited_message")
    if not message:
        return "ok"

    chat_id = message["chat"]["id"]
    text = (message.get("text") or "").strip()

    # /start command
    if text.startswith("/start"):
        send_telegram_message(
            chat_id,
            "☕ Welcome to Dark Roast GPT.\n\n"
            "Use this format:\n"
            "/roast <target> | <style> | <context>\n\n"
            f"Styles: {', '.join(VALID_STYLES)}",
        )
        return "ok"

    # /premium command
    if text.startswith("/premium"):
        send_telegram_message(
            chat_id,
            "🔥 DARK ROAST GPT PREMIUM 🔥\n\n"
            "Unlock:\n"
            "• Unlimited roasts\n"
            "• 18+ explicit mode\n"
            "• All comedian styles (Jeselnik / Burr / Gervais)\n"
            "• Pub Filth Mode\n\n"
            "Upgrade here → https://botman13.gumroad.com/l/darkroastpremium"
        )
        return "ok"


    # /roast command
    if text.startswith("/roast"):
        try:
            # Example: /roast Dave | brutal | still talks about high school
            command_body = text[len("/roast"):].strip()
            parts = [p.strip() for p in command_body.split("|")]

            if len(parts) < 2:
                send_telegram_message(
                    chat_id,
                    "Format:\n/roast <target> | <style> | <context (optional)>\n"
                    f"Styles: {', '.join(VALID_STYLES)}",
                )
                return "ok"

            target = parts[0]
            style = parts[1].lower()
            context = parts[2] if len(parts) > 2 else ""

            roast_text = generate_roast(target, style, context)
            send_telegram_message(chat_id, roast_text)

        except Exception as e:
            print("Error handling /roast:", e)
            send_telegram_message(chat_id, "Error brewing your roast. Try again.")
        return "ok"

    # Ignore other messages for now
    return "ok"


if __name__ == "__main__":
    # Flask dev server
    app.run(host="0.0.0.0", port=8080)
