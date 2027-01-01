import json
import time

import requests

PAGE_URL = "https://sg.trip.com/hotels/detail/?cityEnName=Dunhuang&cityId=11&hotelId=605636&checkIn=2027-06-19&checkOut=2027-06-24"
API_URL = "https://sg.trip.com/restapi/soa2/33269/getHotelRoomListOversea"
UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36"
)


def build_payload():
    stamp = str(int(time.time() * 1000))
    trace = stamp + ".diagApiProbe1"
    return {
        "search": {
            "isRSC": True,
            "isSSR": False,
            "hotelId": 605636,
            "roomId": 0,
            "checkIn": "20270619",
            "checkOut": "20270624",
            "roomQuantity": 1,
            "adult": 2,
            "bookNationalityV1Cookie": "",
            "bookNationalityV1Config": {"maxSliceCount": 3, "cacheTtl": 1728000000},
            "childInfoItems": [],
            "isIjtb": False,
            "priceType": None,
            "hotelUniqueKey": "",
            "mustShowRoomList": [],
            "location": {"geo": {"cityID": 11}},
            "filters": [],
            "meta": {"fgt": -1, "roomkey": "", "minCurr": "", "minPrice": "", "roomToken": ""},
            "hasAidInUrl": False,
            "cancelPolicyType": 0,
            "fixSubhotel": 0,
            "listTraceId": "",
            "abResultEntities": [
                {"key": "221221_IBU_ormlp", "value": "A"},
                {"key": "230815_IBU_pcpto", "value": "B"},
                {"key": "240530_IBU_Opdp", "value": "B"},
                {"key": "241121_IBU_oldr", "value": "B"},
            ],
            "extras": {
                "EnableProductId": "T",
                "loginAB": "",
                "exposeBedInfos": "",
                "enableChildAgeGroup": "T",
                "needEntireSetRoomDesc": "T",
                "closeOnlineRoomListOptimize": True,
                "splitStayRecommend": "T",
                "combineRoomV2Option": "",
                "addBreakfastPolicyMode": "A",
            },
        },
        "head": {
            "platform": "PC",
            "cver": "0",
            "cid": trace,
            "bu": "IBU",
            "group": "trip",
            "aid": "",
            "sid": "",
            "ouid": "",
            "locale": "en-SG",
            "region": "SG",
            "timezone": "8",
            "currency": "SGD",
            "pageId": "10320668147",
            "vid": trace,
            "guid": "",
            "isSSR": False,
            "extension": [
                {"name": "cityId", "value": ""},
                {"name": "checkIn", "value": "2027-06-19"},
                {"name": "checkOut", "value": "2027-06-24"},
            ],
        },
    }


def summarize_api_response(label, r):
    text = r.text
    print(f"[api:{label}] status={r.status_code} final={r.url[:160]} len={len(text)} ctype={r.headers.get('content-type')}", flush=True)
    try:
        j = r.json()
    except Exception:
        print(f"[api:{label}] non-json preview={text[:500]!r}", flush=True)
        return
    status = j.get("ResponseStatus", {})
    data = j.get("data", {}) or {}
    print(f"[api:{label}] Ack={status.get('Ack')} errors={status.get('Errors')} data_keys={list(data.keys())[:15]}", flush=True)
    if not data:
        print(f"[api:{label}] body preview={text[:700]!r}", flush=True)
        return
    phys = data.get("physicRoomMap", {}) or {}
    sales = data.get("saleRoomMap", {}) or {}
    rooms = []
    for sid, s in sales.items():
        pid = str(s.get("physicalRoomId", ""))
        name = (phys.get(pid, {}) or {}).get("name", "")
        pi = s.get("priceInfo", {}) or {}
        rooms.append((name, pi.get("price"), pi.get("displayPrice"), pi.get("currency"), s.get("bookingStatusInfo", {}).get("isBooking")))
    names = {r[0] for r in rooms}
    print(f"[api:{label}] sale_rooms={len(sales)} physic_rooms={len(phys)} unique_named={len(names)} isSoldOut={data.get('isRoomListSoldOut')}", flush=True)
    for name, price, disp, cur, book in rooms:
        if "Flying Sky" in (name or "") or "Gudao" in (name or ""):
            print(f"[api:{label}]   {name[:70]!r} price={price} display={disp!r} cur={cur} booking={book}", flush=True)
    if not rooms:
        print(f"[api:{label}] data preview={json.dumps(data, ensure_ascii=False)[:600]}", flush=True)


def api_probes():
    print("===== API PROBES START =====", flush=True)
    payload = build_payload()
    # 1. Bare request, no cookies / no phantom token.
    try:
        r = requests.post(
            API_URL,
            json=payload,
            headers={
                "User-Agent": UA,
                "Accept": "application/json",
                "Accept-Language": "en-SG,en;q=0.9",
                "Content-Type": "application/json",
                "Origin": "https://sg.trip.com",
                "Referer": PAGE_URL,
                "currency": "SGD",
                "locale": "en-SG",
            },
            timeout=40,
        )
        summarize_api_response("bare", r)
    except Exception as e:
        print(f"[api:bare] ERROR {type(e).__name__}: {e}", flush=True)

    # 2. Session warmed on the hotel page first (gets cookies).
    try:
        s = requests.Session()
        s.headers.update({"User-Agent": UA, "Accept-Language": "en-SG,en;q=0.9"})
        page = s.get(PAGE_URL, timeout=40)
        print(f"[api:warm] page status={page.status_code} len={len(page.text)} cookies={[c.name for c in s.cookies]}", flush=True)
        headers = {
            "Accept": "application/json",
            "Accept-Language": "en-SG,en;q=0.9",
            "Content-Type": "application/json",
            "Origin": "https://sg.trip.com",
            "Referer": PAGE_URL,
            "currency": "SGD",
            "locale": "en-SG",
            "x-ctx-country": "SG",
            "x-ctx-currency": "SGD",
            "x-ctx-locale": "en-SG",
            "x-ctx-ubt-pvid": "1",
            "x-ctx-ubt-sid": "1",
        }
        r = s.post(API_URL, data=json.dumps(payload), headers=headers, timeout=40)
        summarize_api_response("warm", r)
    except Exception as e:
        print(f"[api:warm] ERROR {type(e).__name__}: {e}", flush=True)

    # 3. Session warmed on the homepage then the hotel page.
    try:
        s = requests.Session()
        s.headers.update({"User-Agent": UA, "Accept-Language": "en-SG,en;q=0.9"})
        home = s.get("https://sg.trip.com/", timeout=40)
        page = s.get(PAGE_URL, timeout=40)
        print(f"[api:home-warm] home={home.status_code} page={page.status_code} cookies={[c.name for c in s.cookies]}", flush=True)
        r = s.post(
            API_URL,
            json=payload,
            headers={
                "Accept": "application/json",
                "Origin": "https://sg.trip.com",
                "Referer": PAGE_URL,
                "currency": "SGD",
                "locale": "en-SG",
                "x-ctx-country": "SG",
                "x-ctx-currency": "SGD",
                "x-ctx-locale": "en-SG",
                "x-ctx-ubt-pvid": "1",
                "x-ctx-ubt-sid": "1",
            },
            timeout=40,
        )
        summarize_api_response("home-warm", r)
    except Exception as e:
        print(f"[api:home-warm] ERROR {type(e).__name__}: {e}", flush=True)
    print("===== API PROBES END =====", flush=True)
