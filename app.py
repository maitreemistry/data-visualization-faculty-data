
import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import re
from collections import Counter

try:
    from wordcloud import WordCloud, STOPWORDS
    import matplotlib.pyplot as plt
    WORDCLOUD_AVAILABLE = True
except Exception:
    WordCloud = None
    STOPWORDS = set()
    plt = None
    WORDCLOUD_AVAILABLE = False

st.set_page_config(page_title="Research Dashboard", layout="wide")

# =========================
# LOAD + CLEAN DATA
# =========================
@st.cache_data
def load_data():
    excel_file = "Protected_Deparment_FactSheet-2.xlsx"

    df_dict = pd.read_excel(excel_file, sheet_name=None, header=1)

    all_data = []

    for sheet_name, df in df_dict.items():
        if sheet_name == 'Sheet1' or df.empty:
            continue

        df.columns = df.columns.str.strip().str.title()

        year_col = next((col for col in df.columns if 'Year' in col), None)
        status_col = next((col for col in df.columns if 'Status' in col), None)
        quartile_col = next((col for col in df.columns if 'Quartile' in col), None)
        category_col = next((col for col in df.columns if 'Category' in col), None)
        primary_col = next((col for col in df.columns if 'Primary' in col), None)
        title_col = next((col for col in df.columns if 'Title' in col), None)

        df_clean = pd.DataFrame()
        df_clean['Faculty'] = [sheet_name] * len(df)

        if year_col:
            df_clean['Year'] = pd.to_numeric(df[year_col], errors='coerce')
        if status_col:
            df_clean['Status'] = df[status_col].astype(str).str.strip().str.title()
        if quartile_col:
            df_clean['Quartile'] = df[quartile_col].astype(str).str.strip().str.upper()
        if category_col:
            df_clean['Category'] = df[category_col].astype(str).str.strip().str.title()
        if primary_col:
            df_clean['Primary'] = df[primary_col].astype(str).str.strip().str.title()
        if title_col:
            df_clean['Title'] = df[title_col].astype(str).str.strip()

        df_clean = df_clean.dropna(subset=['Year'], how='all')

        if not df_clean.empty:
            all_data.append(df_clean)

    master_df = pd.concat(all_data, ignore_index=True)

    master_df = master_df[master_df['Year'] > 1900]

    master_df['Status'] = master_df['Status'].replace({'Nan': 'Unknown', 'None': 'Unknown'})
    master_df['Quartile'] = master_df['Quartile'].replace({'NAN': 'Unknown', 'NONE': 'Unknown'})

    # DOMAIN EXTRACTION
    words_list = []
    for t in master_df['Title'].dropna():
        clean_text = re.sub(r'[^a-zA-Z\s]', '', str(t)).lower()
        words_list.extend([w for w in clean_text.split() if w not in STOPWORDS and len(w) > 3])

    top_words = [k for k, v in Counter(words_list).most_common(10)]

    def extract_domain(title):
        t = str(title).lower()
        for w in top_words:
            if w in t:
                return w.title()
        return "Other"

    master_df['Domain'] = master_df['Title'].apply(extract_domain)

    return master_df


master_df = load_data()

st.title("📊 Research Publications Dashboard")

# =========================
# FILTERS
# =========================
years = sorted(master_df['Year'].dropna().unique())
faculties = master_df['Faculty'].unique()

selected_year = st.sidebar.multiselect("Year", years, default=years)
selected_faculty = st.sidebar.multiselect("Faculty", faculties, default=faculties)

df = master_df[
    (master_df['Year'].isin(selected_year)) &
    (master_df['Faculty'].isin(selected_faculty))
]

# =========================
# KPI
# =========================
c1, c2, c3 = st.columns(3)
c1.metric("Total Publications", len(df))
c2.metric("Faculty", df['Faculty'].nunique())
c3.metric("Years", df['Year'].nunique())

# =========================
# 1. Faculty Bar
# =========================
fac_counts = df['Faculty'].value_counts().reset_index()
fac_counts.columns = ['Faculty', 'Count']
st.plotly_chart(px.bar(fac_counts, x='Faculty', y='Count', color='Faculty'))

# =========================
# 2. Trend + Forecast
# =========================
year_counts = df['Year'].value_counts().reset_index()
year_counts.columns = ['Year', 'Count']
year_counts = year_counts.sort_values('Year')

z = np.polyfit(year_counts['Year'], year_counts['Count'], 1)
p = np.poly1d(z)

future_years = [year_counts['Year'].max() + i for i in range(1, 4)]
predictions = [p(y) for y in future_years]

fig = make_subplots()
fig.add_trace(go.Scatter(x=year_counts['Year'], y=year_counts['Count'], mode='lines+markers'))
fig.add_trace(go.Scatter(x=future_years, y=predictions, mode='lines+markers'))

st.plotly_chart(fig)

# =========================
# 3. Cumulative
# =========================
year_counts['Cumulative'] = year_counts['Count'].cumsum()
st.plotly_chart(px.area(year_counts, x='Year', y='Cumulative'))

df['Status'] = df['Status'].astype(str).str.strip()

# Keep only valid statuses-----------------------------------------------------
valid_status = ['Published','Submitted', 'Completed', 'Ongoing', 'Accepted']

df['Status'] = df['Status'].apply(
    lambda x: x if x in valid_status else 'Other'
)

# =========================
# 4. Status Pie
# =========================
# stat_counts = df[df['Status'] != 'Unknown']['Status'].value_counts().reset_index()
# stat_counts.columns = ['Status', 'Count']
# st.plotly_chart(px.pie(stat_counts, names='Status', values='Count'))

# ------------------------------------------------------------------------------------------
stat_counts = df['Status'].value_counts().reset_index()
stat_counts.columns = ['Status', 'Count']

fig = px.pie(stat_counts,
             names='Status',
             values='Count',
             title="Clean Status Distribution")

st.plotly_chart(fig, use_container_width=True)


# ////////////////////////////////////
df['Category'] = df['Category'].astype(str).str.strip()

valid_categories = [
    'Conference',
    'Journal',
    'Book Chapter',
    'Product Patent',
    'Process Patent',
    'Design Patent',
    'Copyright'
]

df['Category'] = df['Category'].apply(
    lambda x: x if x in valid_categories else 'Other'
)
# =========================
# 5. Category Pie
# =========================
# cat_counts = df[df['Category'] != 'Nan']['Category'].value_counts().reset_index()
# cat_counts.columns = ['Category', 'Count']
# st.plotly_chart(px.pie(cat_counts, names='Category', values='Count'))

cat_counts = df['Category'].value_counts().reset_index()
cat_counts.columns = ['Category', 'Count']

fig = px.pie(cat_counts,
             names='Category',
             values='Count',
             title="Clean Category Distribution")

st.plotly_chart(fig, use_container_width=True)

# =========================
# 6. Quartile Funnel
# =========================
q_df = df[df['Quartile'].isin(['Q1','Q2','Q3','Q4'])]
q_counts = q_df['Quartile'].value_counts().reset_index()
q_counts.columns = ['Quartile', 'Count']
st.plotly_chart(px.funnel(q_counts, x='Count', y='Quartile'))

# =========================
# 7. Sunburst
# =========================
st.plotly_chart(px.sunburst(q_df, path=['Year', 'Quartile']))

# =========================
# 8. Heatmap
# =========================
heatmap_data = pd.crosstab(q_df['Faculty'], q_df['Quartile'])
st.plotly_chart(px.imshow(heatmap_data, text_auto=True))

# =========================
# 9. Treemap
# =========================
domain_counts = df[df['Domain'] != "Other"]['Domain'].value_counts().reset_index()
domain_counts.columns = ['Domain', 'Count']
st.plotly_chart(px.treemap(domain_counts, path=['Domain'], values='Count'))

# =========================
# 10. WordCloud
# =========================
words_list = []
for t in df['Title'].dropna():
    clean_text = re.sub(r'[^a-zA-Z\s]', '', str(t)).lower()
    words_list.extend([w for w in clean_text.split() if w not in STOPWORDS and len(w) > 3])

if words_list:
    if WORDCLOUD_AVAILABLE:
        wc = WordCloud(width=1000, height=500).generate_from_frequencies(Counter(words_list))
        fig_wc, ax = plt.subplots(figsize=(10,5))
        ax.imshow(wc)
        ax.axis("off")
        st.pyplot(fig_wc)
    else:
        st.info("WordCloud is unavailable in this environment, showing keyword charts only.")

# =========================
# 11. Domain Trend
# =========================
domain_year = df[df['Domain'] != "Other"].groupby(['Year','Domain']).size().reset_index(name='Count')
st.plotly_chart(px.area(domain_year, x='Year', y='Count', color='Domain'))

# =========================
# 12. Top Keywords
# =========================
top_words = Counter(words_list).most_common(10)
top_df = pd.DataFrame(top_words, columns=['Word', 'Count'])
st.plotly_chart(px.bar(top_df, x='Word', y='Count', color='Word'))

