import streamlit as st
import requests
import pandas as pd
import os
import json

# --- CONFIGURATION ---
ACCESS_TOKEN = "Access_Token"
INSTAGRAM_ACCOUNT_ID = "17841473443996826"
HISTORY_FILE = "history.json"
BASE_URL = "https://graph.facebook.com/v19.0"

# --- PERSISTENCE HELPERS ---
def load_history():
    if os.path.exists(HISTORY_FILE):
        with open(HISTORY_FILE, "r") as f:
            try:
                data = json.load(f)
                return list(dict.fromkeys(data))
            except:
                return []
    return []

def save_to_history(link):
    history = load_history()
    clean_link = link.split('?')[0].rstrip('/')
    if clean_link and clean_link not in history:
        history.append(clean_link)
        with open(HISTORY_FILE, "w") as f:
            json.dump(history, f)
    return history

# --- API HELPER ---
def fetch_graph(endpoint, params=None):
    if params is None: params = {}
    params['access_token'] = ACCESS_TOKEN
    url = f"{BASE_URL}/{endpoint}"
    try:
        response = requests.get(url, params=params)
        return response.json()
    except Exception as e:
        return {"error": {"message": str(e)}}

def get_media_id_from_url(post_url):
    data = fetch_graph(f"{INSTAGRAM_ACCOUNT_ID}/media", {"fields": "id,permalink,shortcode,media_type", "limit": 100})
    if "data" in data:
        clean_code = post_url.split('?')[0].rstrip('/').split('/')[-1]
        for item in data['data']:
            if clean_code == item.get('shortcode') or clean_code in item.get('permalink'):
                return item.get('id'), item.get('media_type')
    return None, None

# --- STREAMLIT UI ---
st.set_page_config(page_title="IG Unified Analytics", layout="wide")

# CUSTOM CSS FOR HUGE LETTERS AND HUGE SYMBOLS
st.markdown("""
    <style>
    .stApp { background-color: #FFFFFF; }
    
    /* TARGETS THE ENTIRE METRIC AREA (Value and Symbol) */
    [data-testid="stMetricValue"] { 
        color: #E1306C !important; 
        font-weight: 800 !important; 
        font-size: 60px !important;  /* Huge size for numbers and icons */
        line-height: 1.2;
    }
    
    /* TARGETS THE LABEL TEXT ABOVE THE METRIC */
    [data-testid="stMetricLabel"] { 
        font-weight: 700 !important; 
        font-size: 24px !important; 
        color: #262730 !important;
        margin-bottom: -10px;
    }
    
    /* CUSTOM BUTTON STYLING */
    .stButton>button { 
        background-color: #E1306C; 
        color: white; 
        border-radius: 20px; 
        font-weight: bold; 
        height: 3em;
    }
    
    section[data-testid="stSidebar"] { background-color: #F8F9FA; }
    </style>
    """, unsafe_allow_html=True)

# --- SIDEBAR: UNIQUE HISTORY ---
st.sidebar.title("⏳ Search History")
history_list = load_history()
if history_list:
    for link in reversed(history_list):
        label = link.split('/')[-2] if '/' in link else "Post"
        if st.sidebar.button(f"🔗 {label}", key=link):
            st.session_state['url_input'] = link
    if st.sidebar.button("🗑️ Clear History"):
        if os.path.exists(HISTORY_FILE): os.remove(HISTORY_FILE)
        st.rerun()

# --- MAIN INTERFACE ---
st.title("📸 Unified Instagram Analytics")

default_url = st.session_state.get('url_input', "")
url_input = st.text_input("Paste Instagram URL:", value=default_url)

if st.button("Generate Analytical Report", use_container_width=True):
    if url_input:
        with st.spinner("Fetching unified metrics..."):
            mid, mtype = get_media_id_from_url(url_input)
            if mid:
                save_to_history(url_input)
                
                # Fetch Data
                acc = fetch_graph(INSTAGRAM_ACCOUNT_ID, {"fields": "id,name,username,biography,follows_count,followers_count,media_count,has_profile_pic,profile_picture_url"})
                p_data = fetch_graph(mid, {"fields": "like_count,comments_count"})
                
                # Insight Metrics
                metrics_list = "reach,saved,shares,total_interactions,accounts_engaged"
                if mtype == "VIDEO": metrics_list += ",plays"
                ins_data = fetch_graph(f"{mid}/insights", {"metric": metrics_list})
                insights = {m['name']: m['values'][0]['value'] for m in ins_data.get('data', [])}

                st.divider()
                st.subheader("👤 Account Identity Details")
                c_id1, c_id2 = st.columns([1, 4])
                with c_id1:
                    if acc.get("has_profile_pic"): st.image(acc.get("profile_picture_url"), width=150)
                with c_id2:
                    st.markdown(f"### Name: **{acc.get('name')}**")
                    st.markdown(f"### Username: **@{acc.get('username')}**")
                
                # ACCOUNT METRICS WITH HUGE SYMBOLS
                a1, a2, a3 = st.columns(3)
                # We put the symbols inside the value part to make them huge
                a1.metric("Followers", f"👥 {acc.get('followers_count', 0):,}")
                a2.metric("Following", f"🏃 {acc.get('follows_count', 0)}")
                a3.metric("Total Media", f"📷 {acc.get('media_count', 0)}")
                
                st.divider()

                # PERFORMANCE METRICS WITH HUGE SYMBOLS
                st.subheader("📊 Performance Metrics")
                m1, m2, m3 = st.columns(3)
                # Symbols placed inside the value f-string to benefit from the large CSS
                m1.metric("Likes", f"❤️ {p_data.get('like_count', 0):,}")
                m2.metric("Comments", f"💬 {p_data.get('comments_count', 0):,}")
                m3.metric("Reach", f"📢 {insights.get('reach', 0):,}")
                
                m4, m5, m6 = st.columns(3)
                m4.metric("Saved", f"🔖 {insights.get('saved', 0):,}")
                m5.metric("Shares", f"🔗 {insights.get('shares', 0):,}")
                
                if mtype == "VIDEO":
                    m6.metric("Views", f"🎬 {insights.get('plays', 0):,}")
                else:
                    m6.metric("Engaged", f"👥 {insights.get('accounts_engaged', 0):,}")

            else:
                st.error("Post not found. Ensure it belongs to your Business Account.")