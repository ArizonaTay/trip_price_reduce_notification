import copy
import json

import requests

from diag_api import UA, build_payload

HOTEL_ID = 131689329


def zhangye_payload():
    payload = build_payload()
    payload["search"].update({
        "hotelId": HOTEL_ID,
        "roomId": 0,
        "checkIn": "20270624",
        "checkOut": "20270627",
        "roomQuantity": 1,
        "adult": 2,
        "location": {"geo": {"cityID": 663}},
    })
    payload["head"]["extension"] = [
        {"name": "cityId", "value": "663"},
        {"name": "checkIn", "value": "2027-06-24"},
        {"name": "checkOut", "value": "2027-06-27"},
    ]
    return payload


def summarize(label, r):
    text = r.text
    out = {"status": r.status_code, "len": len(text)}
    try:
        j = r.json()
        data = j.get("data", {}) or {}
        out.update({
            "ack": j.get("ResponseStatus", {}).get("Ack"),
            "spider": data.get("htlSpiderActionErrorCode"),
            "sales": len(data.get("saleRoomMap", {}) or {}),
            "phys": len(data.get("physicRoomMap", {}) or {}),
            "resultid": j.get("ResponseStatus", {}).get("ResultId"),
        })
        phys = data.get("physicRoomMap", {}) or {}
        for sid, sr in (data.get("saleRoomMap", {}) or {}).items():
            if str(sr.get("physicalRoomId")) == "541535595":
                pi = sr.get("priceInfo", {}) or {}
                out["smart"] = [pi.get("price"), pi.get("displayPrice"), pi.get("currency"), sid]
        if not out.get("sales"):
            out["preview"] = text[:180]
    except Exception:
        out["preview"] = text[:220]
    print(f"[api:{label}] {json.dumps(out, ensure_ascii=False)}", flush=True)


def main():
    print("===== ZHANGYE API PROBES START =====", flush=True)
    payload = zhangye_payload()
    detail_url = "https://{}/hotels/detail/?cityEnName=Zhangye&cityId=663&hotelId=131689329&checkIn=2027-06-24&checkOut=2027-06-27"
    domains = [
        "sg.trip.com", "www.trip.com", "us.trip.com", "hk.trip.com",
        "my.trip.com", "uk.trip.com", "au.trip.com", "ca.trip.com", "jp.trip.com",
    ]
    for domain in domains:
        s = requests.Session()
        s.headers.update({"User-Agent": UA, "Accept-Language": "en-SG,en;q=0.9"})
        try:
            home = s.get(f"https://{domain}/", timeout=25)
            p = copy.deepcopy(payload)
            p["head"]["cid"] = p["head"]["vid"] = str(int(__import__("time").time() * 1000)) + ".zhangyeProbe"
            r = s.post(
                f"https://{domain}/restapi/soa2/33269/getHotelRoomListOversea",
                json=p,
                headers={
                    "Accept": "application/json",
                    "Origin": f"https://{domain}",
                    "Referer": detail_url.format(domain),
                    "currency": "SGD",
                    "locale": "en-SG",
                },
                timeout=40,
            )
            summarize(domain + f" home={home.status_code}/{len(home.text)}", r)
        except Exception as e:
            print(f"[api:{domain}] ERROR {type(e).__name__}: {e}", flush=True)

    # sg with extra personalization cookies
    try:
        s = requests.Session()
        s.headers.update({"User-Agent": UA, "Accept-Language": "en-SG,en;q=0.9"})
        s.get("https://sg.trip.com/", timeout=30)
        hdr = {"Content-Type": "application/json", "Accept": "application/json", "Origin": "https://sg.trip.com", "Referer": detail_url.format("sg.trip.com")}
        s.post("https://sg.trip.com/restapi/soa2/37106/userRecognize", json={}, headers=hdr, timeout=30)
        s.post("https://sg.trip.com/restapi/soa2/37106/getPersonalizationData", json={"head": {"platform": "PC", "locale": "en-SG", "currency": "SGD", "region": "SG"}}, headers=hdr, timeout=30)
        s.get(detail_url.format("sg.trip.com"), timeout=40)
        p = copy.deepcopy(payload)
        p["head"]["cid"] = p["head"]["vid"] = str(int(__import__("time").time() * 1000)) + ".zhangyeProbe2"
        r = s.post("https://sg.trip.com/restapi/soa2/33269/getHotelRoomListOversea", json=p, headers={"Accept": "application/json", "Origin": "https://sg.trip.com", "Referer": detail_url.format("sg.trip.com"), "currency": "SGD", "locale": "en-SG"}, timeout=40)
        summarize("sg+personalization cookies=" + ",".join(c.name for c in s.cookies), r)
    except Exception as e:
        print(f"[api:sg+cookies] ERROR {type(e).__name__}: {e}", flush=True)
    print("===== ZHANGYE API PROBES END =====", flush=True)
