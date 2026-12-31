"""Build index.html from kazalo.json, pages.json and template.html. Run: python build.py

kazalo.json  sections, categories and tiles (Slovenian text)
pages.json   published pages: [{"title", "url", "description", "date", "category"}]
Also compares the list with the skills installed in ~/.claude/skills and prints the differences.
"""
import html, json, sys
from datetime import date
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
HERE = Path(__file__).resolve().parent
SKILLS = Path.home() / ".claude" / "skills"
e = lambda s: html.escape(str(s), quote=True)


def installed():
    """Name -> date the skill was added or last synced, taken from the folder."""
    files = list(SKILLS.glob("*/SKILL.md")) + list(SKILLS.glob("synced/*/*/SKILL.md"))
    return {f.parent.name: date.fromtimestamp(f.parent.stat().st_mtime).isoformat() for f in files}


def tile(item, kind, authors, dates):
    name, desc = e(item["name"]), e(item["desc"])
    if kind == "projects":
        if item.get("url"):
            head = f'<h4><a class="tile-link" href="{e(item["url"])}">{name}</a></h4><svg class="go" aria-hidden="true"><use href="#i-go"/></svg>'
        else:
            head = f'<h4>{name}</h4><span class="lock loc"><svg aria-hidden="true"><use href="#i-local"/></svg>lokalno</span>'
        cls, left = "tile" if item.get("url") else "tile local", f'<span>{e(item.get("tech", "HTML"))}</span>'
        end = item["date"]
    else:
        cls, head = "tile kit", f"<h4>{name}</h4>"
        link = authors.get(item["by"])
        left = f'<span><a href="{e(link)}">{e(item["by"])}</a></span>' if link else f'<span>{e(item["by"])}</span>'
        end = item.get("date") or dates.get(item["name"]) or "vgrajeno"
    return f"""          <article class="{cls}">
            <div class="t-head">{head}</div>
            <p class="desc">{desc}</p>
            <p class="meta">{left}<span class="end">{e(end)}</span></p>
          </article>
"""


def main():
    data = json.loads((HERE / "kazalo.json").read_text("utf-8"))
    pages = json.loads((HERE / "pages.json").read_text("utf-8"))
    here = installed()
    # dates are remembered, so the page can also be built on another computer
    for section in data["sections"]:
        for cat in section["cats"]:
            for item in cat["items"]:
                if section["kind"] == "skills" and item["name"] in here:
                    item.setdefault("date", here[item["name"]])
    (HERE / "kazalo.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", "utf-8", newline="\n")

    out, listed = "", set()
    for s in data["sections"]:
        cats = list(s["cats"])
        if s["kind"] == "projects" and pages:
            cats.insert(0, {"name": "Objavljeno", "hue": 180, "items": [
                {"name": p["title"], "desc": p["description"], "url": p["url"], "date": p["date"][:7]} for p in pages]})
        count = sum(len(c["items"]) for c in cats)
        out += f"""  <section class="{s["cls"]}" id="{s["id"]}" aria-labelledby="h-{s["id"]}">
    <div class="sec-head">
      <h2 id="h-{s["id"]}">{e(s["title"])}</h2>
      <span class="sec-count">{count:02d}</span>
      <span class="sec-rule"></span>
      <span class="sec-note">{e(s["note"])}</span>
    </div>
    <div class="cats">
"""
        for c in cats:
            out += f"""      <div class="cat" style="--h: {c["hue"]}">
        <div class="cat-head"><h3>{e(c["name"])}</h3><span class="cat-count">{len(c["items"]):02d}</span><span class="cat-rule"></span></div>
        <div class="cat-list">
{"".join(tile(i, s["kind"], data["authors"], here) for i in c["items"])}        </div>
      </div>
"""
            if s["kind"] == "skills":
                listed |= {i["name"] for i in c["items"] if i.get("date")}
        out += "    </div>\n  </section>\n\n"
        print(f"{s['title']}: {count}")
    page = (HERE / "template.html").read_text("utf-8").replace("<!--SECTIONS-->", out)
    (HERE / "index.html").write_text(page, "utf-8", newline="\n")
    if here:
        for n in sorted(set(here) - listed):
            print("INSTALLED, NOT LISTED:", n)
        for n in sorted(listed - set(here)):
            print("LISTED, NOT INSTALLED:", n)


main()
