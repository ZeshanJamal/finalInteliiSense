import pandas as pd
import streamlit as st
from io import StringIO

from src.pipeline import DataCleaningPipeline
from src.ui import (
    inject_css,
    render_header,
    render_upload_zone,
    render_metric_cards,
    render_report_cards,
    render_log_timeline,
    render_domain_panel,
    render_analysis_section,
    show_success_animation,
    render_footer_note,
)
from src.visualization import render_visual_dashboard


st.set_page_config(
    page_title="Smart Business Cleaner",
    page_icon="✨",
    layout="wide",
    initial_sidebar_state="collapsed",
)


def load_uploaded_file(uploaded_file):
    name = uploaded_file.name.lower()

    if name.endswith(".csv"):
        raw = uploaded_file.getvalue()

        text = None
        used_encoding = None
        for enc in ["utf-8", "utf-8-sig", "cp1252", "latin-1", "iso-8859-1"]:
            try:
                text = raw.decode(enc)
                used_encoding = enc
                break
            except UnicodeDecodeError:
                continue

        if text is None:
            raise ValueError("Unable to decode CSV file with common encodings.")

        try:
            df = pd.read_csv(StringIO(text))
        except Exception:
            try:
                df = pd.read_csv(StringIO(text), sep=None, engine="python")
            except Exception as e:
                raise ValueError(
                    f"CSV could not be parsed even after decoding with {used_encoding}: {e}"
                )

        return df

    if name.endswith(".xlsx") or name.endswith(".xls"):
        return pd.read_excel(uploaded_file)

    raise ValueError("Unsupported file type. Please upload CSV or Excel.")


def main():
    inject_css()
    render_header()

    uploaded_file = render_upload_zone()

    if uploaded_file is None:
        render_footer_note()
        return

    try:
        df = load_uploaded_file(uploaded_file)
    except Exception as exc:
        st.error(f"Failed to load file: {exc}")
        return

    if df.empty:
        st.warning("The uploaded dataset is empty.")
        return

    st.markdown("## 📄 Original Dataset")
    st.dataframe(df.head(20), use_container_width=True)

    render_metric_cards(
        rows=len(df),
        cols=df.shape[1],
        missing=int(df.isna().sum().sum()),
        duplicates=int(df.duplicated().sum()),
    )

    st.markdown("<div style='height:12px'></div>", unsafe_allow_html=True)

    start_cleaning = st.button("🚀 Start Intelligent Cleaning", use_container_width=True)

    if not start_cleaning:
        render_footer_note()
        return

    pipeline = DataCleaningPipeline()

    progress_bar = st.progress(0)
    status_box = st.empty()

    def progress_callback(progress: float, message: str):
        progress_bar.progress(max(0, min(int(progress * 100), 100)))
        status_box.markdown(
            f"""
            <div class="status-card">
                <div class="status-title">🧠 Cleaning Engine Running</div>
                <div class="status-message">{message}</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    try:
        cleaned_df, report = pipeline.run(df, progress_callback=progress_callback)
    except Exception as exc:
        st.error(f"Cleaning failed: {exc}")
        return

    progress_bar.progress(100)
    status_box.markdown(
        """
        <div class="done-card">
            <div class="done-title">✅ Cleaning Done</div>
            <div class="done-message">
                Your dataset was cleaned, analyzed, feature-engineered, and matched to a business domain successfully.
            </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    show_success_animation()

    st.markdown("## ✨ Cleaned Dataset")
    st.dataframe(cleaned_df.head(20), use_container_width=True)

    render_metric_cards(
        rows=len(cleaned_df),
        cols=cleaned_df.shape[1],
        missing=int(cleaned_df.isna().sum().sum()),
        duplicates=int(cleaned_df.duplicated().sum()),
    )

    domain_result = report.get("domain_analysis", {})
    analysis = report.get("analysis", {})
    domain_detected = report.get("summary", {}).get("domain_detected", "generic")

    render_domain_panel(domain_result)
    render_analysis_section(analysis)

    left, right = st.columns([1.3, 1])

    with left:
        st.markdown("## 🧾 Cleaning Report")
        render_report_cards(report)

    with right:
        st.markdown("## 🛠️ Cleaning Log")
        render_log_timeline(report.get("log", []))

    st.markdown("## 📈 Visualizations")
    render_visual_dashboard(cleaned_df, domain_detected)

    csv_data = cleaned_df.to_csv(index=False).encode("utf-8")
    st.download_button(
        "⬇️ Download Cleaned CSV",
        data=csv_data,
        file_name="cleaned_data.csv",
        mime="text/csv",
        use_container_width=True,
    )

    render_footer_note()


if __name__ == "__main__":
    main()