import json
import os
import urllib.error
import urllib.request
import xml.etree.ElementTree as ET

# CONFIGURATION
CHANNEL_ID = "UCg4EVc6N6BxZ1sb5omB0prA"
WEBHOOK_URL = os.environ.get("DISCORD_WEBHOOK_URL")
LAST_VIDEO_FILE = "last_video.txt"

RSS_URL = (
    "https://www.youtube.com/feeds/videos.xml?channel_id="
    + CHANNEL_ID
)


def get_latest_video():
    request = urllib.request.Request(
        RSS_URL,
        headers={
            "User-Agent": "Mozilla/5.0 (compatible; YouTubeDiscordNotifier/1.0)",
            "Accept": "application/atom+xml, application/xml, text/xml, */*",
        },
    )

    with urllib.request.urlopen(request, timeout=20) as response:
        root = ET.fromstring(response.read())

    namespace = {
        "atom": "http://www.w3.org/2005/Atom",
        "yt": "http://www.youtube.com/xml/schemas/2015",
    }

    entry = root.find("atom:entry", namespace)
    if entry is None:
        return None

    video_id = entry.findtext("yt:videoId", default="", namespaces=namespace)
    title = entry.findtext("atom:title", default="", namespaces=namespace)
    link_element = entry.find("atom:link", namespace)

    if not video_id or link_element is None:
        return None

    return {
        "id": video_id,
        "title": title,
        "link": link_element.attrib.get("href", ""),
    }


def save_last_video(video_id):
    with open(LAST_VIDEO_FILE, "w", encoding="utf-8") as file:
        file.write(video_id)


def send_discord_message(video):
    message = {
        "username": "YouTube Server Bot",
        "content": (
            "**Sasha_Blai uploaded a new video!**\n\n"
            f"**{video['title']}**\n"
            f"{video['link']}"
        ),
    }

    data = json.dumps(message).encode("utf-8")

    request = urllib.request.Request(
        WEBHOOK_URL,
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST",
    )

    try:
        with urllib.request.urlopen(request, timeout=15) as response:
            print("Discord response:", response.status)
            response.read()

    except urllib.error.HTTPError as error:
        print("Discord HTTP error:", error.code)
        print("Discord response:", error.read().decode("utf-8"))
        raise

def main():
    if not WEBHOOK_URL:
        raise RuntimeError(
            "Missing DISCORD_WEBHOOK_URL GitHub Actions secret."
        )

    print("Checking YouTube for a new upload...")
    video = get_latest_video()

    if video is None:
        print("No videos were found in the RSS feed.")
        return

    # First run: save the current latest video without announcing it.
    if not os.path.exists(LAST_VIDEO_FILE):
        save_last_video(video["id"])
        print("Saved the current latest video. Future uploads will be announced.")
        return

    with open(LAST_VIDEO_FILE, "r", encoding="utf-8") as file:
        last_id = file.read().strip()

    if video["id"] == last_id:
        print("No new upload.")
        return

    # Send first; only update the saved ID after Discord accepts the message.
    send_discord_message(video)
    save_last_video(video["id"])
    print("Posted:", video["title"])


if __name__ == "__main__":
    main()
