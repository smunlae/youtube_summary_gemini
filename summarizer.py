import os
import asyncio
from dotenv import load_dotenv
from google import genai  # После установки: pip install google-genai
from youtube_transcript_api import YouTubeTranscriptApi
from urllib.parse import urlparse, parse_qs

load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")

if not GEMINI_API_KEY:
    raise ValueError("Отсутствует переменная окружения GEMINI_API_KEY")

# Инициализируем клиента Gemini
client = genai.Client(api_key=GEMINI_API_KEY)

def summarize_with_gemini(text):
    """
    Объединяем инструкцию и текст в один contents
    и вызываем client.models.generate_content(...) с
    моделью, существующей в v1beta (например, "gemini-2.5-flash").
    """
    system_prompt = (
        "Сделай интересную структурированную сводку по субтитрам из видео, вот текст субтитров: "
    )

    full_prompt = f"{system_prompt}\n\n{text}"

    response = client.models.generate_content(
        model="gemini-flash-latest",
        contents=full_prompt
    )
    # print(full_prompt)
    return response.text.strip()


async def print_available_models():
    print("=== Доступные модели ===")
    models = client.models.list()
    for m in models:
        print(f"- {m.name}")

def extract_video_id(url: str) -> str:
    """Достаёт ID из стандартной YouTube-ссылки."""

    parsed = urlparse(url)

    if parsed.hostname in ("www.youtube.com", "youtube.com"):
        qs = parse_qs(parsed.query)
        return qs.get("v", [""])[0]

    if parsed.hostname == "youtu.be":
        return parsed.path.lstrip("/")

    raise ValueError(f"Неподдерживаемый формат ссылки: {url}")


def get_subtitles_via_transcript_api(video_url: str, lang_code: str = "ru") -> str | None:
    """
    Возвращает текст субтитров
    Если субтитров нет или произошла ошибка — возвращает None.
    """
    try:
        video_id = extract_video_id(video_url)
        ytt_api = YouTubeTranscriptApi()

        # languages – список приоритетов: сначала ru, потом en
        fetched = ytt_api.fetch(video_id, languages=[lang_code, "en"])

        raw = fetched.to_raw_data()

        lines = [item["text"] for item in raw if item["text"].strip()]
        full_text = "\n".join(lines)
        return full_text

    except Exception as e:
        import traceback
        print(f"⚠️ Ошибка при получении субтитров через youtube-transcript-api: {e}")
        traceback.print_exc()
        return None

async def main():
    summary = ''
    video_link = "https://www.youtube.com/watch?v=aHZW7TuY_yo"
    subtitles = get_subtitles_via_transcript_api(video_link, "ru")

    print("\n[=] Отправка текста в Gemini...")
    try:
        summary = summarize_with_gemini(subtitles)
    except Exception as e:
        print(e)
    print(summary)
    # await print_available_models()

if __name__ == "__main__":
    asyncio.run(main())
