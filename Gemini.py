import streamlit as st
import pandas as pd
import random
import statistics
import requests
import time
from datetime import datetime

# 🌟 設定寬螢幕模式
st.set_page_config(page_title="早八大逃殺：無情死鬥版", page_icon="💀", layout="wide")

# --- 數據準備 ---
SITE_MAP = {
    'Taipei': '台北', 'Taichung': '台中', 'Kaohsiung': '高雄', 
    'Tainan': '台南', 'Hsinchu': '新竹', 'Taoyuan': '桃園', 
    'Miaoli': '苗栗', 'Keelung': '基隆', 'Yilan': '宜蘭', 'Hualien': '花蓮'
}

def get_aqi_status(val):
    if val <= 50: return "🟢 良好"
    elif val <= 100: return "🟡 普通"
    elif val <= 150: return "🟠 對敏感族群不健康"
    elif val <= 200: return "🔴 對所有族群不健康"
    else: return "🟣 非常不健康"

@st.cache_data(ttl=60) 
def load_realtime_data():
    my_token = "dfbf12d121e070d7d68f0940961d2c3ff54d68e8" 
    cities = list(SITE_MAP.keys())
    records = []
    pub_time = datetime.now().strftime("%Y-%m-%d %H:00")
    try:
        for city in cities:
            r = requests.get(f"https://api.waqi.info/feed/{city}/?token={my_token}", timeout=5).json()
            if r.get('status') == 'ok':
                v = r['data']['iaqi']['pm25']['v']
                records.append({'測站': SITE_MAP[city.capitalize()], 'AQI指數': v, '空氣狀態': get_aqi_status(v)})
                pub_time = r['data']['time']['s']
        return pd.DataFrame(records), pub_time, True
    except:
        fake = [{'測站': SITE_MAP[c], 'AQI指數': v, '空氣狀態': get_aqi_status(v)} for c, v in zip(cities, [25, 65, 88, 120, 45, 55, 30, 99, 10, 200])]
        return pd.DataFrame(fake), pub_time, False

df, publish_time, is_online = load_realtime_data()

# --- 🔄 遊戲控制 ---
def reset_game():
    for key in list(st.session_state.keys()):
        del st.session_state[key]
    st.rerun()

# --- 🎮 初始化狀態 ---
if 'game_step' not in st.session_state: st.session_state.game_step = 0
if 'hp' not in st.session_state: st.session_state.hp = 100
if 'mask_multi' not in st.session_state: st.session_state.mask_multi = 1.0
if 'mask_name' not in st.session_state: st.session_state.mask_name = "尚未裝備"
if 'q2_data' not in st.session_state: st.session_state.q2_data = df['AQI指數'].sample(5).tolist()
if 'q3_routes' not in st.session_state:
    sdf = df.sample(min(5, len(df)))
    st.session_state.q3_routes = dict(zip(sdf['測站'], sdf['AQI指數']))
    st.session_state.q3_order = random.choice([0, 1]) 
if 'sys_msg' not in st.session_state: st.session_state.sys_msg = {}

# --- 核心邏輯 ---
def draw_mask_action():
    masks = [{"n": "🌟 N95防毒面具", "d": 0.0}, {"n": "😷 一般醫療口罩", "d": 0.5}, {"n": "💀 忘記戴口罩", "d": 1.5}]
    item = random.choices(masks, weights=[0.1, 0.4, 0.5])[0]
    st.session_state.mask_multi = item["d"]
    st.session_state.mask_name = item["n"]
    st.session_state.game_step = 1
    st.session_state.sys_msg['l1'] = ("success", f"裝備更新：{item['n']}！")

def random_event_action():
    events = [
        {"desc": "🚛 大車逼車！HP -15", "hp": -15, "multi": 0},
        {"desc": "🚬 二手菸攻擊！倍率變 1.5", "hp": 0, "multi": 1.5},
        {"desc": "🌭 買到大腸包小腸！HP +20", "hp": 20, "multi": 0}
    ]
    ev = random.choice(events)
    st.session_state.hp = min(120, max(0, st.session_state.hp + ev['hp']))
    if ev['multi'] != 0: 
        st.session_state.mask_multi = ev['multi']
        st.session_state.mask_name = "❌ 防禦損壞"
    st.session_state.game_step = 2 
    st.session_state.sys_msg['event'] = ("warning", f"⚡ 事件：{ev['desc']}")

# --- 核心邏輯 (硬核死鬥版) ---

def check_l2():
    # 計算中位數 (必須精準到小數點後兩位)
    correct = round(statistics.median([float(x) for x in st.session_state.q2_data]), 2)
    
    if abs(st.session_state.l2_input - correct) < 0.01:
        # 只有答對才能前進到 Step 3
        st.session_state.game_step = 3 
        st.session_state.sys_msg['l2'] = ("success", "✅ 正確！綠燈亮起，你成功衝出霾害區。")
    else:
        # 答錯扣血，且 game_step 保持在 2
        dmg = int(25 * st.session_state.mask_multi)
        st.session_state.hp -= dmg
        st.session_state.sys_msg['l2'] = ("error", f"❌ 運算錯誤！你在廢氣中多待了一會，HP -{dmg}。不准走，重算！")

def check_l3():
    # 獲取玩家排序
    u_ans = [st.session_state.get(f"ans{i}") for i in range(len(st.session_state.q3_routes))]
    routes = st.session_state.q3_routes
    
    # 判斷正確排序方式
    correct_sort = sorted(routes, key=routes.get, reverse=(st.session_state.q3_order == 1))
    
    # 檢查是否填完
    if len(set(u_ans)) < len(u_ans) or None in u_ans:
        st.session_state.sys_msg['l3'] = ("warning", "⚠️ 導航尚未設定完成或站點重複，不准盲目衝鋒！")
        return

    if u_ans == correct_sort:
        # 只有全對才能進入 Step 5 (結算)
        st.session_state.game_step = 5 
        st.session_state.sys_msg['l3'] = ("success", "🏆 完美避開高濃度區，成功抵達輔大校門！")
    else:
        # 答錯扣血，不顯示正確排序
        avg_aqi = statistics.mean(routes.values())
        dmg = int(avg_aqi * 0.25 * st.session_state.mask_multi)
        st.session_state.hp -= dmg
        st.session_state.sys_msg['l3'] = ("error", f"❌ 導航路徑錯誤！你騎進了霾害最嚴重的熱點，HP -{dmg}。重新規劃路線！")

# --- UI 渲染 ---
with st.sidebar:
    st.title("🫁 生命監視器")
    hp_val = max(0, st.session_state.hp)
    st.progress(min(1.0, hp_val / 100.0), text=f"HP: {hp_val}")
    st.metric("生命值", f"{hp_val}")
    st.write(f"**目前裝備：** {st.session_state.mask_name}")
    if st.session_state.hp <= 0:
        st.error("💀 你已窒息身亡...")
        if st.button("♻️ 投胎重啟"): reset_game()
        st.stop()
    st.divider()
    if st.button("重新開始"): reset_game()

st.title("🏍️ 早八大逃殺：無情死鬥模式")

# 第一關
c1, c2 = st.columns(2)
with c1:
    st.header("📍 第一關：裝備")
    st.button("🎲 抽取口罩", on_click=draw_mask_action, disabled=(st.session_state.game_step >= 1))
    if 'l1' in st.session_state.sys_msg: st.success(st.session_state.sys_msg['l1'][1])
with c2:
    st.header("❓ 事件")
    st.button("⚡ 觸發路況", on_click=random_event_action, disabled=(st.session_state.game_step != 1))
    if 'event' in st.session_state.sys_msg: st.warning(st.session_state.sys_msg['event'][1])

# 第二關 (倒數計時)
if st.session_state.game_step == 2:
    st.header("📍 第二關：紅綠燈地獄")
    if 'timer_start' not in st.session_state: st.session_state.timer_start = time.time()
    remaining = max(0, 60 - int(time.time() - st.session_state.timer_start))
    
    t_box = st.empty()
    if remaining > 0:
        t_box.error(f"⏳ 紅燈倒數：{remaining} 秒")
        col1, col2 = st.columns([2, 1])
        col1.info(f"📊 AQI 數據：{st.session_state.q2_data}")
        with col2:
            st.number_input("中位數：", key="l2_input", step=0.1)
            st.button("提交答案", on_click=check_l2)
        time.sleep(1)
        st.rerun()
    else:
        st.session_state.hp -= int(30 * st.session_state.mask_multi)
        st.session_state.game_step = 3
        st.rerun()

# --- 第三關：導航死鬥 (5 站點排序) ---
if st.session_state.game_step == 3:
    st.header("📍 第三關：導航死鬥")
    order_text = "【淨 ➔ 髒】" if st.session_state.q3_order == 0 else "【髒 ➔ 淨】"
    st.error(f"⚠️ 請依 {order_text} 排序站點！")
    
    target_stations = list(st.session_state.q3_routes.keys())
    st.table(df[df['測站'].isin(target_stations)][['測站', 'AQI指數']])
    
    cols = st.columns(5)
    for i, col in enumerate(cols):
        with col:
            st.selectbox(
                f"第 {i+1} 位", 
                target_stations, 
                key=f"ans{i}",
                index=None,
                placeholder="選擇站點..."
            )
    
    st.button("🏁 衝向終點", on_click=check_l3, type="primary", use_container_width=True)

# --- Step 5：【抵達終點】全人教育結算 ---
if st.session_state.game_step == 5:
    st.divider()
    st.header("🏁 【抵達終點】全人教育結算")
    
    if 'l3' in st.session_state.sys_msg:
        msg_type, msg_text = st.session_state.sys_msg['l3']
        if msg_type == "success": st.success(msg_text)
        else: st.error(msg_text)

    final_hp = st.session_state.hp

    if final_hp > 80:
        st.balloons()
        st.subheader("🌟 【全人健康之星】")
        st.write("你的統計能力與口罩發揮了完美作用！你以極佳的身體狀態進入校園，連早八的課聽起來都像交響樂。")
    elif 0 < final_hp <= 80:
        st.subheader("🤢 【勉強及格】")
        st.write(f"雖然你抵達了教室，但殘餘 HP 僅剩 {final_hp}。肺部隱隱作痛的陰影提醒你，下次導航排序要更認真點。")
    else:
        st.subheader("💀 【精神與你同在】")
        st.error("慘劇發生：你無法承受高濃度 AQI 攻擊，最終在台 1 線（新莊中正路）倒下了。")
        st.write("你的肉體已化為廢氣的一部分，只有準時點名的精神與同學同在。")
        
    if st.button("再戰一局，重新投胎", type="primary"):
        reset_game()