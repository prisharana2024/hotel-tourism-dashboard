import streamlit as st
import pandas as pd
import numpy as np
import requests
import matplotlib.pyplot as plt
import seaborn as sns

# --- Page config ---
st.set_page_config(page_title="Hotel & Tourism Dashboard", layout="wide")
st.title("🏨 Hotel & Tourism Insights Dashboard")

# --- Helper function to load CSV safely ---
def load_csv(uploaded_file):
    try:
        df = pd.read_csv(uploaded_file)
        st.success(f"Loaded: {uploaded_file.name} ✅")
        return df
    except Exception as e:
        st.error(f"❌ Failed to load data: {e}")
        return None

# --- Upload sections ---
st.sidebar.header("📂 Upload Data Files")
hotels_file = st.sidebar.file_uploader("Upload Hotel-level CSV (with price)", type=["csv"])
city_file = st.sidebar.file_uploader("Upload Master City-level CSV (with FTV/DTV & Year)", type=["csv"])

df_hotels, df_city = None, None
if hotels_file:
    df_hotels = load_csv(hotels_file)
if city_file:
    df_city = load_csv(city_file)

# --- Hotel Dataset Filters & Display ---
if df_hotels is not None:
    df_hotels.columns = df_hotels.columns.str.strip().str.lower()

    if "rating" not in df_hotels.columns:
        if "site_review_rating" in df_hotels.columns:
            df_hotels["rating"] = df_hotels["site_review_rating"]
        elif "hotel_star_rating" in df_hotels.columns:
            df_hotels["rating"] = df_hotels["hotel_star_rating"]
        else:
            df_hotels["rating"] = 0

    if "price_inr" not in df_hotels.columns:
        df_hotels["price_inr"] = np.nan

    st.sidebar.header("🔍 Hotel Filters")
    states = df_hotels["state"].dropna().unique().tolist()
    selected_state = st.sidebar.selectbox("Select State", ["All"] + sorted(states))

    if selected_state != "All":
        cities = df_hotels[df_hotels["state"] == selected_state]["city"].dropna().unique().tolist()
    else:
        cities = df_hotels["city"].dropna().unique().tolist()
    selected_city = st.sidebar.selectbox("Select City", ["All"] + sorted(cities))

    cat_col = "hotel_category" if "hotel_category" in df_hotels.columns else None
    if cat_col:
        categories = df_hotels[cat_col].dropna().unique().tolist()
        selected_cat = st.sidebar.multiselect("Select Category", sorted(categories))
    else:
        selected_cat = []

    min_rating = st.sidebar.slider("Minimum Rating", 0.0, 5.0, 0.0, 0.5)
    price_max = int(df_hotels["price_inr"].max() or 50000)
    price_range = st.sidebar.slider("Price Range (INR)", 0, price_max, (0, price_max))

    hv = df_hotels.copy()
    if selected_state != "All":
        hv = hv[hv["state"] == selected_state]
    if selected_city != "All":
        hv = hv[hv["city"] == selected_city]
    if selected_cat:
        hv = hv[hv[cat_col].isin(selected_cat)]
    hv = hv[hv["rating"].fillna(0) >= min_rating]
    hv = hv[(hv["price_inr"] >= price_range[0]) & (hv["price_inr"] <= price_range[1])]

    st.subheader("📋 Filtered Hotels")
    st.dataframe(hv, use_container_width=True)
    st.markdown(f"**Total Hotels Displayed:** {len(hv)}")
    st.markdown(f"**Average Price (INR):** {hv['price_inr'].mean():.2f}")

    st.subheader("📊 Hotel Insights Graphs")
    sns.set_style("whitegrid")  # clean background
    col1, col2 = st.columns(2)
    with col1:
        fig, ax = plt.subplots(figsize=(6,4))
        sns.histplot(hv["price_inr"].dropna(), bins=30, color="#FFB6C1", edgecolor="white", ax=ax)
        ax.set_xlabel("Price (INR)")
        ax.set_ylabel("Number of Hotels")
        ax.set_title("Price Distribution")
        st.pyplot(fig)
    with col2:
        fig, ax = plt.subplots(figsize=(6,4))
        sns.scatterplot(data=hv, x="rating", y="price_inr", hue=cat_col if cat_col else None,
                        palette="pastel", s=100, edgecolor="black", ax=ax)
        ax.set_xlabel("Rating")
        ax.set_ylabel("Price (INR)")
        ax.set_title("Rating vs Price")
        ax.legend(title=cat_col if cat_col else "", bbox_to_anchor=(1,1))
        st.pyplot(fig)

    if selected_city != "All":
        st.subheader(f"🌤️ Real-Time Weather for {selected_city}")
        api_key = "46985f2f261b57f96bed32764bc47073"
        url = f"http://api.openweathermap.org/data/2.5/weather?q={selected_city}&units=metric&appid={api_key}"
        try:
            response = requests.get(url)
            data = response.json()
            if data.get("main"):
                temp = data["main"]["temp"]
                humidity = data["main"]["humidity"]
                weather_desc = data["weather"][0]["description"]
                st.markdown(f"**Temperature:** {temp}°C")
                st.markdown(f"**Humidity:** {humidity}%")
                st.markdown(f"**Description:** {weather_desc}")
            else:
                st.warning("Weather info not found for the selected city.")
        except Exception as e:
            st.error(f"Error fetching weather: {e}")
    else:
        st.info("Select a city to see real-time weather info.")

# --- Master City Dataset Filters + FTV/DTV Summary ---
if df_city is not None:
    df_city.columns = df_city.columns.str.strip().str.lower()
    
    year_col = [c for c in df_city.columns if c.lower() in ['year']]
    if year_col:
        years = sorted(df_city[year_col[0]].dropna().unique())
        selected_year = st.sidebar.selectbox("Select Year (Master City dataset)", ["All"] + years)
    else:
        selected_year = "All"

    st.subheader("📈 FTV/DTV Summary for Selected City & Year (Master City Dataset)")
    if selected_city != "All":
        df_city["city_clean"] = df_city["city"].str.strip().str.lower()
        selected_city_clean = selected_city.strip().lower()
        city_data = df_city[df_city["city_clean"] == selected_city_clean]
        
        if selected_year != "All" and year_col:
            city_data = city_data[city_data[year_col[0]].astype(str) == str(selected_year)]
        
        tourism_summary = {}
        for t_type in ["FTV", "DTV"]:
            type_data = city_data[city_data["tourist_type"].str.upper() == t_type.upper()]
            if "visits" in type_data.columns:
                tourism_summary[t_type] = type_data["visits"].sum()
        
        if tourism_summary:
            # Side by side: table + bar chart
            col1, col2 = st.columns([1,1])
            with col1:
                df_summary = pd.DataFrame(list(tourism_summary.items()), columns=["Tourism Type", "Visits"])
                st.dataframe(df_summary, use_container_width=True)
            with col2:
                fig, ax = plt.subplots(figsize=(6,4))
                colors = ["#FFB6C1", "#87CEFA"]  # FTV: pink, DTV: light blue
                ax.bar(tourism_summary.keys(), tourism_summary.values(), color=colors, edgecolor="black")
                ax.set_title(f"FTV vs DTV Visits for {selected_city} ({selected_year})")
                ax.set_ylabel("Visits")
                st.pyplot(fig)
        else:
            st.info("No FTV/DTV data available for this city/year selection.")
    else:
        st.info("Select a city to see FTV/DTV summary.")

    st.subheader("📊 Master City Dataset Overview")
    st.dataframe(df_city, use_container_width=True)

if df_hotels is None:
    st.warning("⬆️ Please upload at least the **Hotel-level CSV** file to continue.")
