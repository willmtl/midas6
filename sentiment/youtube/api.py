import json, os, re, urllib.parse, urllib.request

API = "https://www.googleapis.com/youtube/v3/"
MUSIC = "10"  # YouTube categoryId for Music, excluded everywhere


def get(endpoint, **params):
    params["key"] = os.environ["YOUTUBE_API_KEY"]
    with urllib.request.urlopen(API + endpoint + "?" + urllib.parse.urlencode(params)) as r:
        return json.load(r)


def is_music(title, channel):
    """Music uploaded outside the Music category: '(Official Video)' etc. in brackets, or a VEVO channel."""
    tag = re.search(r"[(\[]\s*(?:official\s+)?(music video|video|audio|lyrics?(?: video)?|visuali[sz]er)\s*[)\]]", title, re.I)
    return channel.lower().endswith("vevo") or bool(tag and (tag[1].lower() != "video" or " - " in title) and not re.match(r"\W*react", title, re.I))
