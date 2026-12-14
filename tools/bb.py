#!/usr/bin/env python3
"""bb: Baby Buddy'ye komut satırından kayıt girer (Katya/Telegram için).

Sadece Python standart kütüphanesi kullanır. Ayarlar:
  BB_URL         Baby Buddy adresi (varsayılan http://127.0.0.1:8000)
  BB_TOKEN_FILE  API anahtarının durduğu dosya (varsayılan /opt/babybuddy/.bb_token)
  BB_TOKEN       Anahtar doğrudan ortam değişkeninde de verilebilir
  BB_TZ          Saat dilimi (varsayılan Europe/Istanbul)

Örnekler:
  bb emzir sol 15            sol göğüs, 15 dakika, şimdi bitti
  bb emzir basla / bb emzir bitti sag
  bb biberon 90              90 ml anne sütü, biberonla
  bb mama 120                120 ml formül mama
  bb bez islak | kaka | ikisi [renk]
  bb uyku basla / bb uyku bitti / bb uyku 13:10-14:30
  bb ozet, bb son, bb geri-al
Her kayda --saat SS:DD eklenebilir (geçmiş saat için).
"""
import argparse
import datetime as dt
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from zoneinfo import ZoneInfo

URL = os.environ.get("BB_URL", "http://127.0.0.1:8000").rstrip("/")
TOKEN_FILE = os.environ.get("BB_TOKEN_FILE", "/opt/babybuddy/.bb_token")
TZ = ZoneInfo(os.environ.get("BB_TZ", "Europe/Istanbul"))
STATE_FILE = os.path.expanduser(os.environ.get("BB_STATE_FILE", "~/.cache/bb_son_kayit.json"))

SIDES = {
    "sol": "left breast",
    "sag": "right breast",
    "sağ": "right breast",
    "ikisi": "both breasts",
    "iki": "both breasts",
}
DIAPER = {
    "islak": (True, False),
    "ıslak": (True, False),
    "cis": (True, False),
    "çiş": (True, False),
    "kaka": (False, True),
    "ikisi": (True, True),
    "karisik": (True, True),
    "karışık": (True, True),
}
COLORS = {
    "siyah": "black",
    "kahve": "brown",
    "kahverengi": "brown",
    "yesil": "green",
    "yeşil": "green",
    "sari": "yellow",
    "sarı": "yellow",
}
TIMER_NAMES = {"emzir": "emzirme", "uyku": "uyku"}
KIND_TR = {
    "feedings": "beslenme",
    "changes": "bez",
    "sleep": "uyku",
    "timers": "sayaç",
    "notes": "not",
    "temperature": "ateş",
    "weight": "kilo",
}
METHOD_TR = {
    "left breast": "sol göğüs",
    "right breast": "sağ göğüs",
    "both breasts": "iki göğüs",
    "bottle": "biberon",
    "parent fed": "kaşıkla",
    "self fed": "kendi yedi",
}
TYPE_TR = {
    "breast milk": "anne sütü",
    "formula": "mama",
    "fortified breast milk": "takviyeli anne sütü",
    "solid food": "ek gıda",
}


class BBError(Exception):
    pass


# ---------------------------------------------------------------- API

def token():
    t = os.environ.get("BB_TOKEN")
    if t:
        return t.strip()
    try:
        with open(TOKEN_FILE) as f:
            return f.read().strip()
    except OSError:
        raise BBError(
            "API anahtarı bulunamadı (%s). Kurulum: sudo bash katya.sh" % TOKEN_FILE
        )


def api(method, path, data=None, params=None):
    url = "%s/api/%s" % (URL, path.lstrip("/"))
    if params:
        url += "?" + urllib.parse.urlencode(params)
    body = json.dumps(data).encode() if data is not None else None
    req = urllib.request.Request(url, data=body, method=method)
    req.add_header("Authorization", "Token " + token())
    req.add_header("Accept", "application/json")
    if body is not None:
        req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=15) as r:
            raw = r.read()
            return json.loads(raw) if raw else None
    except urllib.error.HTTPError as e:
        detail = e.read().decode(errors="replace")
        try:
            detail = json.loads(detail)
            if isinstance(detail, dict):
                detail = "; ".join(
                    "%s: %s" % (k, " ".join(v) if isinstance(v, list) else v)
                    for k, v in detail.items()
                )
        except ValueError:
            if "<html" in detail.lower():
                detail = "HTML yanıt döndü (adres veya izin sorunu olabilir)"
            detail = detail[:300]
        detail = re.sub(r"<[^>]+>", "", str(detail))
        raise BBError("Baby Buddy hata verdi (%s): %s" % (e.code, detail))
    except urllib.error.URLError as e:
        raise BBError("Baby Buddy'ye ulaşılamadı (%s): %s" % (URL, e.reason))


def results(path, params):
    return api("GET", path, params=params).get("results", [])


# ---------------------------------------------------------------- zaman

def now():
    return dt.datetime.now(TZ).replace(microsecond=0)


def parse_clock(text, base=None):
    """'14:30' -> bugünün 14:30'u; gelecekte kalıyorsa dün sayılır."""
    base = base or now()
    try:
        h, m = text.replace(".", ":").split(":")
        t = base.replace(hour=int(h), minute=int(m), second=0)
    except ValueError:
        raise BBError("Saat SS:DD biçiminde olmalı, örn. 14:30 (gelen: %s)" % text)
    if t > base + dt.timedelta(minutes=1):
        t -= dt.timedelta(days=1)
    return t


def iso(t):
    return t.isoformat()


def from_iso(s):
    return dt.datetime.fromisoformat(s.replace("Z", "+00:00")).astimezone(TZ)


def hm(t):
    return t.strftime("%H:%M")


def dur(td):
    mins = int(round(td.total_seconds() / 60))
    if mins < 60:
        return "%d dk" % mins
    return "%d sa %02d dk" % (mins // 60, mins % 60)


def ago(t):
    return dur(now() - t) + " önce"


# ---------------------------------------------------------------- yardımcılar

def child_id(name):
    kids = results("children/", {"limit": 50})
    if not kids:
        raise BBError("Baby Buddy'de kayıtlı çocuk yok. Önce web arayüzünden ekleyin.")
    if name:
        n = name.lower()
        for k in kids:
            if n in (k["first_name"].lower(), k["slug"].lower()):
                return k["id"]
        raise BBError("'%s' adlı çocuk bulunamadı." % name)
    if len(kids) > 1:
        raise BBError(
            "Birden fazla çocuk var, --cocuk ile seçin: "
            + ", ".join(k["first_name"] for k in kids)
        )
    return kids[0]["id"]


def remember(kind, obj):
    try:
        os.makedirs(os.path.dirname(STATE_FILE), exist_ok=True)
        with open(STATE_FILE, "w") as f:
            json.dump({"kind": kind, "id": obj["id"]}, f)
    except OSError:
        pass


def create(kind, data):
    obj = api("POST", kind + "/", data)
    remember(kind, obj)
    return obj


def find_timer(cid, name):
    for t in results("timers/", {"child": cid, "limit": 50}):
        if (t.get("name") or "").lower() == name and t.get("active", True):
            return t
    return None


def event_time(args):
    return parse_clock(args.saat) if args.saat else now()


def say(text):
    print(text)


# ---------------------------------------------------------------- komutlar

def cmd_emzir(args):
    cid = child_id(args.cocuk)
    if args.ne == "basla":
        if find_timer(cid, "emzirme"):
            raise BBError("Zaten açık bir emzirme sayacı var. Bitirmek için: bb emzir bitti sol|sag|ikisi")
        t = create("timers", {"child": cid, "name": "emzirme", "start": iso(event_time(args))})
        return say("Emzirme başladı (%s). Bitince: bb emzir bitti sol|sag|ikisi" % hm(from_iso(t["start"])))
    if args.ne == "bitti":
        side = SIDES.get((args.deger or "").lower())
        if not side:
            raise BBError("Hangi taraf? bb emzir bitti sol|sag|ikisi")
        timer = find_timer(cid, "emzirme")
        if not timer:
            raise BBError("Açık emzirme sayacı yok. Süreyle girmek için: bb emzir sol 15")
        data = {"timer": timer["id"], "type": "breast milk", "method": side}
        if args.saat:
            data = {"child": cid, "start": timer["start"], "end": iso(event_time(args)),
                    "type": "breast milk", "method": side}
            api("DELETE", "timers/%d/" % timer["id"])
        f = create("feedings", data)
        return say("Kaydedildi: emzirme, %s, %s-%s (%s)." % (
            METHOD_TR[side], hm(from_iso(f["start"])), hm(from_iso(f["end"])),
            dur(from_iso(f["end"]) - from_iso(f["start"]))))
    side = SIDES.get(args.ne.lower())
    if not side:
        raise BBError("Kullanım: bb emzir sol|sag|ikisi [dakika]  veya  bb emzir basla|bitti")
    end = event_time(args)
    minutes = int(args.deger) if args.deger else 0
    start = end - dt.timedelta(minutes=minutes)
    create("feedings", {"child": cid, "start": iso(start), "end": iso(end),
                        "type": "breast milk", "method": side})
    extra = ", %d dk" % minutes if minutes else ""
    say("Kaydedildi: emzirme, %s%s, %s." % (METHOD_TR[side], extra, hm(end)))


def _bottle(args, ftype):
    cid = child_id(args.cocuk)
    t = event_time(args)
    data = {"child": cid, "start": iso(t), "end": iso(t), "type": ftype, "method": "bottle"}
    if args.ml is not None:
        data["amount"] = args.ml
    if args.not_:
        data["notes"] = args.not_
    create("feedings", data)
    amt = " %g ml" % args.ml if args.ml is not None else ""
    say("Kaydedildi: biberon,%s %s, %s." % (amt, TYPE_TR[ftype], hm(t)))


def cmd_biberon(args):
    _bottle(args, "formula" if args.mama else "breast milk")


def cmd_mama(args):
    _bottle(args, "formula")


def cmd_ekgida(args):
    cid = child_id(args.cocuk)
    t = event_time(args)
    data = {"child": cid, "start": iso(t), "end": iso(t), "type": "solid food", "method": "parent fed"}
    if args.not_:
        data["notes"] = args.not_
    create("feedings", data)
    say("Kaydedildi: ek gıda, %s%s." % (hm(t), (" (" + args.not_ + ")") if args.not_ else ""))


def cmd_bez(args):
    kind = DIAPER.get(args.tur.lower())
    if not kind:
        raise BBError("Kullanım: bb bez islak|kaka|ikisi [renk]")
    cid = child_id(args.cocuk)
    t = event_time(args)
    data = {"child": cid, "time": iso(t), "wet": kind[0], "solid": kind[1]}
    if args.renk:
        color = COLORS.get(args.renk.lower())
        if not color:
            raise BBError("Renk: sari, yesil, kahve, siyah")
        data["color"] = color
    create("changes", data)
    say("Kaydedildi: bez (%s%s), %s." % (args.tur, ", " + args.renk if args.renk else "", hm(t)))


def cmd_uyku(args):
    cid = child_id(args.cocuk)
    if args.ne == "basla":
        if find_timer(cid, "uyku"):
            raise BBError("Zaten açık bir uyku sayacı var. Uyanınca: bb uyku bitti")
        t = create("timers", {"child": cid, "name": "uyku", "start": iso(event_time(args))})
        return say("Uyku başladı (%s). Uyanınca: bb uyku bitti" % hm(from_iso(t["start"])))
    if args.ne == "bitti":
        timer = find_timer(cid, "uyku")
        if not timer:
            raise BBError("Açık uyku sayacı yok. Aralıkla girmek için: bb uyku 13:10-14:30")
        if args.saat:
            data = {"child": cid, "start": timer["start"], "end": iso(event_time(args))}
            api("DELETE", "timers/%d/" % timer["id"])
        else:
            data = {"timer": timer["id"]}
        if args.sekerleme:
            data["nap"] = True
        s = create("sleep", data)
        return say("Kaydedildi: uyku %s-%s (%s)." % (
            hm(from_iso(s["start"])), hm(from_iso(s["end"])),
            dur(from_iso(s["end"]) - from_iso(s["start"]))))
    if "-" in args.ne:
        a, b = args.ne.split("-", 1)
        end = parse_clock(b)
        start = parse_clock(a, base=end)
        data = {"child": cid, "start": iso(start), "end": iso(end)}
        if args.sekerleme:
            data["nap"] = True
        create("sleep", data)
        return say("Kaydedildi: uyku %s-%s (%s)." % (hm(start), hm(end), dur(end - start)))
    raise BBError("Kullanım: bb uyku basla | bitti | SS:DD-SS:DD")


def cmd_not(args):
    cid = child_id(args.cocuk)
    t = event_time(args)
    create("notes", {"child": cid, "note": " ".join(args.metin), "time": iso(t)})
    say("Not kaydedildi (%s)." % hm(t))


def cmd_ates(args):
    cid = child_id(args.cocuk)
    t = event_time(args)
    create("temperature", {"child": cid, "temperature": args.derece, "time": iso(t)})
    say("Kaydedildi: ateş %g, %s." % (args.derece, hm(t)))


def cmd_kilo(args):
    cid = child_id(args.cocuk)
    create("weight", {"child": cid, "weight": args.kg, "date": now().date().isoformat()})
    say("Kaydedildi: kilo %g." % args.kg)


def _last(path, cid, order_key):
    r = results(path, {"child": cid, "limit": 1, "ordering": "-" + order_key})
    return r[0] if r else None


def cmd_son(args):
    cid = child_id(args.cocuk)
    lines = []
    f = _last("feedings/", cid, "end")
    if f:
        e = from_iso(f["end"])
        what = TYPE_TR.get(f["type"], f["type"]) + ", " + METHOD_TR.get(f["method"], f["method"])
        if f.get("amount"):
            what += ", %g ml" % f["amount"]
        lines.append("Son beslenme: %s (%s) - %s" % (hm(e), ago(e), what))
    c = _last("changes/", cid, "time")
    if c:
        t = from_iso(c["time"])
        k = "ikisi" if c["wet"] and c["solid"] else ("kaka" if c["solid"] else "islak")
        lines.append("Son bez: %s (%s) - %s" % (hm(t), ago(t), k))
    s = _last("sleep/", cid, "end")
    if s:
        e = from_iso(s["end"])
        lines.append("Son uyku: %s-%s, uyanalı %s" % (hm(from_iso(s["start"])), hm(e), dur(now() - e)))
    for t in results("timers/", {"child": cid, "limit": 50}):
        st = from_iso(t["start"])
        lines.append("Açık sayaç: %s, %s'den beri (%s)" % (t.get("name") or "isimsiz", hm(st), dur(now() - st)))
    say("\n".join(lines) or "Henüz kayıt yok.")


def cmd_ozet(args):
    cid = child_id(args.cocuk)
    day = dt.date.fromisoformat(args.gun) if args.gun else now().date()
    start = dt.datetime.combine(day, dt.time(0, 0), TZ)
    end = start + dt.timedelta(days=1)
    rng = {"child": cid, "limit": 500}
    feeds = results("feedings/", dict(rng, start_min=iso(start), start_max=iso(end)))
    changes = results("changes/", dict(rng, date_min=iso(start), date_max=iso(end)))
    sleeps = results("sleep/", dict(rng, end_min=iso(start), start_max=iso(end)))
    ml = sum(f.get("amount") or 0 for f in feeds)
    breast = [f for f in feeds if "breast" in f["method"]]
    breast_min = sum(((from_iso(f["end"]) - from_iso(f["start"])) for f in breast), dt.timedelta())
    wet = sum(1 for c in changes if c["wet"])
    solid = sum(1 for c in changes if c["solid"])
    slept = dt.timedelta()
    for s in sleeps:
        a, b = max(from_iso(s["start"]), start), min(from_iso(s["end"]), end)
        if b > a:
            slept += b - a
    lines = ["%s özeti:" % day.strftime("%d.%m.%Y")]
    lines.append("Beslenme: %d kez (emzirme %d, toplam %s; biberon/mama %g ml)" % (
        len(feeds), len(breast), dur(breast_min), ml))
    lines.append("Bez: %d (ıslak %d, kaka %d)" % (len(changes), wet, solid))
    lines.append("Uyku: %s, %d parça" % (dur(slept), len(sleeps)))
    say("\n".join(lines))


def cmd_geri_al(args):
    try:
        with open(STATE_FILE) as f:
            last = json.load(f)
    except (OSError, ValueError):
        raise BBError("Geri alınacak kayıt yok (bu komutla girilmiş son kayıt bulunamadı).")
    api("DELETE", "%s/%d/" % (last["kind"], last["id"]))
    os.remove(STATE_FILE)
    say("Son kayıt silindi (%s #%d)." % (KIND_TR.get(last["kind"], last["kind"]), last["id"]))


# ---------------------------------------------------------------- argümanlar

def build_parser():
    p = argparse.ArgumentParser(prog="bb", description="Baby Buddy hızlı kayıt")
    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--saat", help="olay saati SS:DD (varsayılan: şimdi)")
    common.add_argument("--cocuk", help="çocuğun adı (tek çocuk varsa gerekmez)")
    common.add_argument("--not", dest="not_", help="not ekle")
    sub = p.add_subparsers(dest="komut", required=True)

    s = sub.add_parser("emzir", parents=[common], help="emzirme")
    s.add_argument("ne", help="sol|sag|ikisi|basla|bitti")
    s.add_argument("deger", nargs="?", help="dakika, ya da 'bitti' için taraf")
    s.set_defaults(fn=cmd_emzir)

    s = sub.add_parser("biberon", parents=[common], help="biberonla anne sütü")
    s.add_argument("ml", type=float, nargs="?")
    s.add_argument("--mama", action="store_true", help="formül mama")
    s.set_defaults(fn=cmd_biberon)

    s = sub.add_parser("mama", parents=[common], help="formül mama (biberon)")
    s.add_argument("ml", type=float, nargs="?")
    s.set_defaults(fn=cmd_mama)

    s = sub.add_parser("ek-gida", parents=[common], help="ek gıda")
    s.set_defaults(fn=cmd_ekgida)

    s = sub.add_parser("bez", parents=[common], help="bez değişimi")
    s.add_argument("tur", help="islak|kaka|ikisi")
    s.add_argument("renk", nargs="?", help="sari|yesil|kahve|siyah")
    s.set_defaults(fn=cmd_bez)

    s = sub.add_parser("uyku", parents=[common], help="uyku")
    s.add_argument("ne", help="basla|bitti|SS:DD-SS:DD")
    s.add_argument("--sekerleme", action="store_true", help="gündüz şekerlemesi")
    s.set_defaults(fn=cmd_uyku)

    s = sub.add_parser("not", parents=[common], help="serbest not")
    s.add_argument("metin", nargs="+")
    s.set_defaults(fn=cmd_not)

    s = sub.add_parser("ates", parents=[common], help="ateş ölçümü")
    s.add_argument("derece", type=float)
    s.set_defaults(fn=cmd_ates)

    s = sub.add_parser("kilo", parents=[common], help="kilo (kg)")
    s.add_argument("kg", type=float)
    s.set_defaults(fn=cmd_kilo)

    s = sub.add_parser("son", parents=[common], help="son kayıtlar ve açık sayaçlar")
    s.set_defaults(fn=cmd_son)

    s = sub.add_parser("ozet", parents=[common], help="günlük özet")
    s.add_argument("--gun", help="YYYY-AA-GG (varsayılan: bugün)")
    s.set_defaults(fn=cmd_ozet)

    s = sub.add_parser("geri-al", parents=[common], help="bu komutla girilen son kaydı sil")
    s.set_defaults(fn=cmd_geri_al)
    return p


def main(argv=None):
    args = build_parser().parse_args(argv)
    try:
        args.fn(args)
    except BBError as e:
        print("HATA: %s" % e, file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
