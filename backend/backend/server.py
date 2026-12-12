import json
import os
from datetime import datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MOBILE_FILE = os.path.join(BASE_DIR, "mobile_app", "index.html")
DASHBOARD_FILE = os.path.join(BASE_DIR, "web_dashboard", "index.html")
MANIFEST_FILE = os.path.join(BASE_DIR, "manifest.json")
SW_FILE = os.path.join(BASE_DIR, "sw.js")


def default_state():
    return {
        "patient": {
            "name": "مريض تجريبي - أحمد حسن",
            "age": 42,
            "diagnosis": "Type 2 Diabetes (Demo)",
        },
        "readings": [
            {
                "date": "2026-12-03",
                "time": "08:00",
                "period": "صائم",
                "glucose": 118,
                "nutrition": "إفطار تجريبي خفيف",
                "activity": "متوسط",
                "medicine": "دواء تجريبي صباحي",
                "reminder": "قياس بعد الوجبة",
            },
            {
                "date": "2026-12-03",
                "time": "15:00",
                "period": "بعد الأكل",
                "glucose": 196,
                "nutrition": "وجبة غداء تجريبية",
                "activity": "منخفض",
                "medicine": "دواء تجريبي مسجل",
                "reminder": "مشي خفيف بعد الوجبة",
            },
            {
                "date": "2026-12-04",
                "time": "08:15",
                "period": "صائم",
                "glucose": 124,
                "nutrition": "إفطار تجريبي",
                "activity": "متوسط",
                "medicine": "دواء تجريبي صباحي",
                "reminder": "تذكير اليوم",
            },
            {
                "date": "2026-12-04",
                "time": "15:30",
                "period": "بعد الأكل",
                "glucose": 188,
                "nutrition": "غداء تجريبي",
                "activity": "متوسط",
                "medicine": "دواء تجريبي مسجل",
                "reminder": "مراجعة القراءة",
            },
            {
                "date": "2026-12-05",
                "time": "07:50",
                "period": "صائم",
                "glucose": 112,
                "nutrition": "إفطار تجريبي",
                "activity": "مرتفع",
                "medicine": "دواء تجريبي صباحي",
                "reminder": "استمرار المتابعة",
            },
            {
                "date": "2026-12-06",
                "time": "16:00",
                "period": "بعد الأكل",
                "glucose": 204,
                "nutrition": "وجبة غداء دسمة تجريبية",
                "activity": "منخفض",
                "medicine": "دواء تجريبي مسجل",
                "reminder": "تذكير مراجعة القراءة",
            },
            {
                "date": "2026-12-07",
                "time": "23:00",
                "period": "قبل النوم",
                "glucose": 132,
                "nutrition": "عشاء خفيف تجريبي",
                "activity": "متوسط",
                "medicine": "دواء تجريبي ليلي",
                "reminder": "تذكير النوم",
            },
        ],
    }


STATE = default_state()


def analyze_readings(readings):
    if not readings:
        return {
            "stats": {"count": 0, "avg": 0, "max": 0, "min": 0},
            "summary": "لا توجد قراءات مسجلة حالياً لتحليل الأنماط (بيانات تجريبية).",
            "tips": [
                "هذه مخرجات تحليلية مبسطة على بيانات تجريبية فقط وليست استشارة طبية.",
                "تسجيل القراءات مع توقيتها والوجبات والنشاط يساعد في فهم الأنماط بوضوح.",
            ],
        }

    vals = [float(r.get("glucose", 0)) for r in readings]
    count = len(vals)
    avg = round(sum(vals) / count, 1)
    max_v = max(vals)
    min_v = min(vals)
    high_count = sum(1 for v in vals if v >= 180)
    post_meal_high = sum(
        1 for r in readings if r.get("period") == "بعد الأكل" and float(r.get("glucose", 0)) >= 180
    )

    summary = (
        f"تم رصد {high_count} قراءات مرتفعة (180 mg/dL فأكثر) من أصل {count} قراءات تجريبية"
        + (f"، منها {post_meal_high} بعد الأكل." if post_meal_high else ".")
        + f" المتوسط العام {avg} mg/dL مقارنة بأقل قراءة {min_v} mg/dL وأعلى قراءة {max_v} mg/dL."
    )

    tips = [
        "هذه مخرجات تحليلية مبسطة على بيانات تجريبية فقط وليست استشارة طبية أو توجيهات علاجية.",
        "مراجعة توقيت قياس السكر بعد الوجبات ومستوى النشاط اليومي تساعد في فهم الأنماط بوضوح.",
    ]

    return {
        "stats": {
            "count": count,
            "avg": avg,
            "max": int(max_v) if max_v.is_integer() else max_v,
            "min": int(min_v) if min_v.is_integer() else min_v,
        },
        "summary": summary,
        "tips": tips,
    }


class Handler(BaseHTTPRequestHandler):
    def _set_cors(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")

    def _send_json(self, payload, status=200):
        raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self._set_cors()
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def _send_file(self, path, content_type):
        if not os.path.exists(path):
            self.send_response(404)
            self.end_headers()
            return
        with open(path, "rb") as f:
            raw = f.read()
        self.send_response(200)
        self._set_cors()
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_OPTIONS(self):
        self.send_response(204)
        self._set_cors()
        self.end_headers()

    def do_GET(self):
        path = urlparse(self.path).path
        if path in ("/", "/mobile", "/mobile_app/index.html"):
            self._send_file(MOBILE_FILE, "text/html; charset=utf-8")
        elif path in ("/dashboard", "/web_dashboard/index.html"):
            self._send_file(DASHBOARD_FILE, "text/html; charset=utf-8")
        elif path == "/manifest.json":
            self._send_file(MANIFEST_FILE, "application/manifest+json; charset=utf-8")
        elif path == "/sw.js":
            self._send_file(SW_FILE, "application/javascript; charset=utf-8")
        elif path == "/api/state":
            self._send_json(
                {
                    "patient": STATE["patient"],
                    "readings": STATE["readings"],
                    "ai_analysis": analyze_readings(STATE["readings"]),
                }
            )
        else:
            self.send_response(404)
            self.end_headers()

    def do_POST(self):
        global STATE
        path = urlparse(self.path).path
        length = int(self.headers.get("Content-Length", 0))
        body = json.loads(self.rfile.read(length).decode("utf-8")) if length > 0 else {}

        if path == "/api/patient":
            if body.get("name"):
                STATE["patient"]["name"] = str(body["name"])
            if body.get("age") not in (None, ""):
                STATE["patient"]["age"] = int(body["age"])
            if body.get("diagnosis"):
                STATE["patient"]["diagnosis"] = str(body["diagnosis"])
            self._send_json({"ok": True, "patient": STATE["patient"]})
        elif path == "/api/readings":
            now = datetime.now()
            entry = {
                "date": body.get("date") or now.strftime("%Y-%m-%d"),
                "time": body.get("time") or now.strftime("%H:%M"),
                "period": body.get("period") or "عشوائي",
                "glucose": float(body.get("glucose", 120)),
                "nutrition": body.get("nutrition") or "غير محدد",
                "activity": body.get("activity") or "متوسط",
                "medicine": body.get("medicine") or "غير مسجل",
                "reminder": body.get("reminder") or "بدون تذكير",
            }
            STATE["readings"].append(entry)
            self._send_json(
                {"ok": True, "reading": entry, "ai_analysis": analyze_readings(STATE["readings"])}
            )
        elif path == "/api/reset":
            STATE = default_state()
            self._send_json({"ok": True})
        else:
            self.send_response(404)
            self.end_headers()

    def log_message(self, format, *args):
        return


def main():
    host = "0.0.0.0"
    port = int(os.environ.get("PORT", 8000))
    server = ThreadingHTTPServer((host, port), Handler)
    print(f"Smart Diabetes Server running at http://127.0.0.1:{port} (LAN: 0.0.0.0:{port})")
    print(f"Mobile App: http://127.0.0.1:{port}/mobile")
    print(f"Web Dashboard: http://127.0.0.1:{port}/dashboard")
    server.serve_forever()


if __name__ == "__main__":
    main()
