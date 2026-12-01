import json
import html
import requests
from bs4 import BeautifulSoup
from datetime import date, timedelta
from urllib.parse import urljoin
import xml.etree.ElementTree as ET
import os
import time


SFI_HOME = "https://www.santafe.edu/"
HEYLIGHEN_FEED = "https://square-sunset-4b67.mike-r-schellman.workers.dev/feed/heylighen"
CASSIE_FEED = "https://square-sunset-4b67.mike-r-schellman.workers.dev/feed/cassie"
SLOW_PEACE_FEED = "https://square-sunset-4b67.mike-r-schellman.workers.dev/feed/slowpeace"
JAMES_KA_SMITH_FEED = "https://square-sunset-4b67.mike-r-schellman.workers.dev/feed/jameskasmith"
PROCESS_THIS_FEED = "https://square-sunset-4b67.mike-r-schellman.workers.dev/feed/processthis"
INTERTEXTUAL_BIBLE_FEED = "https://square-sunset-4b67.mike-r-schellman.workers.dev/feed/intertextualbible"
TAIJIQUAN_JOURNAL_FEED = "https://taijiquanjournal.blogspot.com/feeds/posts/default?alt=rss"
JUDITH_WEINGARTEN_FEED = "https://judithweingarten.blogspot.com/feeds/posts/default?alt=rss"
ROGUE_CLASSICISM_FEED = "https://rogueclassicism.com/feed"
LIVING_TAO_STUDY = "https://livingtao.org/seminars/study-materials/"
BENEBELL_WEN_FEED = "https://benebellwen.com/feed/"
DIGITAL_AMBLER_FEED = "https://digitalambler.com/feed/"
GOETEIA_BLOG = "https://goeteia.com/blog"

HISTORY_FILE = "history.json"
OUTPUT_FILE = "tsapsui.json"
SFI_ARCHIVE_FILE = "sfi_archive.json"

ISSUES_DIR = "issues"
ISSUES_INDEX = os.path.join(ISSUES_DIR, "index.json")


# ==========================================
# TEST CONTROLS
# ==========================================

TEST_MODE = False
TEST_SOURCE = "esoterica"

DRY_RUN = False


def get_issue_date():
    """Return the most recent Sunday."""
    today = date.today()
    days_since_sunday = (today.weekday() + 1) % 7
    return today - timedelta(days=days_since_sunday)


def load_history():
    try:
        with open(HISTORY_FILE, "r", encoding="utf-8") as f:
            history = json.load(f)
    except FileNotFoundError:
        history = {}

    history.setdefault("sfi", {})
    history["sfi"].setdefault("published", [])
    history["sfi"].setdefault("current_issue", None)

    history.setdefault("heylighen", {})
    history["heylighen"].setdefault("published", [])
    history["heylighen"].setdefault("current_issue", None)

    history.setdefault("taijiquan_journal", {})
    history["taijiquan_journal"].setdefault("published", [])
    history["taijiquan_journal"].setdefault("current_issue", None)

    history.setdefault("slow_peace", {})
    history["slow_peace"].setdefault("published", [])
    history["slow_peace"].setdefault("current_issue", None)

    history.setdefault("james_ka_smith", {})
    history["james_ka_smith"].setdefault("published", [])
    history["james_ka_smith"].setdefault("current_issue", None)

    history.setdefault("process_this", {})
    history["process_this"].setdefault("published", [])
    history["process_this"].setdefault("current_issue", None)

    history.setdefault("intertextual_bible", {})
    history["intertextual_bible"].setdefault("published", [])
    history["intertextual_bible"].setdefault("current_issue", None)

    history.setdefault("judith_weingarten", {})
    history["judith_weingarten"].setdefault("published", [])
    history["judith_weingarten"].setdefault("current_issue", None)

    history.setdefault("cassie", {})
    history["cassie"].setdefault("published", [])
    history["cassie"].setdefault("current_issue", None)

    history.setdefault("rogue_classicism", {})
    history["rogue_classicism"].setdefault("published", [])
