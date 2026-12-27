import os
import json
import requests
from datetime import datetime, timezone, timedelta

# ===== 城市配置：沈阳 =====
CITY = "沈阳"
LAT = 41.8057
LON = 123.4315

# ===== 从 GitHub Secrets 读取 =====
APPID = os.environ["WX_APPID"]
APPSECRET = os.environ["WX_APPSECRET"]
OPENID_STR = os.environ["WX_OPENID"]
TEMPLATE_ID = os.environ["WX_TEMPLATE_ID"]

# ===== 本地情话库（可自由增删）=====
'''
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
'''

def get_openids():
    raw = OPENID_STR.replace("，", ",")
    ids = [x.strip() for x in raw.split(",") if x.strip()]
    return list(dict.fromkeys(ids))

def get_access_token():
    url = "https://api.weixin.qq.com/cgi-bin/token"
    params = {"grant_type": "client_credential", "appid": APPID, "secret": APPSECRET}
    resp = requests.get(url, params=params, timeout=30).json()
    token = resp.get("access_token")
    if not token:
        raise RuntimeError(f"获取 access_token 失败：{resp}")
    return token

def get_weather():
    url = "https://api.open-meteo.com/v1/forecast"
    params = {
        "latitude": LAT, "longitude": LON,
        "daily": "temperature_2m_max,temperature_2m_min,weathercode,windspeed_10m_max",
        "timezone": "Asia/Shanghai", "forecast_days": 1,
    }
    data = requests.get(url, params=params, timeout=30).json()
    daily = data["daily"]
    tmax, tmin = daily["temperature_2m_max"][0], daily["temperature_2m_min"][0]
    code, wind = daily["weathercode"][0], daily["windspeed_10m_max"][0]
    code_map = {0: "晴", 1: "大致晴朗", 2: "局部多云", 3: "阴", 45: "雾", 48: "雾凇", 51: "小毛毛雨", 53: "毛毛雨", 55: "大毛毛雨", 61: "小雨", 63: "中雨", 65: "大雨", 71: "小雪", 73: "中雪", 75: "大雪", 80: "阵雨", 81: "中阵雨", 82: "强阵雨", 95: "雷暴"}
    condition = code_map.get(code, f"天气码 {code}")
    return tmin, tmax, condition, wind
    
'''
def get_love_word():
    # 直接使用本地情话库，按日期轮换，稳定可靠
    bj_now = datetime.now(timezone.utc) + timedelta(hours=8)
    index = (bj_now.year * 372 + bj_now.month * 31 + bj_now.day) % len(LOVE_WORDS)
    return LOVE_WORDS[index]
'''
# 删掉原来的 LOVE_WORDS 列表和 get_love_word 函数，替换为：

def get_love_word():
    """从一言 API 获取一条随机情话（爱情/情感分类）"""
    url = "https://v1.hitokoto.cn/"
    params = {
        "c": ["aiqing", "emo"],  # 爱情文案 + 情感文案
    }
    try:
        resp = requests.get(url, params=params, timeout=10).json()
        # 一言 API 返回的句子在 "hitokoto" 字段里
        text = resp.get("hitokoto", "").strip()
        if text:
            return text[:30]  # 稍微截断，避免模板消息字段过长
    except Exception as e:
        print(f"获取一言失败：{e}")

    # 如果 API 请求失败，兜底使用一句默认情话
    return "今天也是想你的一天"

def send_template_message(access_token, openid, data):
    url = "https://api.weixin.qq.com/cgi-bin/message/template/send"
    payload = {"touser": openid, "template_id": TEMPLATE_ID, "data": data}
    resp = requests.post(url, params={"access_token": access_token}, json=payload, timeout=30).json()
    print(f"发送给 {openid[:8]}... 结果：", json.dumps(resp, ensure_ascii=False))
    return resp.get("errcode") == 0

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
        "love": {"value": love, "color": "#173177"},  # 使用新的 love 字段
    }

    openids = get_openids()
    print(f"共发现 {len(openids)} 个接收用户")
    success_count = 0
    for openid in openids:
        try:
            if send_template_message(access_token, openid, data):
                success_count += 1
        except Exception as e:
            print(f"发送给 {openid[:8]}... 异常：{e}")

    print(f"发送完成：成功 {success_count} / {len(openids)}")
    if success_count == 0:
        raise SystemExit(1)

if __name__ == "__main__":
    main()
