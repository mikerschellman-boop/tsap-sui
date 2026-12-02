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
    history["rogue_classicism"].setdefault("current_issue", None)

    history.setdefault("benebell_wen", {})
    history["benebell_wen"].setdefault("published", [])
    history["benebell_wen"].setdefault("current_issue", None)

    history.setdefault("digital_ambler", {})
    history["digital_ambler"].setdefault("published", [])
    history["digital_ambler"].setdefault("current_issue", None)

    history.setdefault("goeteia", {})
    history["goeteia"].setdefault("published", [])
    history["goeteia"].setdefault("current_issue", None)

    return history


def save_history(history):
    if DRY_RUN:
        print("DRY RUN: history.json not written.")
        return

    with open(HISTORY_FILE, "w", encoding="utf-8") as f:
        json.dump(history, f, indent=2, ensure_ascii=False)

def archive_current_issue():
    """
    Preserve the existing tsapsui.json as a dated issue
    before a new issue replaces it.
    """

    if not os.path.exists(OUTPUT_FILE):
        return

    with open(OUTPUT_FILE, "r", encoding="utf-8") as f:
        current_issue = json.load(f)

    issue_date = current_issue.get("issue_date")

    if not issue_date:
        print("Current issue has no issue_date; skipping archive.")
        return

    os.makedirs(ISSUES_DIR, exist_ok=True)

    archive_file = os.path.join(
        ISSUES_DIR,
        f"{issue_date}.json"
    )

    # Never overwrite an issue that has already been archived.
    if not os.path.exists(archive_file):
        with open(archive_file, "w", encoding="utf-8") as f:
            json.dump(
                current_issue,
                f,
                indent=2,
                ensure_ascii=False
            )

        print(f"Archived issue: {issue_date}")
    else:
        print(f"Issue already archived: {issue_date}")

    # Load or create the issue index.
    if os.path.exists(ISSUES_INDEX):
        with open(ISSUES_INDEX, "r", encoding="utf-8") as f:
            index = json.load(f)
    else:
        index = []

    if not any(
        entry.get("issue_date") == issue_date
        for entry in index
    ):
        index.append({
            "issue_date": issue_date,
            "file": f"issues/{issue_date}.json"
        })

        index.sort(
            key=lambda x: x["issue_date"],
            reverse=True
        )

        with open(ISSUES_INDEX, "w", encoding="utf-8") as f:
            json.dump(
                index,
                f,
                indent=2,
                ensure_ascii=False
            )

# ==========================================
# SANTA FE INSTITUTE COLLECTOR
# ==========================================

def extract_sfi_articles(html, base_url):
    soup = BeautifulSoup(html, "html.parser")
    articles = []

    for link in soup.find_all("a", href=True):
        href = link["href"]
        title = " ".join(link.get_text(" ", strip=True).split())

        if not title:
            continue

        if "/news-center/news/" not in href:
            continue

        if title.lower() in {
            "learn more",
            "read more",
            "view all news",
            "news"
        }:
            continue

        url = urljoin(base_url, href)

        if url.rstrip("/") == "https://www.santafe.edu/news-center/news":
            continue

        if any(article["url"] == url for article in articles):
            continue

        articles.append({
            "source": "Santa Fe Institute",
            "title": title,
            "url": url,
            "archive": False
        })

    return articles


def fetch_sfi_current():
    response = requests.get(
        SFI_HOME,
        timeout=30,
        headers={"User-Agent": "Tsap-Sui/1.0"}
    )
    response.raise_for_status()

    return extract_sfi_articles(response.text, SFI_HOME)


def fetch_sfi_archive(published_urls):
    with open(SFI_ARCHIVE_FILE, "r", encoding="utf-8") as f:
        archive_articles = json.load(f)

    for article in archive_articles:
        if article["url"] not in published_urls:
            return {
                "source": "Santa Fe Institute",
                "title": article["title"],
                "url": article["url"],
                "published_date": article.get("published_date"),
                "archive": True
            }

    return None


# ==========================================
# FRANCIS HEYLIGHEN COLLECTOR
# ==========================================

def fetch_heylighen_current():
    response = requests.get(
        HEYLIGHEN_FEED,
        timeout=30,
        headers={"User-Agent": "Mozilla/5.0"}
    )
    response.raise_for_status()

    root = ET.fromstring(response.content)
    articles = []

    for item in root.findall(".//item"):
        title = item.findtext("title")
        link = item.findtext("link")
        pub_date = item.findtext("pubDate")
        description = item.findtext("description")

        if not title or not link:
            continue

        articles.append({
            "source": "The Self-Organizing Universe",
            "author": "Francis Heylighen",
            "title": title.strip(),
            "url": link.strip(),
            "published_date": pub_date.strip() if pub_date else None,
            "summary": description.strip() if description else None,
            "archive": False
        })

    return articles


# ==========================================
# TAIJIQUAN JOURNAL COLLECTOR
# ==========================================

def fetch_taijiquan_journal_current():
    response = requests.get(
        TAIJIQUAN_JOURNAL_FEED,
        timeout=30,
        headers={"User-Agent": "Mozilla/5.0"}
    )
    response.raise_for_status()

    root = ET.fromstring(response.content)

    articles = []

    for item in root.findall(".//item"):
        title = item.findtext("title")
        link = item.findtext("link")
        pub_date = item.findtext("pubDate")
        description = item.findtext("description")

        if not title or not link:
            continue

        articles.append({
            "source": "Taijiquan Journal",
            "title": title.strip(),
            "url": link.strip(),
            "published_date": pub_date.strip() if pub_date else None,
            "summary": None,
            "archive": False
        })

    return articles


# ==========================================
# SLOW PEACE COLLECTOR
# ==========================================

def fetch_slow_peace_current():
    response = requests.get(
        SLOW_PEACE_FEED,
        timeout=30,
        headers={"User-Agent": "Mozilla/5.0"}
    )
    response.raise_for_status()

    root = ET.fromstring(response.content)
    articles = []

    for item in root.findall(".//item"):
        title = item.findtext("title")
        link = item.findtext("link")
        pub_date = item.findtext("pubDate")
        description = item.findtext("description")

        if not title or not link:
            continue

        summary = html.unescape(description.strip()) if description else None
        summary_lower = summary.lower() if summary else ""

        # Slow Peace identifies paid-only material in its public RSS teaser.
        if "paid subscriber" in summary_lower or "paid-only" in summary_lower:
            access = "subscription"
        else:
            access = "open"

        articles.append({
            "source": "Slow Peace",
            "author": "Morgan Buchanan",
            "title": title.strip(),
            "url": link.strip(),
            "published_date": pub_date.strip() if pub_date else None,
            "summary": summary,
            "access": access,
            "support_url": "https://morganbuchanan.substack.com/",
            "support_label": "Support this writer",
            "archive": False
        })

    return articles


# ==========================================
# CHRISTIANITY / SUBSTACK COLLECTORS
# ==========================================

def fetch_substack_current(feed_url, source, author=None, support_url=None):
    """Collect only metadata exposed by the public RSS feed."""
    response = requests.get(feed_url, timeout=30, headers={"User-Agent": "Mozilla/5.0"})
    response.raise_for_status()
    root = ET.fromstring(response.content)
    articles = []

    for item in root.findall(".//item"):
        title = item.findtext("title")
        link = item.findtext("link")
        pub_date = item.findtext("pubDate")
        description = item.findtext("description")
        if not title or not link:
            continue

        summary = html.unescape(description.strip()) if description else None
        lower = summary.lower() if summary else ""
        access = "subscription" if any(
            phrase in lower for phrase in ("paid subscriber", "paid-only", "paid subscription")
        ) else "open"

        article = {
            "source": source, "title": title.strip(), "url": link.strip(),
            "published_date": pub_date.strip() if pub_date else None,
            "summary": summary, "access": access, "archive": False
        }
        if author:
            article["author"] = author
        if support_url:
            article["support_url"] = support_url
            article["support_label"] = "Support this writer"
        articles.append(article)
    return articles


def fetch_james_ka_smith_current():
    return fetch_substack_current(
        JAMES_KA_SMITH_FEED, "Quid Amo", "James K.A. Smith",
        "https://jameskasmith.substack.com/"
    )


def fetch_process_this_current():
    return fetch_substack_current(
        PROCESS_THIS_FEED, "Process This", "Tripp Fuller",
        "https://processthis.substack.com/"
    )


def fetch_intertextual_bible_current():
    return fetch_substack_current(
        INTERTEXTUAL_BIBLE_FEED, "Intertextual Bible", None,
        "https://intertextualbible.substack.com/"
    )

# ==========================================
# BENEBELL WEN COLLECTOR
# ==========================================

def fetch_benebell_wen_current():
    response = requests.get(
        BENEBELL_WEN_FEED,
        timeout=30,
        headers={"User-Agent": "Mozilla/5.0"}
    )
    response.raise_for_status()

    root = ET.fromstring(response.content)
    articles = []

    for item in root.findall(".//item"):
        title = item.findtext("title")
        link = item.findtext("link")
        pub_date = item.findtext("pubDate")
        description = item.findtext("description")

        if not title or not link:
            continue

        # Don't surface protected material in Tsap Sui.
        title_lower = title.lower()
        if "protected:" in title_lower:
            continue

        articles.append({
            "source": "Benebell Wen",
            "author": "Benebell Wen",
            "title": title.strip(),
            "url": link.strip(),
            "published_date": pub_date.strip() if pub_date else None,
            "summary": None,
            "archive": False
        })

    return articles


# ==========================================
# DIGITAL AMBLER COLLECTOR
# ==========================================

def fetch_digital_ambler_current():
    response = requests.get(
        DIGITAL_AMBLER_FEED,
        timeout=30,
        headers={"User-Agent": "Mozilla/5.0"}
    )
    response.raise_for_status()

    root = ET.fromstring(response.content)
    articles = []

    for item in root.findall(".//item"):
        title = item.findtext("title")
        link = item.findtext("link")
        pub_date = item.findtext("pubDate")

        if not title or not link:
            continue

        articles.append({
            "source": "The Digital Ambler",
            "author": "Sam Block",
            "title": title.strip(),
            "url": link.strip(),
            "published_date": pub_date.strip() if pub_date else None,
            "summary": None,
            "archive": False
        })

    return articles

# ==========================================
# GOETEIA / FRATER ACHER COLLECTOR
# ==========================================

def fetch_goeteia_current():
    response = requests.get(
        GOETEIA_BLOG,
        timeout=30,
        headers={"User-Agent": "Mozilla/5.0"}
    )
    response.raise_for_status()

    soup = BeautifulSoup(response.text, "html.parser")
    articles = []

    for link in soup.find_all("a", href=True):
        title = " ".join(link.get_text(" ", strip=True).split())
        href = link.get("href")

        if not title or not href:
            continue

        # Goêteia blog entries live under /lore/
        if not href.startswith("/lore/"):
            continue

        url = urljoin(GOETEIA_BLOG, href)

        # Avoid duplicate links to the same article.
        if any(article["url"] == url for article in articles):
            continue

        articles.append({
            "source": "Goêteia",
            "author": "Frater Acher",
            "title": title,
            "url": url,
            "published_date": None,
            "summary": None,
            "archive": False
        })

    return articles
    
# ==========================================
# CASSIE / SERIOUSLY MEDIEVAL COLLECTOR
# ==========================================

def fetch_cassie_current():
    response = requests.get(
        CASSIE_FEED,
        timeout=30,
        headers={"User-Agent": "Mozilla/5.0"}
    )
    response.raise_for_status()

    root = ET.fromstring(response.content)
    articles = []

    for item in root.findall(".//item"):
        title = item.findtext("title")
        link = item.findtext("link")
        pub_date = item.findtext("pubDate")
        description = item.findtext("description")

        if not title or not link:
            continue

        articles.append({
            "source": "Seriously Medieval",
            "author": "Cassie Beyer",
            "title": title.strip(),
            "url": link.strip(),
            "published_date": pub_date.strip() if pub_date else None,
            "summary": description.strip() if description else None,
            "archive": False
        })

    return articles


def fetch_judith_weingarten_current():
    response = requests.get(
        JUDITH_WEINGARTEN_FEED,
        timeout=30,
        headers={"User-Agent": "Mozilla/5.0"}
    )
    response.raise_for_status()

    root = ET.fromstring(response.content)

    # Judith's Blogger/FeedBurner feed is Atom, not RSS.
    atom = {"atom": "http://www.w3.org/2005/Atom"}

    articles = []

    for entry in root.findall("atom:entry", atom):
        title = entry.findtext("atom:title", default="", namespaces=atom)
        published = entry.findtext(
            "atom:published",
            default="",
            namespaces=atom
        )
        summary = entry.findtext(
            "atom:summary",
            default="",
            namespaces=atom
        )

        # Blogger Atom entries can contain several links.
        # We specifically want the normal article permalink.
        link = None

        for link_element in entry.findall("atom:link", atom):
            if link_element.get("rel") == "alternate":
                link = link_element.get("href")
                break

        if not title or not link:
            continue

        articles.append({
            "source": "Zenobia: Empress of the East",
            "author": "Judith Weingarten",
            "title": title.strip(),
            "url": link.strip(),
            "published_date": published.strip() if published else None,
            "summary": None,
            "archive": True
        })

    return articles

def fetch_rogue_classicism_current():
    response = requests.get(
        ROGUE_CLASSICISM_FEED,
        timeout=30,
        headers={"User-Agent": "Mozilla/5.0"}
    )
    response.raise_for_status()

    root = ET.fromstring(response.content)
    articles = []

    for item in root.findall(".//item"):
        title = item.findtext("title")
        link = item.findtext("link")
        pub_date = item.findtext("pubDate")
        description = item.findtext("description")

        if not title or not link:
            continue

        title = title.strip()

        # We want the substantial RC Bulletin posts,
        # not the short "This Day in Ancient History" items.
        if not title.lower().startswith("rc bulletin"):
            continue

        articles.append({
            "source": "Rogue Classicism",
            "title": title,
            "url": link.strip(),
            "published_date": pub_date.strip() if pub_date else None,
            "summary": None,
            "archive": False
        })

    return articles


# ==========================================
# LIVING TAO FOUNDATION COLLECTOR
# ==========================================

def fetch_living_tao_current():
    response = requests.get(
        LIVING_TAO_STUDY,
        timeout=30,
        headers={
    "User-Agent": "Mozilla/5.0",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9"
}
    )
    response.raise_for_status()

    soup = BeautifulSoup(response.text, "html.parser")
    articles = []

    for link in soup.find_all("a", href=True):
        title = " ".join(link.get_text(" ", strip=True).split())
        href = link["href"]

        if not title:
            continue

        url = urljoin(LIVING_TAO_STUDY, href)

        # Study-material entries are individual pages beneath this section.
        if "/seminars/study-materials/" not in url:
            continue

        # Don't treat the index itself as an article.
        if url.rstrip("/") == LIVING_TAO_STUDY.rstrip("/"):
            continue

        # Avoid duplicate links to the same study material.
        if any(article["url"] == url for article in articles):
            continue

        articles.append({
            "source": "Living Tao Foundation",
            "title": title,
            "url": url,
            "published_date": None,
            "summary": None,
            "archive": False
        })

    return articles

# ==========================================
# CURRENT COLLECTOR TEST
# ==========================================

if TEST_MODE:
    print("\n--- TEST MODE ---")

    if TEST_SOURCE is None:
        print("No collector selected for testing.")

    elif TEST_SOURCE == "heylighen":
        articles = fetch_heylighen_current()

        print(f"Found {len(articles)} Francis Heylighen articles.")

        for article in articles[:5]:
            print(article["title"])
            print(article["url"])
            print()

    elif TEST_SOURCE == "taijiquan_journal":
        articles = fetch_taijiquan_journal_current()

        print(f"Found {len(articles)} Taijiquan Journal articles.")

        for article in articles[:5]:
            print(article["title"])
            print(article["url"])
            print()

    elif TEST_SOURCE == "slow_peace":
        articles = fetch_slow_peace_current()

        print(f"Found {len(articles)} Slow Peace articles.")

        for article in articles[:5]:
            print(article["title"])
            print(f"Access: {article['access']}")
            print(article["url"])
            print()

    elif TEST_SOURCE in {"james_ka_smith", "process_this", "intertextual_bible"}:
        fetchers = {
            "james_ka_smith": fetch_james_ka_smith_current,
            "process_this": fetch_process_this_current,
            "intertextual_bible": fetch_intertextual_bible_current,
        }
        articles = fetchers[TEST_SOURCE]()
        print(f"Found {len(articles)} {TEST_SOURCE} articles.")
        for article in articles[:5]:
            print(article["title"])
            print(f"Access: {article['access']}")
            print(article["url"])
            print()

    elif TEST_SOURCE == "cassie":
        articles = fetch_cassie_current()

        print(f"Found {len(articles)} Cassie Beyer articles.")

        for article in articles[:5]:
            print(article["title"])
            print(article["url"])
            print()

    elif TEST_SOURCE == "judith_weingarten":
        articles = fetch_judith_weingarten_current()

        print(f"Found {len(articles)} Judith Weingarten articles.")

        for article in articles[:5]:
            print(article["title"])
            print(article["url"])
            print()

    elif TEST_SOURCE == "rogue_classicism":
        articles = fetch_rogue_classicism_current()

        print(f"Found {len(articles)} Rogue Classicism bulletins.")

        for article in articles[:5]:
            print(article["title"])
            print(article["url"])
            print()

    elif TEST_SOURCE == "esoterica":
        benebell_articles = fetch_benebell_wen_current()
        digital_ambler_articles = fetch_digital_ambler_current()
        goeteia_articles = fetch_goeteia_current()

        print(f"Found {len(benebell_articles)} Benebell Wen articles.")

        for article in benebell_articles[:5]:
            print(article["title"])
            print(article["url"])
            print()

        print(f"Found {len(digital_ambler_articles)} Digital Ambler articles.")

        for article in digital_ambler_articles[:5]:
            print(article["title"])
            print(article["url"])
            print()

        print(f"Found {len(goeteia_articles)} Goêteia articles.")

        for article in goeteia_articles[:5]:
            print(article["title"])
            print(article["url"])
            print()

    else:
        print(f"Unknown test source: {TEST_SOURCE}")

    # Stop before the real issue builder.
    raise SystemExit

# ==========================================
# RESILIENT ISSUE BUILDER
# ==========================================

def fetch_with_retry(fetcher, name):
    for attempt in range(3):
        try:
            return fetcher()
        except (requests.RequestException, ET.ParseError) as exc:
            print(f"{name}: attempt {attempt + 1}/3 failed: {exc}")
            if attempt < 2:
                time.sleep(2 ** attempt)
    print(f"Skipping {name}: feed unavailable.")
    return []


def select_weekly_article(history, key, issue_date, fetcher, name):
    state = history[key]
    current = state["current_issue"]
    if current and current.get("issue_date") == issue_date:
        return current["article"]
    published = set(state["published"])
    selected = next((a for a in fetch_with_retry(fetcher, name)
                     if a["url"] not in published), None)
    if selected is None and key == "sfi":
        selected = fetch_sfi_archive(published)
    if selected is None:
        print(f"Skipping {name}: no unseen articles available.")
        return None
    state["published"].append(selected["url"])
    state["current_issue"] = {"issue_date": issue_date, "article": selected}
    return selected


SOURCES = {
    "complexity": [
        ("sfi", fetch_sfi_current, "Santa Fe Institute"),
        ("heylighen", fetch_heylighen_current, "Francis Heylighen"),
    ],
    "taiji": [
        ("taijiquan_journal", fetch_taijiquan_journal_current, "Taijiquan Journal"),
        ("slow_peace", fetch_slow_peace_current, "Slow Peace"),
    ],
    "history": [
        ("judith_weingarten", fetch_judith_weingarten_current, "Judith Weingarten"),
        ("cassie", fetch_cassie_current, "Cassie Beyer"),
        ("rogue_classicism", fetch_rogue_classicism_current, "Rogue Classicism"),
    ],
    "christianity": [
        ("james_ka_smith", fetch_james_ka_smith_current, "James K.A. Smith"),
        ("process_this", fetch_process_this_current, "Process This"),
        ("intertextual_bible", fetch_intertextual_bible_current, "Intertextual Bible"),
    ],
    "esoterica": [
        ("benebell_wen", fetch_benebell_wen_current, "Benebell Wen"),
        ("digital_ambler", fetch_digital_ambler_current, "The Digital Ambler"),
        ("goeteia", fetch_goeteia_current, "Goêteia"),
    ],
}


def build_issue(history, issue_date):
    sections = {}
    for section, sources in SOURCES.items():
        sections[section] = []
        for key, fetcher, name in sources:
            article = select_weekly_article(history, key, issue_date, fetcher, name)
            if article is not None:
                sections[section].append(dict(article, date=issue_date))
        print(f"{section}: {len(sections[section])} articles")
    return {"issue_date": issue_date, "updated": str(date.today()), "sections": sections}


def main():
    history = load_history()
    issue_date = str(get_issue_date())
    # Do not replace or archive an already published issue of the same date.
    if os.path.exists(OUTPUT_FILE):
        with open(OUTPUT_FILE, encoding="utf-8") as f:
            previous = json.load(f)
        if previous.get("issue_date") == issue_date:
            print(f"Issue {issue_date} already published; leaving unchanged.")
            return
    data = build_issue(history, issue_date)
    if not any(data["sections"].values()):
        raise RuntimeError("No articles available across all sources; existing issue preserved.")
    if DRY_RUN:
        print(json.dumps(data, indent=2, ensure_ascii=False))
        print("DRY RUN: no files written.")
    else:
        archive_current_issue()
        with open(OUTPUT_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        save_history(history)
    print(f"Issue date: {issue_date}")


if __name__ == "__main__":
    main()
