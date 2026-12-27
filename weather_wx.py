import os
import json
import random
import requests
from datetime import datetime, timezone, timedelta

# ===== 修改成你的城市 =====
CITY = "北京"
LAT = 39.9042
LON = 116.4074

# ===== 从 GitHub Secrets 读取 =====
APPID = os.environ["WX_APPID"]
APPSECRET = os.environ["WX_APPSECRET"]
OPENID = os.environ["WX_OPENID"]
TEMPLATE_ID = os.environ["WX_TEMPLATE_ID"]

# ===== 本地情话库（可自行增删，建议每句不超过 20~25 字）=====
LOVE_WORDS = [
    "今天也是想你的一天",
    "风很温柔，你也是",
    "愿你今天开心，像我想你一样",
    "三餐四季，都想和你一起",
    "天气在变，喜欢你的心不变",
    "记得多喝水，也记得想我",
    "你是我每天醒来第一件想的事",
    "不管晴雨，你都是我的好天气",
    "今天的你，一定也很可爱",
    "慢慢来，我一直在",
]


def get_access_token():
    url = "https://api.weixin.qq.com/cgi-bin/token"
    params = {
        "grant_type": "client_credential",
        "appid": APPID,
        "secret": APPSECRET,
    }
    resp = requests.get(url, params=params, timeout=30).json()
    token = resp.get("access_token")
    if not token:
        raise RuntimeError(f"获取 access_token 失败：{resp}")
    return token


def get_weather():
    url = "https://api.open-meteo.com/v1/forecast"
    params = {
        "latitude": LAT,
        "longitude": LON,
        "daily": "temperature_2m_max,temperature_2m_min,weathercode,windspeed_10m_max",
        "timezone": "Asia/Shanghai",
        "forecast_days": 1,
    }
    data = requests.get(url, params=params, timeout=30).json()
    daily = data["daily"]

    tmax = daily["temperature_2m_max"][0]
    tmin = daily["temperature_2m_min"][0]
    code = daily["weathercode"][0]
    wind = daily["windspeed_10m_max"][0]

    code_map = {
        0: "晴", 1: "大致晴朗", 2: "局部多云", 3: "阴",
        45: "雾", 48: "雾凇", 51: "小毛毛雨", 53: "毛毛雨",
        55: "大毛毛雨", 61: "小雨", 63: "中雨", 65: "大雨",
        71: "小雪", 73: "中雪", 75: "大雪", 80: "阵雨",
        81: "中阵雨", 82: "强阵雨", 95: "雷暴",
    }
    condition = code_map.get(code, f"天气码 {code}")
    return tmin, tmax, condition, wind


def get_love_word():
    """
    优先尝试免费情话 API，失败则按当天日期从本地情话库轮换。
    如果想 100% 稳定，也可以直接只用本地轮换。
    """
    try:
        resp = requests.get("https://api.vvhan.com/api/text/love", timeout=10).json()
        text = resp.get("data", {}).get("text")
        if text:
            return text
    except Exception:
        pass

    # 按北京时间日期固定轮换，保证同一天内容一致
    bj_now = datetime.now(timezone.utc) + timedelta(hours=8)
    index = (bj_now.year * 372 + bj_now.month * 31 + bj_now.day) % len(LOVE_WORDS)
    return LOVE_WORDS[index]


def send_template_message(access_token, data):
    url = "https://api.weixin.qq.com/cgi-bin/message/template/send"
    payload = {
        "touser": OPENID,
        "template_id": TEMPLATE_ID,
        "data": data,
    }
    resp = requests.post(
        url,
        params={"access_token": access_token},
        json=payload,
        timeout=30,
    ).json()
    print("发送结果：", json.dumps(resp, ensure_ascii=False))
    if resp.get("errcode") != 0:
        raise SystemExit(1)


def main():
    access_token = get_access_token()
    tmin, tmax, condition, wind = get_weather()
    love = get_love_word()

    today = (datetime.now(timezone.utc) + timedelta(hours=8)).strftime("%Y-%m-%d")

        data = {
        "first": {"value": "今日天气提醒", "color": "#173177"},
        "date": {"value": today, "color": "#173177"},
        "city": {"value": CITY, "color": "#173177"},
        "weather": {"value": condition, "color": "#173177"},
        "temperature": {"value": f"{tmin}°C ~ {tmax}°C", "color": "#173177"},
        "wind": {"value": f"{wind} km/h", "color": "#173177"},
        "love": {"value": love, "color": "#ff69b4"},
        "remark": {"value": "祝你有美好的一天", "color": "#173177"},
    }

    send_template_message(access_token, data)


if __name__ == "__main__":
    main()
