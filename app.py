import streamlit as st
import re
import requests
import time
import pandas as pd
import altair as alt
from bs4 import BeautifulSoup
from collections import Counter
from deep_translator import GoogleTranslator
from streamlit_lottie import st_lottie

# ==========================================
# CẤU HÌNH GIAO DIỆN & CSS TÙY CHỈNH
# ==========================================
st.set_page_config(page_title="AI Text Analyzer Pro", page_icon="🔮", layout="wide")

st.markdown("""
<style>
    .gradient-text {
        font-weight: 900;
        background: -webkit-linear-gradient(45deg, #00C9FF, #92FE9D);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        font-size: 45px;
        margin-bottom: -10px;
        animation: fadeIn 2s;
    }
    .sub-text { color: #888; font-size: 18px; margin-bottom: 20px; }
    
    /* Hiệu ứng nhịp đập cho Nút bấm */
    .stButton>button {
        transition: all 0.3s ease;
        border-radius: 8px;
    }
    .stButton>button:hover {
        transform: translateY(-3px);
        box-shadow: 0 10px 20px rgba(0, 201, 255, 0.3);
        border-color: #00C9FF;
    }
    
    .keyword-tag {
        display: inline-block;
        background: linear-gradient(135deg, #2b5876 0%, #4e4376 100%);
        color: white;
        padding: 6px 16px;
        border-radius: 20px;
        margin: 5px;
        font-weight: bold;
        box-shadow: 0 4px 6px rgba(0,0,0,0.2);
        animation: slideUp 0.5s ease-out;
    }
    .summary-box {
        background-color: #1A1A2E;
        border-left: 5px solid #00C9FF;
        padding: 20px;
        border-radius: 5px;
        font-size: 16px;
        line-height: 1.7;
        color: #E6E6E6;
        box-shadow: 0 4px 15px rgba(0,0,0,0.1);
    }
    
    /* Animation cho CSS */
    @keyframes fadeIn { from { opacity: 0; } to { opacity: 1; } }
    @keyframes slideUp { from { transform: translateY(20px); opacity: 0;} to { transform: translateY(0); opacity: 1;} }
</style>
""", unsafe_allow_html=True)

if 'analyzed' not in st.session_state:
    st.session_state.analyzed = False

# ==========================================
# PHẦN 1: TẬP HỢP CÁC HÀM XỬ LÝ LÕI
# ==========================================

def load_lottieurl(url: str):
    """Hàm tải ảnh động Lottie từ Internet"""
    r = requests.get(url)
    if r.status_code != 200: return None
    return r.json()

def extract_text_from_url(url):
    try:
        headers = {'User-Agent': 'Mozilla/5.0'}
        response = requests.get(url, headers=headers)
        soup = BeautifulSoup(response.content, 'html.parser')
        article_text = ' '.join([p.get_text() for p in soup.find_all('p')])
        if len(article_text) < 50: return None, "Không tìm thấy nội dung bài viết."
        return article_text, "Thành công"
    except Exception as e: return None, f"Lỗi: {e}"

def text_statistics(text):
    paragraphs = [p for p in text.split('\n\n') if p.strip()]
    lines = [l for l in text.split('\n') if l.strip()]
    sentences = re.split(r'(?<=[.!?]) +|\n+', text)
    sentences = [s.strip() for s in sentences if len(s.strip()) > 5]
    return len(paragraphs), len(lines), len(sentences), sentences

def text_summarizer(text, sentences, num_sentences=3):
    STOPWORDS = {"i", "me", "my", "myself", "we", "our", "ours", "ourselves", "you", "your", "yours", 
                 "he", "him", "his", "she", "her", "hers", "it", "its", "they", "them", "their", 
                 "what", "which", "who", "whom", "this", "that", "these", "those", "am", "is", "are", 
                 "was", "were", "be", "been", "being", "have", "has", "had", "having", "do", "does", 
                 "did", "doing", "a", "an", "the", "and", "but", "if", "or", "because", "as", "until", 
                 "while", "of", "at", "by", "for", "with", "about", "against", "between", "into", "through", 
                 "during", "before", "after", "above", "below", "to", "from", "up", "down", "in", "out", "on", "off"}

    words = [w for w in re.sub(r'[^a-zA-Z\s]', '', text.lower()).split() if w not in STOPWORDS]
    word_frequencies = Counter(words)
    top_keywords = word_frequencies.most_common(10)
    
    max_freq = max(word_frequencies.values()) if word_frequencies else 1
    for w in word_frequencies: word_frequencies[w] /= max_freq

    sentence_scores = {}
    for sent in sentences:
        score = sum([word_frequencies[w] for w in re.sub(r'[^a-zA-Z\s]', '', sent.lower()).split() if w in word_frequencies])
        sentence_scores[sent] = score

    ranked = sorted(sentence_scores.items(), key=lambda x: x[1], reverse=True)
    return " ".join([item[0] for item in ranked[:num_sentences]]), top_keywords

def translate_to_vietnamese(text):
    try: return GoogleTranslator(source='en', target='vi').translate(text)
    except Exception: return "Lỗi kết nối API Dịch thuật!"

def draw_keyword_chart(top_keys):
    df = pd.DataFrame(top_keys, columns=["Từ khóa", "Tần suất"])
    return alt.Chart(df).mark_bar(cornerRadiusTopRight=10, cornerRadiusBottomRight=10).encode(
        y=alt.Y('Từ khóa:N', sort='-x', title=None),
        x=alt.X('Tần suất:Q', title="Score"),
        # Đã sửa 'cyanblue' thành 'tealblues' (xanh mòng két cực kỳ hợp với theme AI)
        color=alt.Color('Tần suất:Q', scale=alt.Scale(scheme='tealblues'), legend=None),
        tooltip=['Từ khóa', 'Tần suất']
    ).properties(height=350)

def typewriter_effect(text, placeholder):
    """Hiệu ứng gõ chữ như ChatGPT"""
    displayed_text = ""
    for char in text:
        displayed_text += char
        placeholder.markdown(f'<div class="summary-box">{displayed_text}▌</div>', unsafe_allow_html=True)
        time.sleep(0.01) # Tốc độ gõ chữ
    placeholder.markdown(f'<div class="summary-box">{text}</div>', unsafe_allow_html=True)


# ==========================================
# PHẦN 2: BỐ CỤC UI/UX SANG TRỌNG
# ==========================================

with st.sidebar:
    # Chèn Lottie Animation cực ngầu vào Sidebar
    lottie_ai = load_lottieurl("https://lottie.host/9e58e3b5-2fa7-4df6-a664-539cddcdcced/jQY2L69r7I.json")
    if lottie_ai: st_lottie(lottie_ai, height=200, key="ai_brain")
    else: st.image("https://cdn-icons-png.flaticon.com/512/2103/2103423.png", width=120)
    
    st.markdown("<h2 style='text-align: center;'>AI Settings</h2>", unsafe_allow_html=True)
    num_sentences = st.slider("🎯 Độ dài tóm tắt (Câu):", 1, 10, 3)
    st.markdown("---")
    st.caption("🚀 Nexus AI | v3.0 Ultimate")

# HEADER 
st.markdown('<div class="gradient-text">NEXUS AI ANALYZER</div>', unsafe_allow_html=True)
st.markdown('<div class="sub-text">Powered by Natural Language Processing (NLP)</div>', unsafe_allow_html=True)

tab1, tab2, tab3 = st.tabs(["📄 Dán Văn Bản", "🌐 Dán Link Báo", "📂 Tải File .TXT"])

input_text = ""
process_button = False

with tab1:
    text_input = st.text_area("Nhập văn bản Tiếng Anh:", height=150, placeholder="Paste your text here...")
    col1, col2, col3 = st.columns([1,2,1])
    if col2.button("🚀 Khởi chạy AI Engine", use_container_width=True, key="btn1"):
        input_text, process_button = text_input, True

with tab2:
    url_input = st.text_input("Dán link bài viết (Hỗ trợ báo quốc tế):")
    col1, col2, col3 = st.columns([1,2,1])
    if col2.button("🌐 Cào Dữ Liệu & Phân Tích", use_container_width=True, key="btn2"):
        if url_input:
            with st.spinner("🤖 Đang quét mạng lưới web..."):
                scraped_text, status = extract_text_from_url(url_input)
                if scraped_text:
                    input_text, process_button = scraped_text, True
                    st.toast('✅ Đã cào xong dữ liệu Web!', icon='🌐')
                else: st.error(status)
        else: st.warning("Vui lòng dán link!")

with tab3:
    uploaded_file = st.file_uploader("Upload tài liệu (.txt)", type=["txt"])
    col1, col2, col3 = st.columns([1,2,1])
    if col2.button("📂 Đọc File & Phân Tích", use_container_width=True, key="btn3"):
        if uploaded_file: input_text, process_button = uploaded_file.read().decode("utf-8"), True
        else: st.warning("Vui lòng up file!")

# ==========================================
# PHẦN 3: XỬ LÝ LOGIC KÈM HIỆU ỨNG LOADING ĐỈNH CAO
# ==========================================

if process_button and input_text.strip():
    st.toast('Đang khởi tạo thuật toán...', icon='⏳')
    
    progress_bar = st.progress(0)
    status_text = st.empty()
    
    status_text.text("⚙️ Phân tách câu (Tokenization)...")
    time.sleep(0.4)
    progress_bar.progress(30)
    
    status_text.text("🧹 Xóa Stopwords & Lọc Keyword...")
    time.sleep(0.4)
    progress_bar.progress(60)
    
    status_text.text("🧮 Tính toán Vector tần suất câu...")
    num_paras, num_lines, num_sents, sentence_list = text_statistics(input_text)
    summary_result, top_keys = text_summarizer(input_text, sentence_list, num_sentences)
    time.sleep(0.4)
    
    progress_bar.progress(100)
    status_text.text("✨ Hoàn tất!")
    time.sleep(0.3)
    
    status_text.empty()
    progress_bar.empty()
    
    st.session_state.update({"num_paras": num_paras, "num_lines": num_lines, "num_sents": num_sents, 
                             "summary_result": summary_result, "top_keys": top_keys, "analyzed": True})
    
    # Bắn pháo hoa ăn mừng
    st.balloons()
    st.toast('Phân tích NLP thành công!', icon='🎉')

# ==========================================
# PHẦN 4: DASHBOARD KẾT QUẢ GIAO DIỆN HACKER
# ==========================================

if st.session_state.analyzed:
    st.markdown("---")
    
    st.markdown("### 📊 Metrics Overview")
    m1, m2, m3 = st.columns(3)
    m1.metric("Đoạn (Paragraphs)", st.session_state.num_paras)
    m2.metric("Dòng (Lines)", st.session_state.num_lines)
    m3.metric("Câu (Sentences)", st.session_state.num_sents)
    st.markdown("---")

    col_chart, col_summary = st.columns([1, 1.2]) 
    
    with col_chart:
        st.markdown("### 📈 Keyword Analysis")
        tags_html = "".join([f'<span class="keyword-tag">{word}</span>' for word, count in st.session_state.top_keys[:5]])
        st.markdown(tags_html, unsafe_allow_html=True)
        st.write("")
        st.altair_chart(draw_keyword_chart(st.session_state.top_keys), use_container_width=True)
            
    with col_summary:
        st.markdown("### 📑 Executive Summary")
        
        # Gọi hiệu ứng gõ chữ ChatGPT
        summary_placeholder = st.empty()
        typewriter_effect(st.session_state.summary_result, summary_placeholder)
        
        st.write("")
        if st.button("🇻🇳 Dịch sang Tiếng Việt", use_container_width=True):
            with st.spinner("🌍 Đang dịch thuật..."):
                vi_translation = translate_to_vietnamese(st.session_state.summary_result)
                st.markdown("##### 📝 Bản dịch:")
                
                # Hiệu ứng gõ chữ cho cả bản Tiếng Việt
                vi_placeholder = st.empty()
                typewriter_effect(vi_translation, vi_placeholder)