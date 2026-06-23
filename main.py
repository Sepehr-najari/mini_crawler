import json
import os
import re
import logging
from time import sleep
from typing import List, Optional
from bs4 import BeautifulSoup
from DrissionPage import ChromiumPage
import urllib.parse


# -------------------- LOGGING SETUP --------------------
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")


# -------------------- UTILS --------------------

def sanitize_filename(title: str) -> str:
    """Make filename safe for filesystem."""
    if not title:
        title = "untitled"
    return re.sub(r'[\\/:"*?<>|]+', "_", title)


def normalize_text(text: Optional[str]) -> Optional[str]:
    """Clean and normalize text content."""
    if not text:
        return None
    text = re.sub(r'[ \t]+', ' ', text)
    text = re.sub(r'\n{2,}', '\n\n', text)
    return text.strip()


def normalize_author(author: Optional[str]) -> Optional[str]:
    """Clean author string."""
    if not author:
        return None
    author = re.sub(r'^written by\s*', '', author.strip())
    return re.sub(r'\s+', ' ', author)


def normalize_categories(categories: Optional[List[str]]) -> Optional[List[str]]:
    """Clean category names."""
    if not categories:
        return None
    return [re.sub(r'\s+', ' ', cat.replace("_", " ")).strip() for cat in categories]


# -------------------- HTML HELPERS --------------------

def find_links(soup: BeautifulSoup, selector: str) -> List[str]:
    """Extract all href links using class or CSS selector."""
    elements = soup.select(selector) or soup.find_all(class_=selector)
    links = []

    for el in elements:
        a_tag = el if el.name == "a" else el.find("a", href=True)
        if a_tag and a_tag.get("href"):
            links.append(a_tag["href"])

    return links


def find_text(soup: BeautifulSoup, selector: str = None) -> Optional[str]:
    """Extract text from selector."""
    if not selector:
        return None

    el = soup.select_one(selector) or soup.find(class_=selector)
    return el.get_text(strip=True) if el else None


def find_text_list(soup: BeautifulSoup, selector: str) -> Optional[List[str]]:
    """Extract list of texts."""
    elements = soup.select(selector) or soup.find_all(class_=selector)
    results = [el.get_text(strip=True) for el in elements if el.get_text(strip=True)]
    return results if results else None


# -------------------- FILE STORAGE --------------------

def save_post(data: dict):
    """Save extracted post into JSON file."""
    os.makedirs("crawl", exist_ok=True)

    filename = sanitize_filename(data.get("title"))
    path = os.path.join("crawl", f"{filename}.json")

    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=4)

    logging.info(f"Saved: {path}")


# -------------------- FETCHING --------------------

def fetch_page(driver: ChromiumPage, url: str, retries=3) -> Optional[str]:
    """Fetch page HTML with retry mechanism."""
    for attempt in range(retries):
        try:
            logging.info(f"Fetching: {url}")
            driver.get(url)
            sleep(3)
            return driver.html
        except Exception as e:
            logging.warning(f"Retry {attempt+1} failed: {e}")
            sleep(2)

    logging.error(f"Failed to fetch: {url}")
    return None


# -------------------- PARSING --------------------

def parse_post(html: str, config: dict, url: str) -> Optional[dict]:
    """Parse a single post page."""
    soup = BeautifulSoup(html, "html.parser")

    body = soup.find("body")
    if not body:
        return None

    frame = body.select_one(config["post_Frame_class"]) or body.find(class_=config["post_Frame_class"])
    if not frame:
        logging.error(f"Post frame not found: {url}")
        return None

    title = find_text(frame, config["title_class"])
    if not title:
        logging.warning(f"Missing title: {url}")
        return None

    data = {
        "author": normalize_author(find_text(frame, config["author_class"])),
        "dateCreated": find_text(frame, config["date_class"]),
        "title": title,
        "article_categories": normalize_categories(find_text_list(frame, config["article_categories_class"])),
        "textContent": normalize_text(frame.get_text()),
        "post_Link": url
    }

    return data


# -------------------- CRAWLER CORE --------------------

def crawl_category(driver: ChromiumPage, config: dict):
    """Main crawling loop for category pages."""
    visited_pages = set()
    visited_posts = set()
    current_url = config["Category_URL"]

    while current_url and current_url not in visited_pages:
        logging.info(f"Crawling category: {current_url}")
        visited_pages.add(current_url)

        html = fetch_page(driver, current_url)
        if not html:
            break

        soup = BeautifulSoup(html, "html.parser")
        body = soup.find("body")

        # Extract post links
        links = find_links(body, config["post_url_class"])
        full_links = [urllib.parse.urljoin(current_url, link) for link in links]

        for link in full_links:
            if link in visited_posts:
                continue

            visited_posts.add(link)

            post_html = fetch_page(driver, link)
            if not post_html:
                continue

            data = parse_post(post_html, config, link)
            if data:
                save_post(data)

        # Find next page
        next_btn = body.select_one(config["next_page_class"]) or body.find(class_=config["next_page_class"])

        if next_btn and next_btn.get("href"):
            next_url = urllib.parse.urljoin(current_url, next_btn["href"])
            if next_url in visited_pages:
                logging.warning("Loop detected. Stopping.")
                break

            current_url = next_url
        else:
            logging.info("No more pages.")
            break


# -------------------- CONFIG --------------------

def load_config():
    """Load config from file or prompt user."""
    if os.path.exists("data.json") and os.path.getsize("data.json") > 0:
        with open("data.json", "r") as f:
            logging.info("Loaded config from data.json")
            return json.load(f)

    config = {
        "Category_URL": input("Category URL: "),
        "next_page_class": input("Next page selector: "),
        "post_url_class": input("Post link selector: "),
        "post_Frame_class": input("Post frame selector: "),
        "title_class": input("Title selector: "),
        "author_class": input("Author selector: "),
        "date_class": input("Date selector: "),
        "article_categories_class": input("Category selector: ")
    }

    with open("data.json", "w") as f:
        json.dump(config, f)

    return config


# -------------------- MAIN --------------------

def main():
    config = load_config()

    # Initialize one browser instance (important for performance)
    driver = ChromiumPage()

    try:
        crawl_category(driver, config)
    finally:
        driver.quit()
        logging.info("Browser closed.")


if __name__ == "__main__":
    main()