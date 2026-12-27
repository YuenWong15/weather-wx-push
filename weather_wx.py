import os
import json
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
    today = (datetime.now(timezone.utc) + timedelta(hours=8)).strftime("%Y-%m-%d")

    data = {
        "first": {"value": "今日天气提醒", "color": "#173177"},
        "date": {"value": today, "color": "#173177"},
        "city": {"value": CITY, "color": "#173177"},
        "weather": {"value": condition, "color": "#173177"},
        "temperature": {"value": f"{tmin}°C ~ {tmax}°C", "color": "#173177"},
        "wind": {"value": f"{wind} km/h", "color": "#173177"},
        "remark": {"value": "祝你有美好的一天", "color": "#173177"},
    }
    send_template_message(access_token, data)


if __name__ == "__main__":
    main()
