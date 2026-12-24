import streamlit as st
import pandas as pd
import folium
from streamlit_folium import st_folium
from datetime import datetime

# ===============================
# 1. Налаштування сторінки
# ===============================
st.set_page_config(page_title="КАРТА ФАКТИЧНОЇ РАДІАЦІЙНОЇ ОБСТАНОВКИ", page_icon="☢️", layout="wide")

st.markdown("""
<style>
#MainMenu, footer, header {visibility: hidden;}
.stButton button {font-weight: bold;}

@media print {
    #MainMenu, footer, header,
    [data-testid="stSidebar"],
    [data-testid="stSidebarNav"],
    [data-testid="stFileUploader"],
    .stButton, .stDownloadButton {
        display: none !important;
    }

    [data-testid="stHorizontalBlock"] {
        display: block !important;
    }

    [data-testid="stHorizontalBlock"] > div:nth-child(2) {
        display: none !important;
    }

    [data-testid="stHorizontalBlock"] > div:nth-child(1) {
        width: 100% !important;
        flex: 0 0 100% !important;
        max-width: 100% !important;
    }

    .main .block-container {
        max-width: 100% !important;
        padding: 0.25rem !important;
    }

    iframe {
        width: 100% !important;
        page-break-inside: avoid;
    }
}
</style>
""", unsafe_allow_html=True)

# ===============================
# 2. Стан програми
# ===============================
if "data" not in st.session_state:
    st.session_state.data = pd.DataFrame(columns=["lat", "lon", "value", "unit", "time"])

if "clicked_coords" not in st.session_state:
    st.session_state.clicked_coords = None

if "map_center" not in st.session_state:
    st.session_state.map_center = [49.0, 31.0]

if "map_zoom" not in st.session_state:
    st.session_state.map_zoom = 6

if "manual_lat" not in st.session_state:
    st.session_state.manual_lat = 50.450100

if "manual_lon" not in st.session_state:
    st.session_state.manual_lon = 30.523400

if "coord_version" not in st.session_state:
    st.session_state.coord_version = 0

# ===============================
# 3. Підпис маркеру
# ===============================
def get_custom_marker_html(value_text, date_text):
    return f"""
<div style="display: inline-block; font-family: Arial; font-size: 10pt; color: blue; font-weight: bold; text-align: center;
            background-color: transparent; text-shadow: -1px -1px 0 #fff,1px -1px 0 #fff,-1px 1px 0 #fff,1px 1px 0 #fff,2px 2px 3px rgba(255,255,255,0.8);">
    <div style="white-space: nowrap; border-bottom: 2px solid blue; padding-bottom: 2px; margin-bottom: 2px;">
        {value_text}
    </div>
    <div style="font-weight: normal;">{date_text}</div>
</div>
"""

# ===============================
# 4. Створення карти
# ===============================
def create_map(df_data, start_lat, start_lon, zoom_val):
    m = folium.Map(location=[start_lat, start_lon], zoom_start=zoom_val, tiles=None, control_scale=True)
    folium.TileLayer('OpenStreetMap', name='Стандартна карта', show=True).add_to(m)
    folium.TileLayer(
        tiles='https://mt1.google.com/vt/lyrs=s&x={x}&y={y}&z={z}',
        attr='Google Satellite', name='Супутник', show=False
    ).add_to(m)

    if st.session_state.clicked_coords:
        folium.Marker(
            [st.session_state.clicked_coords['lat'], st.session_state.clicked_coords['lng']],
            icon=folium.Icon(color="red")
        ).add_to(m)

    if not df_data.empty:
        for day_val in sorted(df_data['time'].unique(), reverse=True):
            group = folium.FeatureGroup(name=f"📅 {day_val}")
            for _, r in df_data[df_data['time'] == day_val].iterrows():
                val_label = f"{float(r['value']):.2f} {r['unit']}"
                date_label = str(r['time'])
                folium.CircleMarker([r.lat, r.lon], radius=6, color="blue", fill=True).add_to(group)
                folium.Marker(
                    [r.lat, r.lon],
                    icon=folium.DivIcon(
                        icon_anchor=(70, 45),
                        html=get_custom_marker_html(val_label, date_label)
                    )
                ).add_to(group)
            group.add_to(m)

    folium.LayerControl(collapsed=False).add_to(m)
    return m

# ===============================
# 5. Інтерфейс ПУЛЬТУ УПРАВЛІННЯ
# ===============================
st.header("☢️ КАРТА ФАКТИЧНОЇ РАДІАЦІЙНОЇ ОБСТАНОВКИ")
col_map, col_gui = st.columns([3, 1])

with col_gui:
    st.subheader("ПУЛЬТ УПРАВЛІННЯ")

    if st.session_state.clicked_coords:
        c_lat = float(st.session_state.clicked_coords['lat'])
        c_lon = float(st.session_state.clicked_coords['lng'])
        st.write(f"Вибрано: {c_lat:.6f}, {c_lon:.6f}")
        row1, row2 = st.columns(2)
        if row1.button("Вставити координати у форму", use_container_width=True):
            st.session_state.manual_lat = round(c_lat, 6)
            st.session_state.manual_lon = round(c_lon, 6)
            st.session_state.coord_version += 1
            st.rerun()
        if row2.button("Виключити маркер на карті", use_container_width=True):
            st.session_state.clicked_coords = None
            st.rerun()

    st.divider()
    st.markdown("### НАНЕСЕННЯ ТОЧКИ ВИМІРЮВАННЯ ВРУЧНУ")
    _v = st.session_state.coord_version
    l1 = st.number_input(
        "Широта",
        format="%.6f",
        value=float(st.session_state.manual_lat),
        key=f"lat_input_{_v}",
    )
    l2 = st.number_input(
        "Довгота",
        format="%.6f",
        value=float(st.session_state.manual_lon),
        key=f"lon_input_{_v}",
    )
    val = st.number_input("Значення", step=0.01, format="%.2f")
    uni = st.selectbox("Одиниця", ["мкЗв/год", "мЗв/год"])
    tim = st.date_input("Дата", value=datetime.now()).strftime("%d.%m.%Y")

    if st.button("Нанести на карту"):
        new_lat = float(l1)
        new_lon = float(l2)
        new_row = pd.DataFrame([{"lat": new_lat, "lon": new_lon, "value": val, "unit": uni, "time": tim}])
        st.session_state.data = pd.concat([st.session_state.data, new_row], ignore_index=True)
        st.session_state.manual_lat = round(new_lat, 6)
        st.session_state.manual_lon = round(new_lon, 6)
        st.session_state.map_center = [new_lat, new_lon]
        st.session_state.map_zoom = max(int(st.session_state.map_zoom), 12)
        st.rerun()

    st.divider()
    st.markdown("### НАНЕСЕННЯ ТОЧОК ВИМІРЮВАННЯ З ТАБЛИЦІ")
    uploaded_file = st.file_uploader("Виберіть CSV", type=["csv"], label_visibility="collapsed")
    if uploaded_file and st.button("Імпортувати з файлу", use_container_width=True):
        try:
            df_new = pd.read_csv(uploaded_file)
            if 'time' in df_new.columns:
                df_new['time'] = pd.to_datetime(df_new['time'], dayfirst=True, errors='coerce').dt.strftime('%d.%m.%Y')
            st.session_state.data = pd.concat([st.session_state.data, df_new], ignore_index=True)
            if not df_new.empty and {'lat', 'lon'}.issubset(df_new.columns):
                last_row = df_new.dropna(subset=['lat', 'lon']).iloc[-1]
                st.session_state.map_center = [float(last_row['lat']), float(last_row['lon'])]
                st.session_state.map_zoom = max(int(st.session_state.map_zoom), 11)
            st.rerun()
        except Exception as e:
            st.error(f"Помилка файлу: {e}")

# ===============================
# 6. Візуалізація карти
# ===============================
with col_map:
    s_lat, s_lon = st.session_state.map_center
    s_zoom = int(st.session_state.map_zoom)

    m = create_map(st.session_state.data, s_lat, s_lon, s_zoom)

    map_output = st_folium(
        m,
        width="100%",
        height=750,
        key="rad_map_pc",
        returned_objects=["last_clicked", "center", "zoom"],
    )

    if isinstance(map_output, dict):
        out_center = map_output.get("center")
        out_zoom = map_output.get("zoom")
        state_changed = False

        if isinstance(out_center, dict) and "lat" in out_center and "lng" in out_center:
            new_center = [round(float(out_center["lat"]), 6), round(float(out_center["lng"]), 6)]
            old_center = [round(float(st.session_state.map_center[0]), 6), round(float(st.session_state.map_center[1]), 6)]
            if new_center != old_center:
                st.session_state.map_center = [float(out_center["lat"]), float(out_center["lng"])]
                state_changed = True

        if isinstance(out_zoom, (int, float)) and 1 <= int(out_zoom) <= 19:
            new_zoom = int(out_zoom)
            if new_zoom != int(st.session_state.map_zoom):
                st.session_state.map_zoom = new_zoom
                state_changed = True

        clicked = map_output.get("last_clicked")
        if clicked and st.session_state.clicked_coords != clicked:
            st.session_state.clicked_coords = clicked
            state_changed = True

        if state_changed:
            st.rerun()

    c1, c2 = st.columns(2)
    if c1.button("Очистити карту", use_container_width=True):
        st.session_state.data = pd.DataFrame(columns=["lat", "lon", "value", "unit", "time"])
        st.session_state.clicked_coords = None
        st.session_state.map_center = [49.0, 31.0]
        st.session_state.map_zoom = 6
        st.rerun()

    if not st.session_state.data.empty:
        st.subheader("Список нанесених точок вимірювання")
        st.dataframe(
            st.session_state.data[['lat', 'lon', 'value', 'unit', 'time']].rename(columns={
                'lat': 'Широта', 'lon': 'Довгота', 'value': 'Значення', 'unit': 'Одиниця', 'time': 'Дата'
            }),
            use_container_width=True
        )

        if c2.button("Зберегти карту у форматі PDF", use_container_width=True):
            st.components.v1.html(
                "<script>window.parent.print();</script>",
                height=0,
                width=0,
            )
        c2.download_button(
            "Завантажити таблицю",
            data=st.session_state.data.to_csv(index=False).encode("utf-8-sig"),
            file_name=f"radiation_data_{datetime.now().strftime('%Y%m%d')}.csv",
            mime="text/csv",
            use_container_width=True,
        )
```[cite: 11]

### Як швидко зберегти файл у терміналі (Linux)
<Steps>
  <Step subtitle="Термінал" title="Створіть файл у папці проєкту">
    Відкрийте термінал у каталозі вашого застосунку та запустіть `cat << 'EOF' > radiation_map_app-v3.py`, вставте код вище і натисніть `Enter`, потім `Ctrl+D`.
    *Verification:* Команда `ls -la radiation_map_app-v3.py` показує файл ненульового розміру.
  </Step>
  <Step subtitle="Python" title="Перевірте синтаксис перед запуском">
    Виконайте `python3 -m py_compile radiation_map_app-v3.py`.
    *Verification:* Команда завершується без повідомлень про помилки.
  </Step>
  <Step subtitle="Streamlit" title="Запустіть карту">
    Виконайте `streamlit run radiation_map_app-v3.py` та перевірте друк у PDF через вікно перегляду браузера.
    *Verification:* У діалозі друку права панель управління не накладається на карту.
  </Step>
</Steps>

<ElicitationsGroup message="Якщо потрібна інша форма передачі файлу або перевірка друку:">
  <Elicitation label="Тільки diff-патч" query="Дай мені лише готовий diff або блок змін для radiation_map_app-v2.py"/>
  <Elicitation label="Перевірити PDF у браузері" query="Права панель все одно вилазить при друку в Chrome або Firefox. Що змінити?"/>
</ElicitationsGroup>
