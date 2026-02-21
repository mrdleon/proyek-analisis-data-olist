import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import streamlit as st
from babel.numbers import format_currency

# --- SETTING HALAMAN ---
st.set_page_config(
    page_title="Olist E-Commerce Dashboard",
    page_icon="🛍️",
    layout="wide",
    initial_sidebar_state="expanded"
)

sns.set(style='darkgrid')

# --- HELPER FUNCTIONS ---
def create_daily_orders_df(df):
    daily_orders_df = df.resample(rule='D', on='order_purchase_timestamp').agg({
        "order_id": "nunique",
        "price": "sum"
    })
    daily_orders_df = daily_orders_df.reset_index()
    daily_orders_df.rename(columns={
        "order_id": "order_count",
        "price": "revenue"
    }, inplace=True)
    return daily_orders_df

def create_sum_order_items_df(df):
    sum_order_items_df = df.groupby("product_category_name_english").product_id.count().sort_values(ascending=False).reset_index()
    sum_order_items_df.rename(columns={"product_id": "quantity"}, inplace=True)
    return sum_order_items_df

def create_bystate_df(df):
    bystate_df = df.groupby(by="customer_state").customer_id.nunique().reset_index()
    bystate_df.rename(columns={"customer_id": "customer_count"}, inplace=True)
    return bystate_df

def create_rfm_df(df):
    rfm_df = df.groupby(by="customer_id", as_index=False).agg({
        "order_purchase_timestamp": "max",
        "order_id": "nunique",
        "price": "sum"
    })
    rfm_df.columns = ["customer_id", "max_order_timestamp", "frequency", "monetary"]
    
    rfm_df["max_order_timestamp"] = pd.to_datetime(rfm_df["max_order_timestamp"]).dt.date
    recent_date = df["order_purchase_timestamp"].dt.date.max()
    rfm_df["recency"] = rfm_df["max_order_timestamp"].apply(lambda x: (recent_date - x).days)
    rfm_df.drop("max_order_timestamp", axis=1, inplace=True)
    return rfm_df

# --- LOAD DATA ---
try:
    all_df = pd.read_csv("main_data.csv")
except FileNotFoundError:
    st.error("Error: File 'main_data.csv' tidak ditemukan. Pastikan file berada di direktori yang sama.")
    st.stop()

datetime_columns = ["order_purchase_timestamp", "order_delivered_customer_date"]
all_df.sort_values(by="order_purchase_timestamp", inplace=True)
all_df.reset_index(inplace=True)

for column in datetime_columns:
    all_df[column] = pd.to_datetime(all_df[column])

# --- FILTER (SIDEBAR) ---
min_date = all_df["order_purchase_timestamp"].min()
max_date = all_df["order_purchase_timestamp"].max()

with st.sidebar:
    st.image("https://cdn-icons-png.flaticon.com/512/3081/3081840.png", width=100)
    
    st.header("Olist Store Filter")
    st.write("Sesuaikan rentang waktu analisis di sini:")
    
    st.markdown("<br><br><br>", unsafe_allow_html=True) 
    
    try:
        date_range = st.date_input(
            label='📅 Pilih Rentang Waktu',
            min_value=min_date,
            max_value=max_date,
            value=[min_date, max_date]
        )
        
        if len(date_range) == 2:
            start_date, end_date = date_range
        else:
            start_date = date_range[0]
            end_date = start_date
            
    except ValueError:
        st.error("Rentang waktu error. Pastikan tanggal valid.")
        st.stop()

# --- FILTER DATA UTAMA ---
main_df = all_df[(all_df["order_purchase_timestamp"] >= str(start_date)) & 
                (all_df["order_purchase_timestamp"] <= str(end_date))]

# --- CEK DATA KOSONG ---
if main_df.empty:
    st.warning(
        f"⚠️ Opsi rentang waktu yang dipilih tidak memiliki data transaksi.\n\n"
        f"💡 **Informasi Data Tersedia:**\n"
        f"Transaksi paling awal: **{min_date.strftime('%d %B %Y')}**\n"
        f"Transaksi paling akhir: **{max_date.strftime('%d %B %Y')}**\n\n"
        f"Silakan sesuaikan kembali rentang tanggal di sidebar."
    )
    st.stop()

# --- MENYIAPKAN DATAFRAME VISUALISASI ---
daily_orders_df = create_daily_orders_df(main_df)
sum_order_items_df = create_sum_order_items_df(main_df)
bystate_df = create_bystate_df(main_df)
rfm_df = create_rfm_df(main_df)

# --- SETTING WARNA ---
main_color = "#008080"
palette_top = sns.color_palette("crest", n_colors=5)[::-1] 
palette_worst = sns.color_palette("mako", n_colors=5)
palette_states = sns.color_palette("crest", n_colors=8)[::-1]

# --- MAIN PAGE ---
st.title('🛍️ Olist E-Commerce Performance Dashboard')
st.markdown("---")

# --- NAVBAR (TABS) ---
tab1, tab2, tab3, tab4 = st.tabs(["📈 Daily Orders", "📦 Product Performance", "🗺️ Demographics", "🏆 RFM Analysis"])

# --- TAB 1: DAILY ORDERS ---
with tab1:
    st.subheader('Daily Orders Trend')
    col1, col2 = st.columns(2)
    with col1:
        total_orders = daily_orders_df.order_count.sum()
        st.metric("Total Orders", value=f"{total_orders:,}")
    with col2:
        total_revenue = format_currency(daily_orders_df.revenue.sum(), "BRL", locale='es_CO') 
        st.metric("Total Revenue", value=total_revenue)

    fig, ax = plt.subplots(figsize=(16, 8))
    ax.plot(
        daily_orders_df["order_purchase_timestamp"],
        daily_orders_df["order_count"],
        marker='o', 
        linewidth=2,
        color=main_color,
        markerfacecolor='#20B2AA',
        markeredgecolor='white',
        markersize=8
    )
    ax.set_ylabel("Number of Orders", fontsize=15)
    ax.tick_params(axis='y', labelsize=12)
    ax.tick_params(axis='x', labelsize=12)
    ax.grid(axis='y', linestyle='--', alpha=0.7)
    st.pyplot(fig)

# --- TAB 2: PRODUCT PERFORMANCE ---
with tab2:
    st.subheader("Product Categories: Best & Worst Sellers")
    fig, ax = plt.subplots(nrows=1, ncols=2, figsize=(35, 15))

    top_5_products = sum_order_items_df.head(5)
    worst_5_products = sum_order_items_df.sort_values(by="quantity", ascending=True).head(5)

    sns.barplot(x="quantity", y="product_category_name_english", data=top_5_products, palette=palette_top[:len(top_5_products)], ax=ax[0], hue="product_category_name_english", legend=False)
    ax[0].set_ylabel(None)
    ax[0].set_xlabel("Number of Sales", fontsize=30)
    ax[0].set_title("👍 Best Performing Product", loc="center", fontsize=50, pad=20)
    ax[0].tick_params(axis='y', labelsize=35)
    ax[0].tick_params(axis='x', labelsize=30)

    sns.barplot(x="quantity", y="product_category_name_english", data=worst_5_products, palette=palette_worst[:len(worst_5_products)], ax=ax[1], hue="product_category_name_english", legend=False)
    ax[1].set_ylabel(None)
    ax[1].set_xlabel("Number of Sales", fontsize=30)
    ax[1].invert_xaxis()
    ax[1].yaxis.set_label_position("right")
    ax[1].yaxis.tick_right()
    ax[1].set_title("👎 Worst Performing Product", loc="center", fontsize=50, pad=20)
    ax[1].tick_params(axis='y', labelsize=35)
    ax[1].tick_params(axis='x', labelsize=30)
    st.pyplot(fig)

# --- TAB 3: DEMOGRAPHICS ---
with tab3:
    st.subheader("Customer Demographics (Top States)")
    fig, ax = plt.subplots(figsize=(20, 10))

    top_8_states = bystate_df.sort_values(by="customer_count", ascending=False).head(8)

    sns.barplot(
        x="customer_count", 
        y="customer_state",
        data=top_8_states,
        palette=palette_states[:len(top_8_states)],
        ax=ax,
        hue="customer_state",
        legend=False
    )
    ax.set_title("Number of Customers by State", loc="center", fontsize=30, pad=20)
    ax.set_ylabel(None)
    ax.set_xlabel("Customer Count", fontsize=20)
    ax.tick_params(axis='y', labelsize=20)
    ax.tick_params(axis='x', labelsize=15)
    st.pyplot(fig)

# --- TAB 4: RFM ANALYSIS ---
with tab4:
    st.subheader("Top Customers Analysis (RFM)")
    col1, col2, col3 = st.columns(3)
    with col1:
        avg_recency = round(rfm_df.recency.mean(), 1) if not rfm_df.empty else 0
        st.metric("Average Recency (days)", value=avg_recency, help="Rata-rata hari sejak pembelian terakhir")
    with col2:
        avg_frequency = round(rfm_df.frequency.mean(), 2) if not rfm_df.empty else 0
        st.metric("Average Frequency", value=avg_frequency, help="Rata-rata frekuensi pembelian")
    with col3:
        avg_monetary = format_currency(rfm_df.monetary.mean(), "BRL", locale='es_CO') if not rfm_df.empty else 0
        st.metric("Average Monetary Value", value=avg_monetary, help="Rata-rata total pengeluaran customer")

    fig, ax = plt.subplots(nrows=1, ncols=3, figsize=(35, 15))

    top_5_rfm_recency = rfm_df.sort_values(by="recency", ascending=True).head(5)
    top_5_rfm_freq = rfm_df.sort_values(by="frequency", ascending=False).head(5)
    top_5_rfm_monetary = rfm_df.sort_values(by="monetary", ascending=False).head(5)

    sns.barplot(y="recency", x="customer_id", data=top_5_rfm_recency, palette=palette_top[:len(top_5_rfm_recency)], ax=ax[0], hue="customer_id", legend=False)
    ax[0].set_ylabel("Days", fontsize=20)
    ax[0].set_xlabel("Customer ID", fontsize=30)
    ax[0].set_title("By Recency (Lower is Better)", loc="center", fontsize=40, pad=20)
    ax[0].tick_params(axis='y', labelsize=30)
    ax[0].tick_params(axis='x', labelsize=25)
    ax[0].set_xticks(range(len(top_5_rfm_recency)))
    ax[0].set_xticklabels(ax[0].get_xticklabels(), rotation=45, ha='right')

    sns.barplot(y="frequency", x="customer_id", data=top_5_rfm_freq, palette=palette_top[:len(top_5_rfm_freq)], ax=ax[1], hue="customer_id", legend=False)
    ax[1].set_ylabel("Frequency", fontsize=20)
    ax[1].set_xlabel("Customer ID", fontsize=30)
    ax[1].set_title("By Frequency (Higher is Better)", loc="center", fontsize=40, pad=20)
    ax[1].tick_params(axis='y', labelsize=30)
    ax[1].tick_params(axis='x', labelsize=25)
    ax[1].set_xticks(range(len(top_5_rfm_freq)))
    ax[1].set_xticklabels(ax[1].get_xticklabels(), rotation=45, ha='right')

    sns.barplot(y="monetary", x="customer_id", data=top_5_rfm_monetary, palette=palette_top[:len(top_5_rfm_monetary)], ax=ax[2], hue="customer_id", legend=False)
    ax[2].set_ylabel("Monetary Value (BRL)", fontsize=20)
    ax[2].set_xlabel("Customer ID", fontsize=30)
    ax[2].set_title("By Monetary (Higher is Better)", loc="center", fontsize=40, pad=20)
    ax[2].tick_params(axis='y', labelsize=30)
    ax[2].tick_params(axis='x', labelsize=25)
    ax[2].set_xticks(range(len(top_5_rfm_monetary)))
    ax[2].set_xticklabels(ax[2].get_xticklabels(), rotation=45, ha='right')

    st.pyplot(fig)

# --- FOOTER ---
st.markdown("---")
st.caption('Created by Dimas Ramadhan | © 2026 All Rights Reserved')