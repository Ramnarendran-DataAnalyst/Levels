import io

import pandas as pd
import streamlit as st


st.set_page_config(page_title="NIFTY Settlement Levels", page_icon="📈", layout="wide")
st.title("NIFTY Settlement Levels")
st.write(
    "Upload an options CSV to extract settlement prices in a selected range. "
    "CE settlement prices are labeled **Put Levels** and PE settlement prices are labeled **Call Levels**."
)

uploaded_file = st.file_uploader("Upload options data (CSV)", type=["csv"])
left, right = st.columns(2)
with left:
    min_price = st.number_input("Minimum settlement price", value=40.0, step=1.0)
with right:
    max_price = st.number_input("Maximum settlement price", value=400.0, step=1.0)

if min_price > max_price:
    st.error("The minimum price must be less than or equal to the maximum price.")
elif uploaded_file is not None:
    try:
        source = pd.read_csv(uploaded_file, encoding="utf-8-sig", dtype=str)
        required = {"Date", "Expiry Date", "Option Type", "Strike Price", "Settlement Price"}
        missing = required.difference(source.columns)
        if missing:
            st.error("Missing required columns: " + ", ".join(sorted(missing)))
        else:
            data = source.copy()
            data["Option Type"] = data["Option Type"].fillna("").str.strip().str.upper()
            data["Settlement Price"] = pd.to_numeric(
                data["Settlement Price"].fillna("").str.replace(",", "", regex=False).str.strip(),
                errors="coerce",
            )
            data["Strike Price"] = pd.to_numeric(
                data["Strike Price"].fillna("").str.replace(",", "", regex=False).str.strip(),
                errors="coerce",
            )
            data = data[
                data["Option Type"].isin(["CE", "PE"])
                & data["Settlement Price"].between(min_price, max_price, inclusive="both")
                & data["Strike Price"].notna()
            ].copy()
            data["Put Levels"] = data["Settlement Price"].where(data["Option Type"] == "CE")
            data["Call Levels"] = data["Settlement Price"].where(data["Option Type"] == "PE")
            result = data[["Date", "Expiry Date", "Strike Price", "Put Levels", "Call Levels"]]
            result = result.sort_values(["Date", "Expiry Date", "Strike Price"], kind="stable")

            st.metric("Matching rows", len(result))
            if result.empty:
                st.info("No rows have settlement prices within the selected range.")
            else:
                st.dataframe(result, use_container_width=True, hide_index=True)
                output = io.StringIO()
                result.to_csv(output, index=False)
                st.download_button(
                    "Download settlement levels CSV",
                    data="\ufeff" + output.getvalue(),
                    file_name="settlement_levels.csv",
                    mime="text/csv",
                )
    except Exception as exc:
        st.error(f"Could not read the uploaded CSV: {exc}")
