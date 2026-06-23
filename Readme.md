# Mini Crawler

A lightweight, config-driven web crawler built with Python and [DrissionPage](https://github.com/g1879/DrissionPage). It navigates category pages, extracts post links, parses article content, and saves results as structured JSON files — all controlled by a simple configuration schema.

---

## Features

- 🔧 **Config-driven** — define selectors once in `data.json`, no code changes needed
- 🌐 **Real browser rendering** — uses DrissionPage (Chromium) to handle JS-heavy pages
- 🔄 **Auto-pagination** — follows "next page" links until all posts are crawled
- 🔁 **Retry mechanism** — retries failed page loads up to 3 times
- 🚫 **Loop detection** — tracks visited URLs to avoid infinite loops
- 🧹 **Text normalization** — cleans whitespace, author names, and category labels
- 💾 **Safe file saving** — sanitizes titles before using them as filenames

---

## 📁 Project Structure

```
Mini_Crawler/
├── main.py        # Core crawler logic
├── data.json      # Crawler configuration (selectors & target URL)
└── crawl/         # Output directory (created automatically)
    └── *.json     # One JSON file per crawled post
```

---

## Configuration (`data.json`)

Before running, fill out `data.json` with your target site's CSS selectors:

```json
{
  "Category_URL": "https://example.com/blog/category/tech",
  "next_page_class": "a.next-page",
  "post_url_class": "div.post-card > a",
  "post_Frame_class": "article.post-body",
  "title_class": "h1.post-title",
  "author_class": "span.author-name",
  "date_class": "time.publish-date",
  "article_categories_class": "span.category-tag"
}
```

| Key | Description |
|---|---|
| `Category_URL` | Starting URL (category/listing page) |
| `next_page_class` | CSS selector for the "next page" `<a>` tag |
| `post_url_class` | CSS selector for post link elements on the listing page |
| `post_Frame_class` | CSS selector wrapping the full post content |
| `title_class` | CSS selector for the post title |
| `author_class` | CSS selector for the author name |
| `date_class` | CSS selector for the publish date |
| `article_categories_class` | CSS selector for category/tag elements |

> If `data.json` is missing or empty, the crawler will interactively prompt you for each value.

---

## Installation

**Requirements:** Python 3.8+, Google Chrome installed

```bash
# Clone the repository
git clone https://github.com/your-username/mini-crawler.git
cd mini-crawler

# Install dependencies
pip install drissionpage beautifulsoup4
```

---

## Usage

```bash
python main.py
```

The crawler will:
1. Load config from `data.json`
2. Open a Chromium browser instance
3. Navigate through all category pages
4. Extract and save each post to `crawl/<post-title>.json`

---

## Output Format

Each saved post follows this schema:

```json
{
  "author": "Jane Doe",
  "dateCreated": "April 5, 2026",
  "title": "How to Build a Web Crawler",
  "article_categories": ["Python", "Web Scraping"],
  "textContent": "Full normalized article text...",
  "post_Link": "https://example.com/blog/how-to-build-a-web-crawler"
}
```

Files are saved to `crawl/<sanitized-title>.json`.

---

## How It Works

```
load_config()
     │
     ▼
ChromiumPage (browser instance)
     │
     ▼
crawl_category()  ──► fetch_page() ──► [retry x3]
     │
     ├──► find_links()  → post URLs on listing page
     │
     ├──► for each post:
     │       fetch_page() → parse_post() → save_post()
     │
     └──► find next page → repeat until no more pages
```

---

## ⚠️ Notes & Limitations

- Selectors must match the target site's actual HTML structure — inspect with browser DevTools
- A **3-second delay** is applied after each page load to avoid rate-limiting
- The crawler does **not** handle login-protected pages or CAPTCHAs
- Output filenames are derived from post titles; duplicate titles will overwrite each other

---

## License

MIT License — free to use, modify, and distribute.