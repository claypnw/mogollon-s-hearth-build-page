#!/usr/bin/env python3
"""Build the reader form of the Mogollon's Hearth build page.

The standing build page carries its prop inventory as rows baked into
the page. This program makes the converted copy: the same page, with
the baked-in sort program taken out and a small reader program put in.
On open, the reader fetches the master markdown record — the same
file the single-piece pages already read, and the same file their
saves write — and lays the records down itself, in the file's own
order, fifty at a time: the first fifty at once, then the next fifty
on their own, with no button. The standing rows stay in the table
body as the no-script fallback; the repository's own rebuild program
keeps those rows fresh from the same record and never touches the
reader program, so the two roads never meet.

Inputs (all checked before any work uses them):
  --page    the standing build page (index.html from the repository)
  --master  the master markdown record (hearth-prop-inventory.md)
  --out     where the converted page is written

Steps and what each needs:
  1. read and check the inputs — needs nothing before it.
  2. count and check the record's rows — needs step 1.
  3. make the converted page — needs steps 1 and 2.
  4. read the made page back and compare it against the record —
     needs step 3, and is skipped, not run, when step 3 fails.
Step-weighing (the abend rule): a step that does not need a failed
step's output still runs; a step that needs it is skipped, not run,
and the run's own lines name what ran and what was skipped.

Failure: any fault is written to the shared error record with its
cause, a half-made output file is removed so it never stands, and
the run ends on its verdict line. This program makes no outside
calls and uses no outside key.

Size guard: the made page's size is checked at the making. A page
past the settled ceiling would crawl on a phone, so the program
refuses it and names the road: the inventory must be split into
parts by section, one read per part, before a page that large can
stand. The split stands named here so the refusal is never a dead
end.
"""

import argparse
import hashlib
import os
import re
import sys

sys.path.insert(0, os.path.expanduser("~/workspace/batch"))
from shared_error import report_error

PROGRAM = "build_reader_page.py"
SIZE_CEILING = 500000
FLOOD_LINE = ("The ledger can\u2019t be reached just now \u2014 a flash "
              "flood blocks the road ahead. Try again in a little while.")
READ_MARK = "https://raw.githubusercontent.com/claypnw/mogollon-s-hearth-build-page/data/production/hearth-prop-inventory.md"

HEAD_ADD = """<script>document.documentElement.className += ' js';</script>
<style>
  html.js #prop-table tbody { visibility: hidden; }
  html.js.ready #prop-table tbody { visibility: visible; }
</style>
"""

READER_SCRIPT = """
<script>
  (function () {
    var table = document.getElementById('prop-table');
    if (!table) return;
    var tbody = table.querySelector('tbody');
    var hint = document.getElementById('prop-count');
    var wrap = table.parentNode;
    var PAGE_SIZE = 50;
    var items = [], shown = 0, chain = 0;
    function esc(s) {
      return String(s == null ? '' : s).replace(/&/g, '&amp;')
        .replace(/</g, '&lt;').replace(/>/g, '&gt;');
    }
    function findPhotos(cell) {
      var photos = [], re = /!\\[.*?\\]\\((.*?)\\)/g, m;
      while ((m = re.exec(cell))) photos.push(m[1]);
      return photos;
    }
    function parseMD(text) {
      var rows = [], lines = text.split('\\n');
      for (var i = 0; i < lines.length; i++) {
        var t = lines[i].trim();
        if (t.charAt(0) !== '|') continue;
        var cells = t.split('|').slice(1, -1).map(function (c) {
          return c.trim();
        });
        if (cells.length < 5) continue;
        if (!/^\\d+$/.test(cells[0])) continue;
        rows.push({ n: parseInt(cells[0], 10),
                    photos: findPhotos(cells[1]), item: cells[2],
                    use: cells[3], notes: cells[4] });
      }
      return rows;
    }
    function rowHtml(it) {
      var photo = '';
      if (it.photos.length) {
        var fname = it.photos[0].split('/').pop();
        photo = '<a href="production/item.html?n=' + it.n +
          '"><img src="props/' + fname + '?v=2" alt="Item ' + it.n +
          ' photo" loading="lazy"></a>';
      }
      return '<tr><td data-v="' + it.n + '">' + it.n + '</td><td>' +
        photo + '</td><td>' + esc(it.item) + '</td><td>' +
        esc(it.use) + '</td><td>' + esc(it.notes) + '</td></tr>';
    }
    function renderMore(myChain) {
      var stop = Math.min(shown + PAGE_SIZE, items.length);
      var htmlRows = '';
      while (shown < stop) { htmlRows += rowHtml(items[shown]); shown++; }
      tbody.insertAdjacentHTML('beforeend', htmlRows);
      if (document.documentElement.className.indexOf('ready') < 0) {
        document.documentElement.className += ' ready';
      }
      if (hint) {
        hint.textContent = shown >= items.length
          ? (items.length + ' items')
          : ('Showing ' + shown + ' of ' + items.length + ' items');
      }
      if (shown < items.length && myChain === chain) {
        window.setTimeout(function () { renderMore(myChain); }, 120);
      }
    }
    function showReadError() {
      var p = document.createElement('p');
      p.className = 'prop-hint';
      p.textContent = 'FLOODLINE';
      wrap.parentNode.replaceChild(p, wrap);
      if (hint) hint.textContent = '';
    }
    fetch(READMARK + '?t=' + Date.now(), { cache: 'no-store' }).then(function (r) {
      if (!r.ok) throw new Error('read failed');
      return r.text();
    }).then(function (text) {
      items = parseMD(text);
      if (!items.length) throw new Error('read failed');
      chain++;
      tbody.innerHTML = '';
      shown = 0;
      renderMore(chain);
    }).catch(showReadError);
  })();
</script>
"""


def parse_master(text):
    """Rows of the master record, in the file's own order — the same
    reading rules the repository's rebuild program uses."""
    rows = []
    for line in text.split("\n"):
        t = line.strip()
        if not t.startswith("|"):
            continue
        cells = [c.strip() for c in t.split("|")[1:-1]]
        if len(cells) < 5 or not cells[0].isdigit():
            continue
        photos = re.findall(r"!\[.*?\]\((.*?)\)", cells[1])
        rows.append((int(cells[0]), photos, cells[2], cells[3],
                     cells[4]))
    return rows


def read_inputs(page_path, master_path):
    """Step 1: both inputs must stand, in their expected shapes."""
    for path in (page_path, master_path):
        if not os.path.exists(path):
            raise FileNotFoundError("input does not stand: " + path)
    assert os.path.isfile(page_path), "the page input is not a file"
    assert os.path.isfile(master_path), "the record input is not a file"
    with open(page_path, encoding="utf-8") as f:
        page = f.read()
    with open(master_path, encoding="utf-8") as f:
        master = f.read()
    assert 'id="prop-table"' in page, "the standing page holds no table"
    assert "<tbody>" in page and "</tbody>" in page, \
        "the standing page holds no table body"
    assert "getElementById('prop-table')" in page, \
        "the standing page holds no sort program to take out"
    return page, master


def check_rows(page, rows):
    """Step 2: the record's rows stand in display order, and the
    standing page's baked-in rows match the record's count, so the
    fallback the reader never sees is still the true list."""
    if not rows:
        raise ValueError("the master record holds no rows")
    numbers = [r[0] for r in rows]
    assert numbers == sorted(numbers), \
        "the record's rows do not stand in display order"
    body = page[page.find("<tbody>"):page.find("</tbody>")]
    baked = body.count("<tr>")
    if baked != len(rows):
        raise ValueError(
            "the standing page's baked-in rows do not match the "
            "record's count")
    return len(rows)


def transform(page, count):
    """Step 3: make the converted page from the standing one."""
    out = page
    # the reader's hiding rule and the js-on mark, in the head
    out = out.replace("</head>", HEAD_ADD + "</head>", 1)
    # the sort wording and the sort hooks come out; the page never sorts
    out = out.replace(" Tap a column heading to sort.", "", 1)
    out = re.sub(r'<p class="prop-hint">[^<]*</p>',
                 '<p class="prop-hint" id="prop-count">%d items</p>'
                 % count, out, count=1)
    out = out.replace(' aria-label="Mogollon\'s Hearth prop '
                      'inventory, sortable"',
                      ' aria-label="Mogollon\'s Hearth prop inventory"')
    out = out.replace(' data-type="num"', "").replace(
        ' data-type="str"', "")
    out = out.replace('<span class="dir"></span>', "")
    # the sort program comes out whole
    mark = "getElementById('prop-table')"
    at = out.find(mark)
    start = out.rfind("<script>", 0, at)
    end = out.find("</script>", at) + len("</script>")
    assert start >= 0 and end > at, "the sort program was not found"
    out = out[:start] + out[end:].lstrip("\n")
    # the reader program goes in last, before the closing body tag
    script = READER_SCRIPT.replace("FLOODLINE", FLOOD_LINE)
    script = script.replace("READMARK", READ_MARK)
    out = out.replace("</body>", script + "</body>", 1)
    return out


def verify_read_back(out_path, count):
    """Step 4: read the made page back and compare it against what
    the record and the design call for. Returns the page's sha256."""
    with open(out_path, encoding="utf-8") as f:
        made = f.read()
    digest = hashlib.sha256(made.encode("utf-8")).hexdigest()
    assert READ_MARK in made, "the read road does not stand in the page"
    assert FLOOD_LINE in made, "the failed-read line does not stand"
    assert "Tap a column heading to sort" not in made, \
        "the sort wording still stands"
    assert "data-type" not in made, "the sort hooks still stand"
    body = made[made.find("<tbody>"):made.find("</tbody>")]
    assert body.count("<tr>") == count, \
        "the fallback rows do not match the record's count"
    size = os.path.getsize(out_path)
    if size > SIZE_CEILING:
        raise ValueError(
            "the made page passes the settled size ceiling; the "
            "inventory must be split into parts by section before "
            "a page this large can stand")
    return digest, size


def main():
    parser = argparse.ArgumentParser(
        description="Build the reader form of the build page.")
    parser.add_argument("--page", required=True)
    parser.add_argument("--master", required=True)
    parser.add_argument("--out", required=True)
    args = parser.parse_args()
    step = "read and check the inputs"
    try:
        page, master = read_inputs(args.page, args.master)
        step = "count and check the record's rows"
        rows = parse_master(master)
        count = check_rows(page, rows)
        step = "make the converted page"
        made = transform(page, count)
        with open(args.out, "w", encoding="utf-8") as f:
            f.write(made)
        step = "read the made page back"
        digest, size = verify_read_back(args.out, count)
    except Exception as err:
        report_error(program=PROGRAM, step=step, error=err,
                     kind="build failure")
        if os.path.exists(args.out):
            os.remove(args.out)
        print("ERROR at " + step + ": " + str(err))
        print("VERDICT: FAIL")
        return 1
    print("rows counted from the record: " + str(len(rows)))
    print("made page size in bytes: " + str(size))
    print("made page sha256: " + digest)
    print("VERDICT: PASS")
    return 0


if __name__ == "__main__":
    sys.exit(main())
