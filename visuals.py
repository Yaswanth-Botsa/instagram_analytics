import streamlit as st
import requests
import pandas as pd
import os
import json
import plotly.express as px
import plotly.graph_objects as iogo

# --- 1. CONFIGURATION ---
# Replace with your actual credentials
ACCESS_TOKEN = "EAAmhNcRPnt0BQRUv35kMs9C65l9E26Vz3osZBpmuAOgKWUIc9EhT8LqSJjSsLZByXZBmJNv97aJH037xgrwSWWxsZCN7JRuWIFVXaNZCrVlrA14sLq7MYcvfnNIRIm73KcOH6P6QEBkk2ZBgmmBKAidJGcTWcvr1wV3LEI8cNQv1AapWn3cFBzrrq7vwSaHi2PzWZCFCXTpozEaWxuAqPGuvfFEfyII6eG65rRfpM5o0gRgSN1T6ATPZAm5kXRo3hHcP7EIoyZBylkN7scUpxoZA4gzN3t0zrHo7jD"
INSTAGRAM_ACCOUNT_ID = "17841473443996826"
HISTORY_FILE = "history.json"
BASE_URL = "https://graph.facebook.com/v19.0"

# --- 2. PERSISTENCE HELPERS (History) ---
def load_history():
    """Loads history and returns a list of unique links."""
    if os.path.exists(HISTORY_FILE):
        with open(HISTORY_FILE, "r") as f:
            try:
                data = json.load(f)
                return list(dict.fromkeys(data))
            except:
                return []
    return []

def save_to_history(link):
    """Stores the link ONLY if it is unvisited (unique)."""
    history = load_history()
    clean_link = link.split('?')[0].rstrip('/')
    if clean_link and clean_link not in history:
        history.append(clean_link)
        with open(HISTORY_FILE, "w") as f:
            json.dump(history, f)
    return history

# --- 3. API HELPERS ---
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

# --- 4. GRAPHICAL FUNCTIONS (Theory Implementation) ---
def draw_engagement_dist(p_data, insights):
    """Bar Chart: Breakdown of Interactions"""
    df = pd.DataFrame({
        'Metric': ['Likes', 'Comments', 'Saves', 'Shares'],
        'Value': [p_data.get('like_count', 0), p_data.get('comments_count', 0), 
                  insights.get('saved', 0), insights.get('shares', 0)]
    })
    fig = px.bar(df, x='Metric', y='Value', title='📊 Interaction Breakdown',
                 color='Metric', color_discrete_sequence=['#E1306C', '#833AB4', '#FCAF45', '#405DE6'])
    return fig

def draw_virality_funnel(reach, interactions, shares):
    """Funnel Chart: Virality Path"""
    data = dict(number=[reach, interactions, shares], stage=["Reach", "Interactions", "Shares"])
    fig = px.funnel(data, x='number', y='stage', title='🌪️ Virality Funnel')
    fig.update_traces(marker_color='#E1306C')
    return fig

# --- 5. STREAMLIT UI & LAYOUT ---
st.set_page_config(page_title="IG Unified Analytics Pro", layout="wide")

st.markdown("""
    <style>
    .stApp { background-color: #FFFFFF; }
    [data-testid="stMetricValue"] { color: #E1306C !important; font-weight: 800 !important; font-size: 50px !important; line-height: 1.1; }
    [data-testid="stMetricLabel"] { font-weight: 700 !important; font-size: 40px !important; color: #262730 !important; margin-bottom: 15px; }
    .stButton>button { background-color: #E1306C; color: white; border-radius: 20px; font-weight: bold; height: 4em; }
    section[data-testid="stSidebar"] { background-color: #F8F9FA; }
    </style>
    """, unsafe_allow_html=True)

# SIDEBAR: UNIQUE HISTORY
st.sidebar.title("⏳ History")
history_list = load_history()
if history_list:
    for link in reversed(history_list):
        label = link.split('/')[-2] if '/' in link else "Post"
        if st.sidebar.button(f"🔗 {label}", key=link):
            st.session_state['url_input'] = link
    if st.sidebar.button("🗑️ Clear History", use_container_width=True):
        if os.path.exists(HISTORY_FILE): os.remove(HISTORY_FILE)
        st.rerun()

# MAIN INTERFACE
st.title("📸 Unified Instagram Analytics")
url_input = st.text_input("Paste Instagram URL:", value=st.session_state.get('url_input', ""))

if st.button("Generate Analytical Report", use_container_width=True):
    if url_input:
        with st.spinner("Analyzing Content..."):
            mid, mtype = get_media_id_from_url(url_input)
            if mid:
                save_to_history(url_input)
                
                # Fetch Data
                acc = fetch_graph(INSTAGRAM_ACCOUNT_ID, {"fields": "id,name,username,follows_count,followers_count,media_count,has_profile_pic,profile_picture_url"})
                p_data = fetch_graph(mid, {"fields": "like_count,comments_count"})
                metrics_list = "reach,saved,shares,total_interactions"
                if mtype == "VIDEO": metrics_list += ",plays"
                ins_data = fetch_graph(f"{mid}/insights", {"metric": metrics_list})
                insights = {m['name']: m['values'][0]['value'] for m in ins_data.get('data', [])}

                # --- OUTPUT: IDENTITY ---
                st.divider()
                st.subheader("👤 Account Identity Details")
                c1, c2 = st.columns([1, 4])
                with c1: st.image(acc.get("profile_picture_url"), width=150)
                with c2: 
                    st.markdown(f"## Name: **{acc.get('name')}**")
                    st.markdown(f"## Username: **@{acc.get('username')}**")
                
                a1, a2, a3 = st.columns(3)
                a1.metric("👥 Followers", f"{acc.get('followers_count', 0):,}")
                a2.metric("🏃 Following", f"{acc.get('follows_count', 0):,}")
                a3.metric("📷 Total Media", f"{acc.get('media_count', 0):,}")
                
                # --- OUTPUT: PERFORMANCE ---
                st.divider()
                st.subheader("📊 Performance Metrics")
                m1, m2, m3 = st.columns(3)
                m1.metric("❤️ Likes", f"{p_data.get('like_count', 0):,}")
                m2.metric("💬 Comments", f"{p_data.get('comments_count', 0):,}")
                m3.metric("📢 Reach", f"{insights.get('reach', 0):,}")
                
                m4, m5, m6 = st.columns(3)
                m4.metric("🔖 Saved", f"{insights.get('saved', 0):,}")
                m5.metric("🔗 Shares", f"{insights.get('shares', 0):,}")
                m6.metric("🎬 Views" if mtype=="VIDEO" else "👥 Interactions", 
                          f"{insights.get('plays' if mtype=='VIDEO' else 'total_interactions', 0):,}")
                
                # --- OUTPUT: GRAPHICAL REPRESENTATION ---
                st.divider()
                st.subheader("📈 Graphical Analytics")
                g1, g2 = st.columns(2)
                with g1:
                    st.plotly_chart(draw_engagement_dist(p_data, insights), use_container_width=True)
                with g2:
                    st.plotly_chart(draw_virality_funnel(insights.get('reach', 1), 
                                                        insights.get('total_interactions', 0), 
                                                        insights.get('shares', 0)), use_container_width=True)

            else:
                st.error("Post not found. Please verify the URL belongs to your account.")