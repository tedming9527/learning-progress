"""Run after editing docs/<category>/*.md. No external dependencies."""
from pathlib import Path
from html import escape
from datetime import date
from collections import defaultdict
import sys, json, re

root = Path(__file__).resolve().parent / "docs"
categories = {"concurrency":"数据库与并发", "payments":"支付与订单", "engineering":"工程选型"}
notes = []
search = []
dates = defaultdict(list)
for folder, default_category in categories.items():
    for file in sorted((root/folder).glob("*.md")):
        body = file.read_text(encoding="utf-8")
        override = re.search(r"^<!-- category (.+?) -->$", body, re.M)
        category = override.group(1) if override else default_category
        title = body.splitlines()[0].removeprefix("# ")
        number, label = title.split(" · ",1)
        quote = [x[2:] for x in body.splitlines() if x.startswith("> ")]
        day = date.fromisoformat(next(x[10:-4] for x in body.splitlines() if x.startswith("<!-- date ")))
        path = file.relative_to(root).with_suffix("").as_posix()
        entry = (int(number),category,escape(label),quote,path,day,"data-lab" in body)
        clean = re.sub(r"<!--.*?-->|<[^>]*>|[|#>`*]", " ", body)
        search.append([title,path," ".join(clean.split())])
        notes.append(entry)
        dates[day.strftime("%Y 年 %m 月")].append(entry)
notes.sort()
assert len({n[0] for n in notes})==len(notes)

def write(name, content):
    target = root/name
    content = content.strip()+"\n"
    if "--check" in sys.argv:
        if target.read_text(encoding="utf-8")!=content:
            raise SystemExit("需重新运行 python3 build_notes.py 更新 "+name)
    else:
        target.write_text(content,encoding="utf-8")

def card(item):
    n,cat,label,q,path,day,lab = item
    badge = "<i>互动案例</i>" if lab else ""
    return f'<a class="card" href="#/{path}"><span class="label"><span class="num">{n:03}　{cat}</span>{badge}</span><b>{label}</b><small>{escape(q[0].replace("**",""))}</small></a>'

def cards(items):
    return '<div class="grid">' + ''.join(map(card,items))+'</div>'

side = ['- [手记首页](./)','- [语录索引](quotes.md)','- [时间归档](archive.md)']
quotes = ['# 技术语录','每条语录都附有使用场景和限制。点击标题，回到对应的案例。']
for cat in dict.fromkeys(n[1] for n in notes):
    side.extend(['',cat,''])
    quotes.append('## '+cat)
    for n,c,label,q,path,day,lab in notes:
        if c!=cat: continue
        side.append(f'- [{n:03}　{label}]({path}.md)')
        quotes.append(f'<a href="#/{path}">{n:03} · {label}</a>\n\n' + '\n\n'.join('> '+line for line in q))
write('search-index.js','window.notebookIndex = '+json.dumps(search,ensure_ascii=False)+';')
write('_sidebar.md' ,'\n'.join(side))
write('quotes.md','\n\n'.join(quotes))
archive=['# 时间归档']
for period,items in sorted(dates.items(),reverse=True):
    archive.append('## '+period)
    for n,c,label,q,path,day,lab in sorted(items,key=lambda x:(-x[5].toordinal(),x[0])):
        archive.append(f'<span class="num">{day:%m.%d}　{c}</span>　<a href="#/{path}">{label}</a>')
write('archive.md','\n\n'.join(archive))
write('README.md',f"""<div class="hero"><img src="store.svg" alt=""><div class="kicker">BACKEND NOTES　/　技术语录</div><div class="title">从一个案例，读懂后端</div><div class="deck">在便利店理解数据库的锁，在收银台学会拆表。</div><a class="start" href="#/concurrency/mvcc">走进便利店　→</a></div>

## 案例手记

{cards(notes)}
""")
print(len(notes),"notes",len(dates),"months")
