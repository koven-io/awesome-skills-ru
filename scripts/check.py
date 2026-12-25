"""Check the list: entry format, duplicates, table of contents, live links."""

import re
import sys
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
# This repository's own links: they answer 404 while it is private.
SELF = "https://github.com/koven-io/awesome-skills-ru"
SERVICE_SECTIONS = {"Содержание", "С чего начать", "Предложить скилл", "Лицензия"}
ENTRY = re.compile(
    r"- \[[^\]]+\]\((https://[^)]+)\) — .+\. Автор: \[[^\]]+\]\(https://[^)]+\)"
    r"(, редактор: \[[^\]]+\]\(https://[^)]+\))?\."
)


def anchor(heading: str) -> str:
    return re.sub(r"[^\w\- ]", "", heading.lower()).replace(" ", "-")


def check_format(text: str) -> list[str]:
    errors, seen, section = [], set(), ""
    headings = re.findall(r"^## (.+)$", text, re.M)
    toc = set(re.findall(r"\]\(#([^)]+)\)", text))
    for heading in headings:
        if heading not in {"Содержание", "Лицензия"} and anchor(heading) not in toc:
            errors.append(f"раздела «{heading}» нет в содержании")
    for link in toc - {anchor(h) for h in headings}:
        errors.append(f"содержание ведёт в несуществующий раздел: #{link}")
    for number, line in enumerate(text.splitlines(), 1):
        if line.startswith("## "):
            section = line[3:]
        elif section and section not in SERVICE_SECTIONS and line.strip():
            match = ENTRY.fullmatch(line)
            if not match:
                errors.append(f"README.md:{number}: запись не по формату из CONTRIBUTING.md")
            elif match[1].lower() in seen:
                errors.append(f"README.md:{number}: скилл уже есть в списке: {match[1]}")
            else:
                seen.add(match[1].lower())
    return errors if seen else [*errors, "в списке нет ни одного скилла"]


def check_link(url: str) -> str | None:
    request = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (link check)"})
    problem = ""
    for _ in range(2):
        try:
            with urllib.request.urlopen(request, timeout=10):
                return None
        except urllib.error.HTTPError as error:
            problem = f"HTTP {error.code}"
            if error.code in {404, 410}:
                break
        except OSError as error:
            problem = str(error)
    return f"ссылка не открывается: {url} ({problem})"


def main() -> int:
    text = (ROOT / "README.md").read_text(encoding="utf-8")
    links = sorted({u for u in re.findall(r"\]\((https://[^)]+)\)", text) if not u.startswith(SELF)})
    with ThreadPoolExecutor(8) as pool:
        errors = check_format(text) + [e for e in pool.map(check_link, links) if e]
    print("\n".join(errors) or f"Всё в порядке, ссылок проверено: {len(links)}")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
