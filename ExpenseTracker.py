import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
import datetime
import time
import os

from dotenv import load_dotenv
from pymongo import MongoClient
from openai import OpenAI


load_dotenv()

#------------- MongoDB Setup -------------
MONGO_URI = os.getenv("MONGO_URI")
DB_NAME = os.getenv("DB_NAME", "expense_tracker")
COLLECTION_NAME = os.getenv("COLLECTION_NAME", "expenses")

# --- Create placeholder at the very top ---
status_placeholder = st.empty()
status_placeholder.info("⏳ Initializing app...")


# --- Show spinner inside placeholder ---
with status_placeholder.container():
    with st.spinner("🔄 Fetching expenses from database..."):
        # Simulate slow DB load

        #client_mongo = MongoClient(MONGO_URI)
        client_mongo = MongoClient(
            MONGO_URI, 
            tls=True, 
            tlsAllowInvalidCertificates=False
            )
        db = client_mongo[DB_NAME]
        collection = db[COLLECTION_NAME]


        all_expenses = list(collection.find({}))
        time.sleep(1) 


status_placeholder.success("✅ Expenses loaded!")
time.sleep(2)
status_placeholder.empty()  



client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

def predict_category(description):
    prompt = f"""
    You are a financial assistant. Categorize this expense into one of:
    ['Food', 'Transportation', 'Entertainment', 'Utilities', 'Shopping', 'Others'].

    Expense: "{description}"
    Just return the category name.
    """
    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role": "user", "content": prompt}],
        temperature=0
    )
    return response.choices[0].message.content.strip()

#csv_file = "expense_data_1.csv"
#if os.path.exists(csv_file):
#    data = pd.read_csv(csv_file)
#else:
#    data = pd.DataFrame(columns=["Date", "Description", "Amount", "Category"])
def load_data():
    docs = list(collection.find())
    if not docs:
        return pd.DataFrame(columns=["_id", "Date", "Description", "Amount", "Category"])
    return pd.DataFrame(docs)

st.title("Smart Expense Tracker")


with st.form("expense_form", clear_on_submit=True):
    date = st.date_input("Date", value=datetime.date.today())
    description = st.text_input("Description")
    amount = st.number_input("Amount", min_value=0.0, format="%.2f")

    predicted_category = ""
    if description:
        predicted_category = predict_category(description)

    category = st.text_input(
        "Category (auto-predicted, but you can edit)", 
        value=predicted_category,
    )

    submitted = st.form_submit_button("Add Expense")

    if submitted:
        new_expense = {
            "Date": str(date), 
            "Description": description, 
            "Amount": float(amount), 
            "Category": category
            }
        
        #data = pd.concat([data, pd.DataFrame([new_expense])], ignore_index=True)
        #data.to_csv(csv_file, index=False)
        collection.insert_one(new_expense)
        st.success(f"Added: {description} - {amount} ({category})")



#-------------Display Data ------
data = load_data()
st.subheader("All Expenses")
st.dataframe(data.drop(columns=["_id"]))

#-----TOTAL EXPENSES-----------
if not data.empty:
    total_amount = data["Amount"].sum()
    st.metric("💰 Total Expenses", f"Ksh. {total_amount:,.2f}")


if not data.empty:
    st.subheader("Expense Breakdown by Category")

    category_totals = data.groupby("Category")["Amount"].sum()

    # Bar Chart
    fig, ax = plt.subplots()
    category_totals.plot(kind="bar", ax=ax)
    ax.set_ylabel("Amount")
    st.pyplot(fig)

    # Pie Chart
    st.subheader("Category Distribution")
    fig2, ax2 = plt.subplots()
    category_totals.plot(kind="pie", autopct="%1.1f%%", ax=ax2)
    st.pyplot(fig2)